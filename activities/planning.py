import uuid
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404,redirect,render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from django.utils import timezone
from accounts.access import groups_for,children_for,visible_group_items
from accounts.permissions import require_action
from accounts.models import AppUser,School
from .models import Activity,VolunteerRequest,AttendanceResponse


def eligible(activity,student):
    groups=set(activity.groepen.values_list('pk',flat=True))
    return student.groep_id in groups if groups else activity.groep_id in (None,student.groep_id)


class UnifiedActivityForm(forms.ModelForm):
    groepen=forms.ModelMultipleChoiceField(label='Groepen',queryset=None,required=False,widget=forms.CheckboxSelectMultiple)
    schoolwide=forms.BooleanField(label='Hele school',required=False)
    notify=forms.BooleanField(label='Gerichte agendamelding versturen',required=False)
    conversation=forms.BooleanField(label='Groepsgesprek aan deze activiteit koppelen',required=False,help_text='De geselecteerde groepen delen één gesprek met hun gekoppelde ouders. Controleer de doelgroep voordat je opslaat.')
    volunteer_type=forms.ChoiceField(label='Vrijwilligers / materiaal vragen',choices=[('','Geen vraag')]+VolunteerRequest.NEED_CHOICES,required=False)
    volunteer_text=forms.CharField(label='Omschrijving vrijwilligersvraag',max_length=2000,required=False,widget=forms.Textarea(attrs={'rows':2}))
    volunteer_count=forms.IntegerField(label='Aantal nodig',min_value=1,max_value=1000,initial=1,required=False)
    request_id=forms.UUIDField(widget=forms.HiddenInput)
    class Meta:
        model=Activity
        fields=['titel','beschrijving','locatie','start_tijd','eind_tijd','all_day','ask_attendance','capaciteit']
        labels={'all_day':'Hele dag','ask_attendance':'Vraag aanwezigheid (Ja / Nee / Misschien)'}
        help_texts={'eind_tijd':'Bij hele dagen is de einddatum exclusief: bijvoorbeeld maandag tot dinsdag voor één hele maandag.'}
        widgets={name:forms.DateTimeInput(format='%Y-%m-%dT%H:%M',attrs={'type':'datetime-local'}) for name in ['start_tijd','eind_tijd']}
    def __init__(self,*args,user,**kwargs):
        self.user=user;super().__init__(*args,**kwargs)
        self.fields['groepen'].queryset=groups_for(user)
        if user.role not in ('beheerder','leiding') and not user.is_superuser:self.fields['schoolwide'].disabled=True
    def clean(self):
        data=super().clean()
        if not data.get('schoolwide') and not data.get('groepen'):self.add_error('groepen','Kies ten minste één groep of de hele school.')
        if data.get('schoolwide') and data.get('groepen'):self.add_error('groepen','Kies groepen of de hele school.')
        if data.get('start_tijd') and data.get('eind_tijd') and data['eind_tijd']<=data['start_tijd']:self.add_error('eind_tijd','De eindtijd moet na de begintijd liggen.')
        if data.get('all_day'):
            for name in ('start_tijd','eind_tijd'):
                if data.get(name):data[name]=data[name].replace(hour=0,minute=0,second=0,microsecond=0)
            if not data.get('eind_tijd') and data.get('start_tijd'):
                from datetime import timedelta
                data['eind_tijd']=data['start_tijd']+timedelta(days=1)
            if data.get('eind_tijd') and data['eind_tijd']<=data['start_tijd']:self.add_error('eind_tijd','Bij hele dagen is de einddatum exclusief: kies de volgende dag of later.')
        if data.get('volunteer_type') and (not data.get('volunteer_text') or not data.get('volunteer_count')):self.add_error('volunteer_text','Vul de vraag en het benodigde aantal in.')
        return data


