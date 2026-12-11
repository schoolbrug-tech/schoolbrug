"""Track the exact visible event version seen by each user, across devices."""
import hashlib
import json

from .models import CalendarReadState


def event_version(event):
    values = [event.title, event.beschrijving, event.start_tijd.isoformat(),
              event.eind_tijd.isoformat() if event.eind_tijd else None,
              event.location, event.all_day, event.label]
    return hashlib.sha256(json.dumps(values, ensure_ascii=False).encode()).hexdigest()


def annotate_unseen(user, events):
    seen = dict(CalendarReadState.objects.filter(user=user).values_list('event_uid', 'version'))
    for event in events:
        event.version = event_version(event)
        event.is_new = seen.get(event.uid) != event.version
    return events


def unseen_count(user):
    from .views import calendar_events
    return sum(event.is_new for event in annotate_unseen(user, calendar_events(user)))


def mark_viewed(user, events):
    states = [CalendarReadState(user=user, event_uid=event.uid, version=event.version)
              for event in events if event.is_new]
    if states:
        CalendarReadState.objects.bulk_create(states, update_conflicts=True,
            unique_fields=['user', 'event_uid'], update_fields=['version'])
