"""Annual parent-only chats; pupil links, participation and year remain access boundaries."""
from django.db import transaction
from django.utils import timezone
from accounts.models import AppUser,LearningGroup,SchoolYear
from accounts.access import is_staff,groups_for
from .models import ClassParentChat,ClassChatMembership,MessageRecipient,MessageThread


def current_year(group):
    today=timezone.localdate()
    years=SchoolYear.objects.filter(school=group.school,start_date__lte=today,end_date__gte=today)
    if group.schoolyear_id:years=years.filter(pk=group.schoolyear_id)
    return years.first() if years.count()==1 else None


def eligible_users(chat):
    return AppUser.objects.filter(school=chat.group.school,is_active=True,actief=True,
        role__in=['ouder','verzorger'],kinderen__student__groep=chat.group,
        kinderen__student__school=chat.group.school,kinderen__student__actief=True).distinct()


def chats_for(user):
    if is_staff(user):return ClassParentChat.objects.none()
    today=timezone.localdate()
    from django.db.models import Q,F
    return ClassParentChat.objects.filter(group__school=user.school,group__parent_chat_mode='parents_only',
        group__in=groups_for(user),mode='parents_only',archived=False,
        schoolyear__school=user.school,schoolyear__start_date__lte=today,schoolyear__end_date__gte=today,
        memberships__user=user,memberships__active=True,memberships__removed_by_school=False).filter(
        Q(group__schoolyear__isnull=True)|Q(group__schoolyear=F('schoolyear')))


def sync_members(chat):
    eligible=eligible_users(chat).filter(id__in=chat.memberships.filter(active=True,removed_by_school=False).values('user_id'))
    chat.thread.ontvangers.exclude(user__in=eligible).delete()
    read_at=timezone.now() if not chat.thread.berichten.exists() else None
    MessageRecipient.objects.bulk_create([MessageRecipient(thread=chat.thread,user=user,read_at=read_at) for user in eligible],ignore_conflicts=True)


@transaction.atomic
def ensure_annual_chat(group,actor):
    group=LearningGroup.objects.select_for_update(of=('self',)).select_related('school','schoolyear').get(pk=group.pk)
    year=current_year(group)
    if group.parent_chat_mode!='parents_only' or not year:return None
    old=ClassParentChat.objects.filter(group=group,archived=False).exclude(schoolyear=year)
    MessageThread.objects.filter(pk__in=old.values('thread_id')).update(closed=True)
    old.update(archived=True)
    chat=ClassParentChat.objects.filter(group=group,schoolyear=year).first()
    if chat is None:
        thread=MessageThread.objects.create(school=group.school,groep=group,kind='ouderchat',created_by=actor,
            title=f'Ouderchat {group.naam} — {year.label}')
        chat=ClassParentChat.objects.create(group=group,schoolyear=year,mode='parents_only',thread=thread)
    if chat.archived:return None
    ClassChatMembership.objects.bulk_create([ClassChatMembership(chat=chat,user=parent)
        for parent in eligible_users(chat)],ignore_conflicts=True)
    sync_members(chat)
    return chat
