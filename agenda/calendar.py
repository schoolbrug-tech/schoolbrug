"""Month presentation of events already filtered by the user's permissions."""
import calendar
from datetime import date, timedelta

from django.utils import timezone


def month_context(params, events):
    today = timezone.localdate()
    try:
        month = date.fromisoformat(params.get('month', '') + '-01')
        if not 1900 <= month.year <= 2100:
            raise ValueError
    except (ValueError, TypeError):
        month = today.replace(day=1)
    last = month.replace(day=calendar.monthrange(month.year, month.month)[1])
    selected = None
    try:
        selected = date.fromisoformat(params.get('day', ''))
        if not month <= selected <= last:
            selected = None
    except (ValueError, TypeError):
        pass

    by_day = {}
    month_events = []
    for event in events:
        start = timezone.localtime(event.start_tijd)
        # iCalendar end dates are exclusive, including all-day holiday ranges.
        end = (timezone.localtime(event.eind_tijd) - timedelta(microseconds=1)
               if event.eind_tijd and event.eind_tijd > event.start_tijd else start)
        first_day, final_day = max(start.date(), month), min(max(start.date(), end.date()), last)
        if first_day > final_day:
            continue
        month_events.append(event)
        for offset in range((final_day - first_day).days + 1):
            by_day.setdefault(first_day + timedelta(days=offset), []).append(event)

    weeks = []
    for week in calendar.Calendar(firstweekday=0).monthdatescalendar(month.year, month.month):
        weeks.append([{
            'date': day, 'in_month': day.month == month.month,
            'today': day == today, 'selected': day == selected,
            'events': by_day.get(day, []),
        } for day in week])
    mode = 'month' if params.get('view') == 'month' else 'list'
    return {
        'view_mode': mode, 'month': month, 'weeks': weeks,
        'previous_month': (month - timedelta(days=1)).strftime('%Y-%m') if month.year > 1900 or month.month > 1 else '',
        'next_month': (last + timedelta(days=1)).strftime('%Y-%m') if month.year < 2100 or month.month < 12 else '',
        'current_month': today.strftime('%Y-%m'), 'selected_day': selected,
        'items': events if mode == 'list' else by_day.get(selected, []) if selected else month_events,
    }