@login_required
@never_cache
def create(request):
    require_action(request.user,'manage_activities')
    form=UnifiedActivityForm(request.POST if request.method=='POST' else None,user=request.user,initial={'request_id':uuid.uuid4()})
    if request.method=='POST' and form.is_valid():
        with transaction.atomic():
            School.objects.select_for_update().get(pk=request.user.school_id)
            previous=Activity.objects.filter(request_id=form.cleaned_data['request_id']).first()
            if previous:
                if previous.created_by_id!=request.user.pk or previous.school_id!=request.user.school_id:
                    from django.core.exceptions import PermissionDenied
                    raise PermissionDenied
                return redirect('activiteitenlijst')
            chosen=list(form.cleaned_data['groepen'].values_list('pk',flat=True))
            if groups_for(request.user).filter(pk__in=chosen).count()!=len(chosen):
                form.add_error('groepen','De groepsindeling of je rechten zijn inmiddels gewijzigd. Open het formulier opnieuw.')
                return render(request,'shared/form.html',{'form':form,'title':'Activiteit organiseren'},status=409)
            activity=form.save(commit=False);activity.school=request.user.school;activity.created_by=request.user
            activity.request_id=form.cleaned_data['request_id'];activity.save()
            activity.groepen.set(form.cleaned_data['groepen'])
            if form.cleaned_data['volunteer_type']:
                VolunteerRequest.objects.create(activity=activity,need_type=form.cleaned_data['volunteer_type'],omschrijving=form.cleaned_data['volunteer_text'],aantal=form.cleaned_data['volunteer_count'])
            if form.cleaned_data['notify'] or form.cleaned_data['conversation']:
                from communication.models import MessageThread,MessageRecipient,Message
                from communication.push import enqueue
                thread=MessageThread.objects.create(school=request.user.school,created_by=request.user,
                    kind='chat' if form.cleaned_data['conversation'] else 'mededeling',title=activity.titel)
                activity.thread=thread;activity.save(update_fields=['thread'])
                parents=AppUser.objects.filter(school=request.user.school,is_active=True,actief=True,role__in=['ouder','verzorger'],kinderen__student__actief=True,kinderen__student__school=request.user.school)
                if not form.cleaned_data['schoolwide']:parents=parents.filter(kinderen__student__groep__in=form.cleaned_data['groepen'])
                for person in parents.distinct():MessageRecipient.objects.get_or_create(thread=thread,user=person)
                MessageRecipient.objects.get_or_create(thread=thread,user=request.user,defaults={'read_at':timezone.now()})
                message=Message.objects.create(thread=thread,sender=request.user,body='Activiteit: '+activity.titel+'\n'+activity.beschrijving)
                if form.cleaned_data['notify']:enqueue(message)
            messages.success(request,'Activiteit opgeslagen met de gekozen groepen, aanwezigheidsvraag en eventuele vrijwilligersvraag.')
            return redirect('activiteitenlijst')
    return render(request,'shared/form.html',{'form':form,'title':'Activiteit organiseren'})


@login_required
@require_POST
@transaction.atomic
def attendance(request,activity_id,student_id):
    activity=get_object_or_404(Activity.objects.select_for_update(),pk=activity_id,ask_attendance=True)
    get_object_or_404(visible_group_items(Activity.objects.all(),request.user),pk=activity.pk)
    student=get_object_or_404(children_for(request.user),pk=student_id)
    if not eligible(activity,student):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied
    answer=request.POST.get('answer')
    if answer not in dict(AttendanceResponse._meta.get_field('answer').choices):
        messages.error(request,'Kies Ja, Nee of Misschien.')
    else:
        if answer=='yes' and activity.capaciteit is not None:
            occupied=activity.attendance.filter(answer='yes').exclude(student=student).count()
            if occupied>=activity.capaciteit:
                messages.error(request,'Deze activiteit is vol.')
                return redirect('activiteitenlijst')
        AttendanceResponse.objects.update_or_create(activity=activity,student=student,defaults={'guardian':request.user,'answer':answer})
        messages.success(request,'Aanwezigheid opgeslagen voor dit kind. Een andere gekoppelde verzorger ziet dezelfde keuze.')
    return redirect('activiteitenlijst')
