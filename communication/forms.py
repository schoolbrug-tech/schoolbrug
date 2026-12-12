from django import forms
from accounts.permissions import can
from accounts.access import students_for_staff
from students.models import Student
from pathlib import Path
from accounts.models import AppUser
from accounts.access import groups_for, is_staff
from accounts.files import validate_upload
from .models import MessageThread

class MultiFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True

class MultiFileField(forms.FileField):
    widget = MultiFileInput
    def clean(self, data, initial=None):
        files = data if isinstance(data, (tuple,list)) else [data] if data else []
        if len(files) > 10 or sum(file.size for file in files) > 100*1024*1024:
            raise forms.ValidationError('Kies maximaal 10 bijlagen van samen maximaal 100 MB.')
        return [super(MultiFileField,self).clean(file,initial) for file in files]

def needs_media_check(data):
    return any(Path(file.name).suffix.lower() in ('.jpg','.jpeg','.png','.mp4','.webm') for file in data.get('file',[]))

class ReplyForm(forms.Form):
    body = forms.CharField(max_length=20000, required=False, widget=forms.Textarea(attrs={'rows':3,'placeholder':'Typ een bericht…'}), label='Bericht')
    file = MultiFileField(required=False, validators=[validate_upload], label='Bijlagen')
    media_checked = forms.BooleanField(required=False,label='Bij foto/video: ik heb doelgroep en beeldafspraken gecontroleerd, of er staan geen personen in beeld.')
    def clean(self):
        data = super().clean()
        if needs_media_check(data) and not data.get('media_checked'):
            self.add_error('media_checked','Controleer de doelgroep en afspraken voor het delen van beeldmateriaal.')
        if not data.get('body') and not data.get('file'):
            raise forms.ValidationError('Vul een bericht in of voeg een bijlage toe.')
        return data

class ComposeForm(forms.Form):
    urgent = forms.BooleanField(required=False,label='Urgent bericht')
    requires_confirmation = forms.BooleanField(required=False,label='Vraag een expliciete ontvangstbevestiging',help_text='Openen is geen bevestiging. Ouders bevestigen zelf met een knop.')
    title = forms.CharField(max_length=200, label='Onderwerp')
    kind = forms.ChoiceField(choices=MessageThread.KIND_CHOICES, label='Soort')
    group = forms.ModelChoiceField(queryset=None, required=False, label='Groep (leeg = hele school)')
    student = forms.ModelChoiceField(queryset=Student.objects.none(),required=False,label='Leerling bij persoonlijk bericht',help_text='Selecteer een leerling om diens gekoppelde verzorgers te bereiken. Kies eventueel één persoonlijke ontvanger om alleen die verzorger te benaderen.')
    recipient = forms.ModelChoiceField(queryset=None, required=False, label='Persoonlijke ontvanger')
    recipients = forms.ModelMultipleChoiceField(queryset=None, required=False, label='Deelnemers aan groepsgesprek', widget=forms.CheckboxSelectMultiple, help_text='Alleen voor een groepsgesprek: vink deelnemers aan. Bij een geselecteerde groep nemen alle ouders uit die groep deel. Mededelingen gaan automatisch naar de ouders van de gekozen groep.')
    body = forms.CharField(max_length=20000, widget=forms.Textarea(attrs={'rows':6}), label='Bericht')
    file = MultiFileField(required=False, validators=[validate_upload], label='Bijlagen (PDF, JPEG, PNG, MP4 of WebM)')
    media_checked = forms.BooleanField(required=False,label='Bij foto/video: ik heb doelgroep en beeldafspraken gecontroleerd, of er staan geen personen in beeld.')
    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields['kind'].choices = [(value,label) for value,label in MessageThread.KIND_CHOICES if value in ('bericht','mededeling','nieuwsbrief','chat') and can(user,'communicate_personal' if value=='bericht' else 'communicate_groups')]
        self.fields['student'].queryset = students_for_staff(user)
        self.fields['group'].queryset = groups_for(user)
        users = AppUser.objects.filter(school=user.school, is_active=True, actief=True).exclude(pk=user.pk)
        if user.role not in ('leiding', 'beheerder'):
            from django.db.models import Q
            users = users.filter(Q(kinderen__student__groep__in=groups_for(user)) |
                                 Q(role__in=['leerkracht', 'mentor', 'leiding', 'beheerder'])).distinct()
        self.fields['recipient'].queryset = users
        self.fields['recipients'].queryset = users
    def clean(self):
        data = super().clean()
        student=data.get('student')
        if data.get('kind')=='chat' and (data.get('urgent') or data.get('requires_confirmation')):
            raise forms.ValidationError('Gebruik een persoonlijk bericht of mededeling voor urgentie en ontvangstbevestiging.')
        if needs_media_check(data) and not data.get('media_checked'):
            self.add_error('media_checked','Controleer de doelgroep en afspraken voor het delen van beeldmateriaal.')
        if student and data.get('kind')!='bericht': self.add_error('student','Selecteer een persoonlijk bericht voor communicatie over één leerling.')
        if student and data.get('recipient') and not student.verzorgers.filter(guardian=data['recipient']).exists():
            self.add_error('recipient','Deze ontvanger is niet gekoppeld aan de geselecteerde leerling.')
        if student and not AppUser.objects.filter(school=self.user.school,is_active=True,actief=True,kinderen__student=student).exists():
            self.add_error('student','Er zijn geen actieve verzorgers voor deze leerling.')
        if data.get('kind') == 'bericht' and not data.get('recipient') and not student:
            raise forms.ValidationError('Kies een ontvanger voor dit gesprek.')
        if data.get('kind') == 'chat' and not data.get('recipient') and not data.get('recipients') and not data.get('group'):
            raise forms.ValidationError('Kies deelnemers of een groep voor het groepsgesprek.')
        if data.get('kind') in ('mededeling', 'nieuwsbrief') and not data.get('group') and self.user.role not in ('leiding', 'beheerder'):
            raise forms.ValidationError('Kies één van je groepen.')
        return data
