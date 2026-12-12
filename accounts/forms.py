from django import forms
from django.conf import settings
from .models import AppUser

class SettingsForm(forms.ModelForm):
    taalpref = forms.ChoiceField(label='Taal voor vertalingen', choices=[('nl','Nederlands'),('en','English'),('ar','العربية'),('pl','Polski'),('tr','Türkçe'),('de','Deutsch'),('fr','Français'),('uk','Українська')])
    quiet_start = forms.TimeField(required=False, widget=forms.TimeInput(attrs={'type': 'time'}), label='Stil vanaf')
    quiet_end = forms.TimeField(required=False, widget=forms.TimeInput(attrs={'type': 'time'}), label='Stil tot')
    class Meta:
        model = AppUser
        fields = ['voornaam', 'achternaam', 'email', 'telefoon', 'taalpref']
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        if not settings.TRANSLATION_ENABLED:
            self.fields.pop('taalpref', None)
        if self.instance.pk and self.instance.school.login_email_code_required:
            self.fields['email'].disabled=True
            self.fields['email'].help_text='De school controleert een wijziging van het adres voor inlogcodes.'
    def clean(self):
        data = super().clean()
        if bool(data.get('quiet_start')) != bool(data.get('quiet_end')):
            raise forms.ValidationError('Vul beide tijden van de stiltemodus in.')
        return data
