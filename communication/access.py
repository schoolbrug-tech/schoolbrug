from django.db.models import Q
from accounts.access import is_staff, children_for, students_for_staff, groups_for
from .models import MessageThread

def user_threads(user):
    threads = MessageThread.objects.filter(school=user.school, ontvangers__user=user)
    students = students_for_staff(user) if is_staff(user) else children_for(user)
    if not user.school.actief or not user.is_active or not user.actief:return threads.none()
    from .class_chats import chats_for
    threads=threads.filter(~Q(kind='ouderchat') | Q(class_parent_chat__in=chats_for(user)))
    current=threads.filter(sealed_at=None).filter(Q(student__isnull=True) | Q(student__in=students)).filter(
        Q(groep__isnull=True) | Q(groep__in=groups_for(user))).distinct()
    from activities.models import Activity
    from accounts.access import visible_group_items
    current=current.filter(Q(activity__isnull=True)|Q(activity__in=visible_group_items(Activity.objects.all(),user)))
    if not is_staff(user) and not students.exists():current=current.none()
    from accounts.year_archive import archive_threads
    return MessageThread.objects.filter(Q(pk__in=current.values('pk'))|Q(pk__in=archive_threads(user).values('pk'))).distinct()
