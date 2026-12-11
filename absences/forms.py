from django import forms
from .models import Absence

class AbsenceForm(forms.ModelForm):
    class Meta:
        model = Absence
        fields = ['datum','eind_datum','start_tijd','eind_tijd','type','reden']
        widgets = {'datum':forms.DateInput(attrs={'type':'date'}), 'eind_datum':forms.DateInput(attrs={'type':'date'}),
            'start_tijd':forms.TimeInput(attrs={'type':'time'}), 'eind_tijd':forms.TimeInput(attrs={'type':'time'}),
            'reden':forms.Textarea(attrs={'rows':3})}
    def clean(self):
        data = super().clean()
        if data.get('datum') and data.get('eind_datum') and data['eind_datum'] < data['datum']:
            self.add_error('eind_datum', 'De einddatum ligt voor de begindatum.')
        if data.get('type') not in ('ziek','gecertificeerd_ziek') and not data.get('eind_datum'):
            data['eind_datum'] = data.get('datum')
        if data.get('start_tijd') and data.get('eind_tijd') and data.get('eind_datum') == data.get('datum') and data['eind_tijd'] <= data['start_tijd']:
            self.add_error('eind_tijd','De eindtijd moet na de begintijd liggen.')
        return data

class StaffAbsenceForm(AbsenceForm):
    class Meta(AbsenceForm.Meta):
        fields = ['student'] + AbsenceForm.Meta.fields + ['status']
