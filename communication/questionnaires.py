"""Bounded questionnaire building, validation and school-scoped publication."""
from django import forms
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone
from accounts.access import groups_for
from accounts.models import AppUser,School
from accounts.permissions import require_action
from .access import user_threads
from .models import MessageThread,Message,MessageRecipient,SchoolForm,FormQuestion,FormSubmission
from .push import enqueue


class QuestionnaireForm(forms.Form):
    kind=forms.ChoiceField(choices=[('poll','Poll: één keuzevraag'),('form','Formulier: meerdere vragen')],label='Soort')
    title=forms.CharField(max_length=200,label='Titel')
    description=forms.CharField(max_length=10000,widget=forms.Textarea(attrs={'rows':3}),label='Toelichting')
    group=forms.ModelChoiceField(queryset=None,required=False,label='Klas (leeg = hele school)')
    closes_at=forms.DateTimeField(label='Antwoorden tot',widget=forms.DateTimeInput(attrs={'type':'datetime-local'},format='%Y-%m-%dT%H:%M'))
    checked=forms.BooleanField(label='Ik heb de doelgroep en vragen gecontroleerd. Iedere verzorger kan één eigen antwoord indienen.')
    def __init__(self,*args,user,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['group'].queryset=groups_for(user)
        self.fields['group'].required=user.role not in ('leiding','beheerder')
    def clean_closes_at(self):
        value=self.cleaned_data['closes_at']
        if value<=timezone.now():raise forms.ValidationError('Kies een sluitmoment in de toekomst.')
        return value


class QuestionForm(forms.Form):
    prompt=forms.CharField(max_length=300,label='Vraag')
    kind=forms.ChoiceField(choices=FormQuestion._meta.get_field('kind').choices,initial='text',label='Antwoordvorm')
    required=forms.BooleanField(required=False,initial=True,label='Antwoord verplicht')
    options=forms.CharField(required=False,max_length=2500,widget=forms.Textarea(attrs={'rows':3}),label='Keuzes: één per regel',help_text='Alleen bij één/meerdere keuzes. Twee tot tien verschillende keuzes, maximaal 200 tekens per keuze.')
    def clean(self):
        data=super().clean()
        if not data.get('prompt'):return data
        options=[line.strip() for line in data.get('options','').splitlines() if line.strip()]
        if data.get('kind') in ('single','multiple'):
            if not 2<=len(options)<=10 or len(options)!=len(set(options)) or any(len(value)>200 for value in options):
                self.add_error('options','Geef twee tot tien verschillende keuzes van maximaal 200 tekens.')
        elif options:self.add_error('options','Laat keuzes leeg voor dit antwoordtype.')
        data['options']=options
        return data


QuestionSet=forms.formset_factory(QuestionForm,extra=0,max_num=20,absolute_max=20,validate_max=True,min_num=1,validate_min=True)


class AnswerForm(forms.Form):
    def __init__(self,*args,questions,**kwargs):
        super().__init__(*args,**kwargs)
        for question in questions:
            shared={'label':question.prompt,'required':question.required}
            if question.kind in ('single','multiple'):
                choices=[(str(n),value) for n,value in enumerate(question.options)]
                field=forms.MultipleChoiceField(choices=choices,widget=forms.CheckboxSelectMultiple,**shared) if question.kind=='multiple' else forms.ChoiceField(choices=[('','Kies een antwoord')]+choices,**shared)
            elif question.kind=='yesno':field=forms.ChoiceField(choices=[('','Kies een antwoord'),('ja','Ja'),('nee','Nee')],**shared)
            else:field=forms.CharField(max_length=2000 if question.kind=='longtext' else 500,widget=forms.Textarea(attrs={'rows':3}) if question.kind=='longtext' else forms.TextInput,**shared)
            self.fields[f'q_{question.pk}']=field


@transaction.atomic
def publish(user,data,questions):
    require_action(user,'communicate_groups')
    School.objects.select_for_update().get(pk=user.school_id)
    group=data['group']
    if group and not groups_for(user).filter(pk=group.pk).exists():raise PermissionDenied
    if group is None and user.role not in ('leiding','beheerder'):raise PermissionDenied
    if data['closes_at']<=timezone.now():raise ValueError('Het sluitmoment is al verstreken.')
    thread=MessageThread.objects.create(school=user.school,groep=group,kind='mededeling',created_by=user,title=data['title'])
    questionnaire=SchoolForm.objects.create(thread=thread,kind=data['kind'],closes_at=data['closes_at'])
    FormQuestion.objects.bulk_create([FormQuestion(form=questionnaire,position=n,prompt=q['prompt'],kind=q['kind'],required=q['required'],options=q['options']) for n,q in enumerate(questions)])
    parents=AppUser.objects.filter(school=user.school,is_active=True,actief=True,role__in=['ouder','verzorger'],kinderen__student__actief=True,kinderen__student__school=user.school)
    if group:parents=parents.filter(kinderen__student__groep=group)
    MessageRecipient.objects.bulk_create([MessageRecipient(thread=thread,user=parent) for parent in parents.distinct()])
    MessageRecipient.objects.get_or_create(thread=thread,user=user,defaults={'read_at':timezone.now()})
    message=Message.objects.create(thread=thread,sender=user,body=data['description'])
    enqueue(message)
    return questionnaire


@transaction.atomic
def submit(user,questionnaire,answers):
    MessageThread.objects.select_for_update().get(pk=questionnaire.thread_id)
    questionnaire=SchoolForm.objects.select_for_update(of=('self',)).select_related('thread').get(pk=questionnaire.pk)
    if user.role not in ('ouder','verzorger') or not user_threads(user).filter(pk=questionnaire.thread_id).exists():raise PermissionDenied
    if not questionnaire.is_open:raise ValueError('Dit formulier is gesloten. Je antwoorden zijn niet gewijzigd.')
    # Validate again under the lock: hidden/forged question IDs never enter saved answers.
    form=AnswerForm(answers,questions=list(questionnaire.questions.all()))
    if not form.is_valid():raise ValueError('Controleer de antwoorden op de vragen.')
    submission,_=FormSubmission.objects.update_or_create(form=questionnaire,user=user,defaults={'answers':form.cleaned_data})
    return submission


def display_answer(question,value):
    if question.kind in ('single','multiple'):
        values=value if isinstance(value,list) else [value] if value else []
        return ', '.join(question.options[int(item)] for item in values if str(item).isdigit() and int(item)<len(question.options))
    return str(value or '')
