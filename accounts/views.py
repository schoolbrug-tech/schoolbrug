"""Portalen + rollenmiddleware.
Gouden toegangsregel: ouder ziet alleen eigen kinderen; staff alleen eigen school."""
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.core.exceptions import PermissionDenied
from accounts.access import children_for, groups_for, is_staff
from django.utils import timezone

from accounts.models import LearningGroup
from students.models import Student
from absences.models import Absence

@login_required
def home(request):
    if is_staff(request.user):
        return staff_portal(request)
    return parent_portal(request)


@login_required
def parent_portal(request):
    """Row-level filtering: alleen kinderen via student_guardian-koppeling."""
    kinderen = children_for(request.user).order_by("achternaam", "voornaam")
    groepen = list(groups_for(request.user))
    from communication.class_chats import ensure_annual_chat
    for groep in groepen:
        ensure_annual_chat(groep,request.user)
        groep.children_names = ', '.join(k.voornaam for k in kinderen if k.groep_id == groep.pk)
    from agenda.views import calendar_events
    vandaag = timezone.localdate()
    from django.db.models import Q
    from communication.models import MessageRecipient
    from communication.access import user_threads
    urgent_members=MessageRecipient.objects.filter(user=request.user,thread__in=user_threads(request.user),thread__urgent=True,thread__closed=False).filter(
        Q(thread__requires_confirmation=False,read_at=None)|Q(thread__requires_confirmation=True,confirmed_at=None)).select_related('thread').order_by('-thread__created_at')[:5]
    ctx = {
        'urgent_members':urgent_members,
        'kinderen': kinderen,
        'groepen': groepen,
        'agenda_preview': calendar_events(request.user)[:3],
        'vandaag': vandaag,
        'is_staff': is_staff(request.user),
        'absenties': Absence.objects.filter(student__in=kinderen).select_related('student')[:30],
    }
    return render(request, 'portal/ouders.html', ctx)


@login_required
def staff_portal(request):
    if not is_staff(request.user):
        raise PermissionDenied
    groepen = groups_for(request.user)
    ctx = {
        'groepen': groepen,
        'vandaag': timezone.localdate(),
        'is_staff': True,
    }
    return render(request, 'portal/leerkracht.html', ctx)


@login_required
def instellingen(request):
    from .forms import SettingsForm
    from django.contrib import messages
    from django.shortcuts import redirect
    from .portal_features import snapshot,record_change
    before=snapshot(request.user)
    form = SettingsForm(request.POST or None, instance=request.user, initial=request.user.stiltemodus)
    if request.method == 'POST' and form.is_valid():
        user = form.save(commit=False)
        user.stiltemodus = {key: form.cleaned_data[key].isoformat() if form.cleaned_data.get(key) else ''
                           for key in ['quiet_start', 'quiet_end']}
        user.theme=form.cleaned_data.get('theme') or user.theme
        user.notification_options={name:form.cleaned_data[name] for name in ('news','chats','agenda')}
        from datetime import timedelta
        frequency=form.cleaned_data.get('personal_reminder_minutes',0)
        if frequency!=user.personal_reminder_minutes:
            user.personal_reminder_minutes=frequency
            user.next_personal_reminder_at=timezone.now()+timedelta(minutes=frequency) if frequency else None
        user.save()
        from .models import GroupNotificationPreference
        for group in groups_for(user):
            GroupNotificationPreference.objects.update_or_create(user=user,group=group,defaults={'enabled':form.cleaned_data.get('group_'+str(group.pk),True)})
        record_change(request,'Contactgegevens gewijzigd',before,snapshot(user),subject=user)
        messages.success(request, 'Instellingen opgeslagen.')
        return redirect('instellingen')
    return render(request, 'shared/form.html', {'form': form, 'title': 'Mijn gegevens, meldingen en weergave'})
