from django import forms
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render, redirect
from django.utils import timezone
from accounts.permissions import require_action
from accounts.access import groups_for, students_for_staff, is_staff
from activities.models import Activity, VolunteerRequest
from agenda.models import AgendaItem
from conversations.models import ConversationSlot
from portal.models import Document

class ActivityForm(forms.ModelForm):
    class Meta:
        model = Activity
        fields = ['groep', 'titel', 'beschrijving', 'locatie', 'start_tijd', 'eind_tijd', 'capaciteit']
        widgets = {name: forms.DateTimeInput(attrs={'type':'datetime-local'}, format='%Y-%m-%dT%H:%M') for name in ['start_tijd','eind_tijd']}

class AgendaForm(forms.ModelForm):
    class Meta:
        model = AgendaItem
        fields = ['groep', 'title', 'beschrijving', 'locatie', 'start_tijd', 'eind_tijd','all_day']
        widgets = ActivityForm.Meta.widgets

class SlotForm(forms.ModelForm):
    class Meta:
        model = ConversationSlot
        fields = ['groep', 'datum', 'start_tijd', 'eind_tijd']
        widgets = {'datum': forms.DateInput(attrs={'type':'date'}),
                   'start_tijd': forms.TimeInput(attrs={'type':'time'}), 'eind_tijd': forms.TimeInput(attrs={'type':'time'})}

class DocumentForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = ['student', 'kind', 'titel', 'file']
    def clean_file(self):
        file = self.cleaned_data.get('file')
        if not file:
            raise forms.ValidationError('Voeg het document toe dat de ouder moet bekijken.')
        return file

class VolunteerForm(forms.ModelForm):
    class Meta:
        model = VolunteerRequest
        fields = ['activity', 'need_type', 'omschrijving', 'aantal']

@login_required
def create(request, kind):
    if not is_staff(request.user):
        raise PermissionDenied
    if kind=='activiteit':
        from activities.planning import create as unified_create
        return unified_create(request)
    from django.http import Http404
    classes = {'activiteit': ActivityForm, 'agenda': AgendaForm, 'tijdvak': SlotForm,
               'document': DocumentForm, 'vrijwilliger': VolunteerForm}
    if kind not in classes:
        raise Http404
    actions={'activiteit':'manage_activities','vrijwilliger':'manage_activities','agenda':'manage_agenda','tijdvak':'manage_meetings','document':'share_documents'}
    require_action(request.user,actions[kind])
    form = classes[kind](request.POST or None, request.FILES or None)
    if 'groep' in form.fields:
        form.fields['groep'].queryset = groups_for(request.user)
        form.fields['groep'].required = request.user.role not in ('leiding', 'beheerder') or kind == 'tijdvak'
    if 'student' in form.fields:
        form.fields['student'].queryset = students_for_staff(request.user)
    if 'activity' in form.fields:
        from accounts.access import visible_group_items
        form.fields['activity'].queryset = visible_group_items(Activity.objects.all(), request.user)
    if request.method == 'POST' and form.is_valid():
        data = form.cleaned_data
        start = data.get('start_tijd')
        end = data.get('eind_tijd')
        if start and end and end <= start:
            form.add_error('eind_tijd', 'De eindtijd moet na de begintijd liggen.')
        elif kind == 'tijdvak' and ConversationSlot.objects.filter(mentor=request.user,
                datum=data['datum'], start_tijd__lt=data['eind_tijd'], eind_tijd__gt=data['start_tijd']).exists():
            form.add_error(None, 'Dit tijdvak overlapt met een bestaand gesprek.')
        else:
            instance = form.save(commit=False)
            if hasattr(instance, 'school_id'): instance.school = request.user.school
            if hasattr(instance, 'created_by_id'): instance.created_by = request.user
            if kind == 'tijdvak': instance.mentor = request.user
            if kind == 'tijdvak':
                from conversations.availability import publish_slots
                try:
                    publish_slots(request.user,data['groep'],[{'date':data['datum'].isoformat(),'start':data['start_tijd'].isoformat(),'end':data['eind_tijd'].isoformat()}])
                except ValueError as exc:
                    form.add_error(None,str(exc))
                else:
                    return redirect('staff_portal')
            else:
                instance.save()
                return redirect('staff_portal')
    return render(request, 'shared/form.html', {'form': form, 'title': f'{kind.capitalize()} toevoegen'})

@login_required
def pupils(request):
    if not is_staff(request.user):
        raise PermissionDenied
    require_action(request.user,'view_pupils')
    return render(request, 'portal/leerlingen.html', {'leerlingen': students_for_staff(request.user).select_related('groep').prefetch_related('verzorgers__guardian')})
