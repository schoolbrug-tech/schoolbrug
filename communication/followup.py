"""Explicit receipts and bounded, recipient-specific follow-up."""
from datetime import timedelta
from django.core.exceptions import PermissionDenied,ObjectDoesNotExist
from django.db import transaction
from django.utils import timezone
from accounts.access import is_staff
from accounts.permissions import require_action
from .access import user_threads
from .models import MessageThread,MessageRecipient,MessageReminder,PendingPush


def require_manager(user,thread):
    if thread.sealed_at:raise PermissionDenied('Een schooljaararchief is alleen-lezen.')
    if not is_staff(user):raise PermissionDenied
    require_action(user,'communicate_personal' if thread.kind=='bericht' else 'communicate_groups')
    admin_form = (user.role == 'beheerder' or user.is_superuser) and user.school_id == thread.school_id and hasattr(thread, 'school_form')
    if not admin_form and not user_threads(user).filter(pk=thread.pk).exists():raise PermissionDenied


def user_threads_for_members(thread):
    from accounts.models import AppUser
    from students.models import StudentGuardian
    links = StudentGuardian.objects.filter(student__actief=True, student__school=thread.school,
        student__groep__school=thread.school, guardian__school=thread.school)
    if thread.student_id:
        links = links.filter(student_id=thread.student_id)
    if thread.groep_id:
        links = links.filter(student__groep_id=thread.groep_id)
    return AppUser.objects.filter(pk__in=links.values('guardian_id')).values('pk')


def eligible_members(thread):
    members=thread.ontvangers.filter(user__school=thread.school,user__role__in=['ouder','verzorger'],
        user__is_active=True,user__actief=True).exclude(user=thread.created_by).select_related('user__school')
    eligible_ids = user_threads_for_members(thread)
    return list(members.filter(user_id__in=eligible_ids))


def pending(member,purpose):
    thread=member.thread
    if thread.closed:return False
    if purpose=='confirmation':return thread.requires_confirmation and member.confirmed_at is None
    if purpose=='response':
        try:form=thread.school_form
        except ObjectDoesNotExist:return False
        return form.is_open and not form.submissions.filter(user=member.user).exists()
    return False


@transaction.atomic
def confirm_receipt(user,thread):
    thread=MessageThread.objects.select_for_update().get(pk=thread.pk)
    if user.role not in ('ouder','verzorger') or not user_threads(user).filter(pk=thread.pk).exists():raise PermissionDenied
    if not thread.requires_confirmation or thread.closed:raise ValueError('Dit bericht vraagt geen openstaande ontvangstbevestiging.')
    member=MessageRecipient.objects.get(thread=thread,user=user)
    if member.confirmed_at is None:
        member.confirmed_at=timezone.now();member.save(update_fields=['confirmed_at'])
    return member.confirmed_at


@transaction.atomic
def remind(user,thread,purpose):
    thread=MessageThread.objects.select_for_update().get(pk=thread.pk)
    require_manager(user,thread)
    now=timezone.now()
    # One publication per thread per day, even with multiple browser tabs/staff.
    if thread.reminders.filter(created_at__gt=now-timedelta(hours=24)).exists():
        raise ValueError('Voor dit bericht kan maximaal eenmaal per 24 uur een herinnering worden klaargezet.')
    members=[member for member in eligible_members(thread) if pending(member,purpose) and member.reminder_count<3
        and (not member.last_reminded_at or member.last_reminded_at<=now-timedelta(hours=24))]
    message=thread.berichten.order_by('sent_at','pk').first()
    if not members or not message:raise ValueError('Er zijn geen ouders die nu een herinnering kunnen ontvangen.')
    reminder=MessageReminder.objects.create(thread=thread,created_by=user,purpose=purpose,target_count=len(members))
    for member in members:
        member.reminder_count+=1;member.last_reminded_at=now;member.read_at=None;member.archived=False
    MessageRecipient.objects.bulk_update(members,['reminder_count','last_reminded_at','read_at','archived'])
    PendingPush.objects.bulk_create([PendingPush(user=member.user,message=message,reminder=reminder,due_at=now)
        for member in members if not member.muted])
    return reminder
