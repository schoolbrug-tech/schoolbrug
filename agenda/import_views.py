from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from accounts.access import groups_for
from accounts.permissions import portal_permission, can, require_action
from accounts.previews import store_preview, load_preview
from .importing import parse_calendar, apply_calendar


class CalendarImportForm(forms.Form):
    file = forms.FileField(label='Geëxporteerd agendabestand (.ics)')
    group = forms.ModelChoiceField(queryset=None, required=False, label='Doelgroep (leeg = hele school)')
    source_name = forms.CharField(max_length=64, initial='Schoolkalender', label='Bronnaam',
        help_text='Gebruik bij een volgende import dezelfde naam om gebeurtenissen bij te werken.')
    notify = forms.BooleanField(required=False, label='Ouders informeren met één mededeling over deze import')
    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['group'].queryset = groups_for(user)
        self.fields['group'].required = user.role not in ('leiding', 'beheerder') and not user.is_superuser
        self.fields['notify'].disabled = not can(user, 'communicate_groups')


@login_required
@portal_permission('manage_agenda')
def import_calendar(request):
    key = 'pending_calendar_import'
    if request.method == 'POST' and request.POST.get('action') == 'cancel':
        request.session.pop(key, None)
        return redirect('import_calendar')
    if request.method == 'POST' and request.POST.get('action') == 'apply':
        preview = load_preview(request, key, request.POST.get('token', ''))
        if not preview:
            messages.error(request, 'Dit importvoorbeeld is verlopen of vervangen. Upload opnieuw.')
            return redirect('import_calendar')
        group = get_object_or_404(groups_for(request.user), pk=preview['group_id']) if preview['group_id'] else None
        if group is None and request.user.role not in ('leiding', 'beheerder') and not request.user.is_superuser:
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        if preview['notify']:
            require_action(request.user, 'communicate_groups')
        from django.db import transaction
        with transaction.atomic():
            counts = apply_calendar(request.user, group, preview['source_name'], preview['rows'])
            if preview['notify'] and (counts['created'] or counts['updated']):
                notify_import(request.user, group, counts)
        request.session.pop(key, None)
        messages.success(request, f"Agenda geïmporteerd: {counts['created']} nieuw, {counts['updated']} bijgewerkt en {counts['unchanged']} ongewijzigd.")
        return redirect('agenda_lijst_placeholder')
    form = CalendarImportForm(request.POST if request.method == 'POST' else None, request.FILES or None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        try:
            rows = parse_calendar(form.cleaned_data['file'])
        except ValueError as exc:
            form.add_error('file', str(exc))
        else:
            group = form.cleaned_data['group']
            preview = store_preview(request, key, {'rows': rows, 'group_id': group.pk if group else None,
                'group_name': group.naam if group else 'Hele school', 'source_name': form.cleaned_data['source_name'],
                'notify': form.cleaned_data['notify']})
            return render(request, 'agenda/import_preview.html', {'preview': preview, 'rows': rows[:100]})
    return render(request, 'agenda/import_form.html', {'form': form})


def notify_import(user, group, counts):
    from django.utils import timezone
    from accounts.models import AppUser
    from communication.models import MessageThread, Message, MessageRecipient
    from communication.push import enqueue
    parents = AppUser.objects.filter(school=user.school, role__in=['ouder', 'verzorger'], is_active=True,
        actief=True, kinderen__student__actief=True, kinderen__student__school=user.school)
    if group:
        parents = parents.filter(kinderen__student__groep=group)
    thread = MessageThread.objects.create(school=user.school, groep=group, created_by=user,
        kind='mededeling', title='De schoolagenda is bijgewerkt')
    MessageRecipient.objects.bulk_create([MessageRecipient(thread=thread, user=parent) for parent in parents.distinct()])
    MessageRecipient.objects.get_or_create(thread=thread, user=user, defaults={'read_at': timezone.now()})
    message = Message.objects.create(thread=thread, sender=user,
        body=f"Er staan {counts['created']} nieuwe en {counts['updated']} bijgewerkte gebeurtenissen in de agenda. Bekijk de agenda voor de actuele data en tijden.")
    enqueue(message)
