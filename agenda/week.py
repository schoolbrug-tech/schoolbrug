from datetime import date,timedelta
from django.utils import timezone


def week_context(params,events):
    today=timezone.localdate()
    try:selected=date.fromisoformat(params.get('day',''))
    except ValueError:selected=today
    if not 1901<=selected.year<=2099:selected=today
    start=selected-timedelta(days=selected.weekday())
    days=[]
    for offset in range(7):
        day=start+timedelta(days=offset)
        matching=[]
        for event in events:
            first=timezone.localtime(event.start_tijd).date()
            final=timezone.localtime(event.eind_tijd-timedelta(microseconds=1)).date() if event.eind_tijd and event.eind_tijd>event.start_tijd else first
            if first<=day<=final:matching.append(event)
        days.append({'date':day,'selected':day==selected,'today':day==today,'events':matching})
    return {'week_days':days,'week_previous':(start-timedelta(days=7)).isoformat(),'week_next':(start+timedelta(days=7)).isoformat(),
        'today':today,'week_selected':selected,'day_events':days[selected.weekday()]['events']}
