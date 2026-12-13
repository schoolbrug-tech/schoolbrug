from accounts.models import GroupNotificationPreference
from accounts.access import groups_for


def enabled(user,thread):
    if thread.sealed_at:return False
    from activities.models import Activity
    activity=Activity.objects.filter(thread=thread).first()
    category=thread.notification_category or ('agenda' if activity else 'news' if thread.kind in ('mededeling','nieuwsbrief') else 'chats')
    if not user.notification_options.get(category,True):return False
    ids=list(activity.groepen.values_list('pk',flat=True)) if activity else []
    if not ids and thread.groep_id:ids=[thread.groep_id]
    if not ids:return True
    accessible=set(groups_for(user).filter(pk__in=ids).values_list('pk',flat=True))
    muted=set(GroupNotificationPreference.objects.filter(user=user,group_id__in=ids,enabled=False).values_list('group_id',flat=True))
    return bool(accessible-muted)
