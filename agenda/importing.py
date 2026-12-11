from datetime import datetime, time
from pathlib import Path
from django.db import transaction
from django.utils import timezone
from icalendar import Calendar
from accounts.models import School
from .models import AgendaItem


def as_datetime(value):
    if not isinstance(value, datetime):
        value = datetime.combine(value, time.min)
    return timezone.make_aware(value) if timezone.is_naive(value) else value


def parse_calendar(file):
    if Path(file.name).suffix.lower() != '.ics':
        raise ValueError('Kies een .ics-bestand dat uit je agenda is geëxporteerd.')
    raw = file.read(2 * 1024 * 1024 + 1)
    if len(raw) > 2 * 1024 * 1024:
        raise ValueError('Het agendabestand mag maximaal 2 MB groot zijn.')
    try:
        calendar = Calendar.from_ical(raw)
    except Exception:
        raise ValueError('Het bestand is geen leesbare iCalendar-agenda.')
    rows, seen = [], set()
    for event in calendar.walk('VEVENT'):
        if len(rows) >= 500:
            raise ValueError('Importeer maximaal 500 gebeurtenissen tegelijk.')
        if any(key in event for key in ('RRULE', 'RDATE', 'EXDATE', 'RECURRENCE-ID')):
            raise ValueError('Herhalende afspraken worden nog niet geïmporteerd. Gebruik afzonderlijke gebeurtenissen.')
        uid = str(event.get('UID', '')).strip()
        title = str(event.get('SUMMARY', '')).strip()
        if not uid or len(uid) > 255 or uid in seen:
            raise ValueError('Iedere gebeurtenis moet een eigen geldige UID hebben.')
        if not title or len(title) > 200 or 'DTSTART' not in event:
            raise ValueError('Iedere gebeurtenis moet een titel (maximaal 200 tekens) en begindatum hebben.')
        try:
            original = event['DTSTART'].dt
            start = as_datetime(original)
            finish = as_datetime(event['DTEND'].dt) if 'DTEND' in event else start + event['DURATION'].dt if 'DURATION' in event else None
            if finish and finish <= start:
                raise ValueError()
        except (ValueError, TypeError, AttributeError, OverflowError):
            raise ValueError('Een gebeurtenis heeft een ongeldige datum of eindtijd.')
        description = str(event.get('DESCRIPTION', ''))
        location = str(event.get('LOCATION', ''))
        if len(description) > 10000 or len(location) > 200:
            raise ValueError('Een omschrijving of locatie is te lang.')
        seen.add(uid)
        rows.append({'uid': uid, 'title': title, 'description': description, 'location': location,
                     'start': start.isoformat(), 'end': finish.isoformat() if finish else None,
                     'all_day': not isinstance(original, datetime),
                     'cancelled': str(event.get('STATUS', '')).upper() == 'CANCELLED'})
    if not rows:
        raise ValueError('Het bestand bevat geen gebeurtenissen.')
    return rows


@transaction.atomic
def apply_calendar(user, group, source_name, rows):
    School.objects.select_for_update().get(pk=user.school_id)
    source = f"ics:{group.pk if group else 'school'}:{source_name.casefold()}"
    counts = {'created': 0, 'updated': 0, 'unchanged': 0}
    for row in rows:
        values = {'title': row['title'], 'beschrijving': row['description'], 'locatie': row['location'],
                  'start_tijd': datetime.fromisoformat(row['start']),
                  'eind_tijd': datetime.fromisoformat(row['end']) if row['end'] else None,
                  'all_day': row['all_day'], 'cancelled': row['cancelled']}
        item = AgendaItem.objects.filter(school=user.school, external_source=source, external_uid=row['uid']).first()
        if item is None:
            AgendaItem.objects.create(school=user.school, groep=group, created_by=user,
                external_source=source, external_uid=row['uid'], **values)
            counts['created'] += 1
        elif any(getattr(item, field) != value for field, value in values.items()):
            for field, value in values.items():
                setattr(item, field, value)
            item.save(update_fields=list(values))
            counts['updated'] += 1
        else:
            counts['unchanged'] += 1
    return counts
