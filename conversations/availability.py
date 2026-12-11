"""Publish weekly availability as bounded, non-overlapping conversation slots."""
import re
from datetime import date, datetime, timedelta
from django import forms
from django.db import transaction
from django.utils import timezone
from accounts.models import AppUser
from .models import ConversationSlot


class AvailabilityForm(forms.Form):
    group = forms.ModelChoiceField(queryset=None, label='Klas')
    weeks = forms.CharField(max_length=250, label='Weken', help_text='Bijvoorbeeld 2027-W05, 2027-W06, 2027-W08. Maximaal 12 weken.')
    weekdays = forms.MultipleChoiceField(choices=[(str(n),label) for n,label in enumerate(['Maandag','Dinsdag','Woensdag','Donderdag','Vrijdag','Zaterdag','Zondag'],1)],widget=forms.CheckboxSelectMultiple,label='Dagen')
    start = forms.TimeField(widget=forms.TimeInput(attrs={'type':'time'}),label='Beschikbaar vanaf')
    end = forms.TimeField(widget=forms.TimeInput(attrs={'type':'time'}),label='Beschikbaar tot')
    minutes = forms.IntegerField(min_value=5,max_value=120,initial=10,label='Gespreksduur (minuten)')
    pause = forms.IntegerField(min_value=0,max_value=60,initial=0,label='Pauze tussen gesprekken (minuten)')

    def __init__(self,*args,user,**kwargs):
        super().__init__(*args,**kwargs)
        from accounts.access import groups_for
        self.fields['group'].queryset=groups_for(user)

    def clean(self):
        data=super().clean()
        if self.errors:return data
        if data['end']<=data['start']:raise forms.ValidationError('De eindtijd moet na de begintijd liggen.')
        weeks=re.split(r'[,;\s]+',data['weeks'].strip())
        if not 1<=len(weeks)<=12:raise forms.ValidationError('Kies één tot twaalf weken.')
        rows={}
        try:
            for week in weeks:
                match=re.fullmatch(r'(\d{4})-[Ww](\d{1,2})',week)
                if not match:raise ValueError()
                for weekday in data['weekdays']:
                    day=date.fromisocalendar(int(match[1]),int(match[2]),int(weekday))
                    if not timezone.localdate()<=day<=timezone.localdate()+timedelta(days=730):
                        raise forms.ValidationError('Kies dagen vanaf vandaag tot maximaal twee jaar vooruit.')
                    cursor=datetime.combine(day,data['start']);end=datetime.combine(day,data['end'])
                    while cursor+timedelta(minutes=data['minutes'])<=end:
                        finish=cursor+timedelta(minutes=data['minutes'])
                        row={'date':day.isoformat(),'start':cursor.time().isoformat(),'end':finish.time().isoformat()}
                        rows[(row['date'],row['start'])]=row
                        if len(rows)>300:raise forms.ValidationError('Publiceer maximaal 300 gesprekken tegelijk.')
                        cursor=finish+timedelta(minutes=data['pause'])
        except ValueError:raise forms.ValidationError('Gebruik geldige ISO-weken, bijvoorbeeld 2027-W05.')
        if not rows:raise forms.ValidationError('Er past geen gesprek in deze beschikbaarheid.')
        data['rows']=sorted(rows.values(),key=lambda row:(row['date'],row['start']))
        return data


@transaction.atomic
def publish_slots(teacher,group,rows):
    # Also used by the single-slot screen, so concurrent publication shares one lock.
    AppUser.objects.select_for_update().get(pk=teacher.pk)
    create=[];existing=0
    for row in rows:
        clashes=ConversationSlot.objects.filter(mentor=teacher,datum=row['date'],start_tijd__lt=row['end'],eind_tijd__gt=row['start'])
        same=clashes.filter(groep=group,start_tijd=row['start'],eind_tijd=row['end'])
        if clashes.exclude(pk__in=same.values('pk')).exists():
            raise ValueError(f"Overlap op {row['date']} om {row['start'][:5]}. Er is niets gepubliceerd.")
        if same.exists():existing+=1
        else:create.append(ConversationSlot(groep=group,mentor=teacher,datum=row['date'],start_tijd=row['start'],eind_tijd=row['end']))
    ConversationSlot.objects.bulk_create(create)
    return len(create),existing
