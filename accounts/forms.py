from django import forms
from django.conf import settings
from .models import AppUser

class SettingsForm(forms.ModelForm):
    personal_reminder_minutes=forms.TypedChoiceField(label='Persoonlijke herinnering aan ongelezen berichten',choices=[(0,'Uitgeschakeld'),(60,'Hoogstens eenmaal per uur'),(1440,'Hoogstens eenmaal per dag')],coerce=int,required=False,empty_value=0,help_text='Optioneel, via push op aangemelde apparaten. Alleen nog relevante ongelezen gesprekken; stiltemodus en meldingsvoorkeuren blijven gelden.')
    theme=forms.ChoiceField(label='Weergave',choices=[('light','Licht'),('dark','Donker'),('contrast','Hoog contrast')],required=False,help_text='Licht is de standaard. Een donkere apparaatinstelling verandert de weergave niet automatisch.')
    news=forms.BooleanField(label='Push bij school- en groepsnieuws',required=False)
    chats=forms.BooleanField(label='Push bij gesprekken',required=False)
    agenda=forms.BooleanField(label='Push bij activiteiten en agenda',required=False)
    taalpref = forms.ChoiceField(label='Taal voor vertalingen', choices=[('nl','Nederlands'),('en','English'),('ar','العربية'),('pl','Polski'),('tr','Türkçe'),('de','Deutsch'),('fr','Français'),('uk','Українська')])
    quiet_start = forms.TimeField(required=False, widget=forms.TimeInput(attrs={'type': 'time'}), label='Pushmeldingen pauzeren vanaf', help_text='Optioneel. Berichten blijven binnenkomen en zijn gewoon leesbaar. Alleen pushmeldingen worden uitgesteld.')
    quiet_end = forms.TimeField(required=False, widget=forms.TimeInput(attrs={'type': 'time'}), label='Pushmeldingen hervatten om', help_text='Na deze tijd worden nog relevante, ongelezen meldingen verstuurd. Laat beide tijden leeg om deze optie uit te zetten. De tijden volgen de tijdzone van de schoolserver.')
    class Meta:
        model = AppUser
        fields = ['voornaam', 'achternaam', 'email', 'telefoon', 'adres', 'postcode', 'plaats', 'taalpref']
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.initial['theme']='light' if self.instance.theme=='system' else self.instance.theme
        self.initial['personal_reminder_minutes']=self.instance.personal_reminder_minutes
        for name in ('news','chats','agenda'):self.initial[name]=self.instance.notification_options.get(name,True)
        from .access import groups_for
        from .models import GroupNotificationPreference
        stored=dict(GroupNotificationPreference.objects.filter(user=self.instance).values_list('group_id','enabled')) if self.instance.pk else {}
        for group in groups_for(self.instance) if self.instance.pk else []:
            self.fields['group_'+str(group.pk)]=forms.BooleanField(label='Push voor '+group.naam,required=False,initial=stored.get(group.pk,True))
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
