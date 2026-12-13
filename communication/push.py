import json
from datetime import time, timedelta
from urllib.parse import urlsplit
from django.conf import settings
from django.db.models import F
from django.utils import timezone
from pywebpush import webpush, WebPushException
from .models import PendingPush


def valid_endpoint(endpoint):
    try:
        url = urlsplit(endpoint)
        host = url.hostname or ''
        allowed = settings.WEBPUSH_ALLOWED_HOSTS
        return (url.scheme == 'https' and url.port in (None, 443) and not url.username and not url.password
                and any(host == h or host.endswith('.' + h) for h in allowed))
    except (ValueError, TypeError):
        return False


def quiet_now(user, now=None):
    now = timezone.localtime(now or timezone.now()).time().replace(tzinfo=None)
    try:
        start = time.fromisoformat(user.stiltemodus.get('quiet_start', ''))
        end = time.fromisoformat(user.stiltemodus.get('quiet_end', ''))
    except (ValueError, TypeError):
        return False
    return start <= now < end if start < end else (now >= start or now < end) if start != end else False


def enqueue(message):
    users = message.thread.ontvangers.filter(user__school=message.thread.school,
        user__is_active=True, user__actief=True, muted=False).exclude(user=message.sender)
    from .notification_preferences import enabled
    users=[r for r in users if enabled(r.user,message.thread)]
    PendingPush.objects.bulk_create([PendingPush(user_id=r.user_id, message=message, due_at=timezone.now())
                                    for r in users], ignore_conflicts=True)


def dispatch(limit=100):
    if not settings.WEBPUSH_PRIVATE_KEY or not settings.WEBPUSH_SUBJECT:
        return 0
    count = 0
    for candidate in PendingPush.objects.filter(sent_at=None, due_at__lte=timezone.now(), attempts__lt=5).order_by('due_at')[:limit]:
        now = timezone.now()
        # Atomic lease prevents multiple workers processing the same delivery.
        if not PendingPush.objects.filter(pk=candidate.pk, sent_at=None, due_at__lte=now).update(due_at=now+timedelta(minutes=5)):
            continue
        candidate.refresh_from_db()
        user = candidate.user
        from .access import user_threads
        if not user_threads(user).filter(pk=candidate.message.thread_id).exists():
            PendingPush.objects.filter(pk=candidate.pk).update(sent_at=now)
            continue
        member=candidate.message.thread.ontvangers.filter(user=user).first()
        if user.school_id != candidate.message.thread.school_id or not user.is_active or not user.actief or not user.school.actief or not member or member.muted:
            PendingPush.objects.filter(pk=candidate.pk).update(sent_at=now)
            continue
        if candidate.reminder_id:
            from .followup import pending
            needed=pending(member,candidate.reminder.purpose)
        else:
            needed=member.read_at is None
        from .notification_preferences import enabled
        if not enabled(user,candidate.message.thread):needed=False
        if not needed:
            PendingPush.objects.filter(pk=candidate.pk).update(sent_at=now)
            continue
        if quiet_now(user, now):
            continue
        failed = False
        for sub in user.push_subscriptions.all():
            if not valid_endpoint(sub.endpoint):
                sub.delete()
                continue
            try:
                webpush(subscription_info={'endpoint': sub.endpoint, 'keys': sub.keys},
                    data=json.dumps({'title': 'SchoolBrug', 'body': 'Er staat een herinnering voor je klaar.' if candidate.reminder_id else 'Er staat een urgent schoolbericht voor je klaar.' if candidate.message.thread.urgent else 'Je hebt een nieuw bericht.',
                                     'url': f'/berichten/{candidate.message.thread_id}/'}),
                    vapid_private_key=settings.WEBPUSH_PRIVATE_KEY,
                    vapid_claims={'sub': settings.WEBPUSH_SUBJECT}, timeout=15, ttl=3600)
            except WebPushException as exc:
                status = exc.response.status_code if exc.response is not None else None
                if status in (404, 410): sub.delete()
                else: failed = True
            except (ValueError, OSError):
                failed = True
        PendingPush.objects.filter(pk=candidate.pk).update(attempts=F('attempts')+1,
            sent_at=None if failed else now)
        count += 1
    return count
