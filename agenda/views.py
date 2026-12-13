from datetime import timezone as utc_timezone, datetime, timedelta
from dataclasses import dataclass
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from accounts.access import visible_group_items, children_for, is_staff, groups_for
from .models import AgendaItem, CalendarSubscription, nieuwe_token

@login_required
def agenda_lijst(request):
    from .read_state import annotate_unseen, mark_viewed
    items = annotate_unseen(request.user, calendar_events(request.user))
    from .calendar import month_context
    context = month_context(request.GET, items)
    sub, _ = CalendarSubscription.objects.get_or_create(user=request.user)
    from django.urls import reverse
    feed_url = request.build_absolute_uri(reverse('ical_feed', args=[sub.ics_token]))
    from .week import week_context
    context.update(week_context(request.GET,items))
    if request.GET.get('view')=='week':
        context['view_mode']='week';context['items']=context['day_events']
    context['feed_url'] = feed_url
    # Only the events displayed in this list/day/month count as viewed.
    # Fetching the private iCal feed never clears the in-app badge.
    mark_viewed(request.user, context['items'])
    return render(request, 'agenda/list.html', context)

@login_required
@require_POST
def reset_feed(request):
    sub, _ = CalendarSubscription.objects.get_or_create(user=request.user)
    sub.ics_token = nieuwe_token()
    sub.save(update_fields=['ics_token'])
    return redirect('agenda_lijst_placeholder')

def escape(value):
    return str(value).replace('\\', '\\\\').replace('\r\n', '\n').replace('\r', '\n').replace('\n', '\\n').replace(';', '\\;').replace(',', '\\,')

def fold_line(line):
    # RFC 5545: fold after at most 75 octets, preserving UTF-8 code points.
    result, current = [], ''
    for char in line:
        if len((current + char).encode('utf-8')) > 75:
            result.append(current)
            current = ' '
        current += char
    result.append(current)
    return '\r\n'.join(result)

def stamp(value):
    return value.astimezone(utc_timezone.utc).strftime('%Y%m%dT%H%M%SZ')

def ical_feed(request, token):
    sub = get_object_or_404(CalendarSubscription, ics_token=token, user__is_active=True,
        user__actief=True, user__school__actief=True)
    items = calendar_events(sub.user)
    lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//SchoolBrug//NL', 'CALSCALE:GREGORIAN']
    for item in items:
        lines += ['BEGIN:VEVENT', f'UID:{item.uid}@schoolbrug',
                  f'DTSTAMP:{stamp(item.created_at)}', (f"DTSTART;VALUE=DATE:{timezone.localtime(item.start_tijd).strftime('%Y%m%d')}" if item.all_day else f'DTSTART:{stamp(item.start_tijd)}')]
        if item.eind_tijd:
            lines.append(f"DTEND;VALUE=DATE:{timezone.localtime(item.eind_tijd).strftime('%Y%m%d')}" if item.all_day else f'DTEND:{stamp(item.eind_tijd)}')
        if item.location: lines.append(f'LOCATION:{escape(item.location)}')
        lines += [f'SUMMARY:{escape(item.title)}', f'DESCRIPTION:{escape(item.beschrijving)}', 'END:VEVENT']
    lines.append('END:VCALENDAR')
    response = HttpResponse('\r\n'.join(fold_line(line) for line in lines)+'\r\n', content_type='text/calendar; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename=agenda.ics'
    response['Cache-Control'] = 'private, no-store'
    response['Referrer-Policy'] = 'no-referrer'
    return response


@dataclass
class CalendarEvent:
    uid: str
    title: str
    beschrijving: str
    start_tijd: object
    eind_tijd: object
    created_at: object
    label: str
    location: str = ''
    all_day: bool = False
    def get_kind_display(self): return self.label

    @property
    def display_end(self):
        if self.all_day and self.eind_tijd and self.eind_tijd > self.start_tijd:
            return self.eind_tijd - timedelta(microseconds=1)
        return self.eind_tijd


def calendar_events(user):
    from activities.models import Activity
    from conversations.models import ConversationBooking
    events = [CalendarEvent(f'agenda-{a.pk}', a.title, a.beschrijving, a.start_tijd, a.eind_tijd,
                            a.created_at, 'Agenda-item',location=a.locatie,all_day=a.all_day) for a in visible_group_items(AgendaItem.objects.filter(cancelled=False), user)]
    events += [CalendarEvent(f'activity-{a.pk}', a.titel, a.beschrijving, a.start_tijd, a.eind_tijd,
                             a.created_at, 'Activiteit',location=a.locatie,all_day=a.all_day) for a in visible_group_items(Activity.objects.all(), user)]
    bookings = ConversationBooking.objects.exclude(status='geannuleerd').filter(slot__groep__school=user.school)
    if is_staff(user):
        bookings = bookings.filter(slot__mentor=user, slot__groep__in=groups_for(user))
    else:
        bookings = bookings.filter(ouder=user, student__in=children_for(user))
    for booking in bookings.select_related('slot','student'):
        slot = booking.slot
        start = timezone.make_aware(datetime.combine(slot.datum,slot.start_tijd))
        end = timezone.make_aware(datetime.combine(slot.datum,slot.eind_tijd))
        events.append(CalendarEvent(f'booking-{booking.pk}', f'Oudergesprek {booking.student.voornaam}',
            slot.groep.naam, start, end, booking.created_at, 'Oudergesprek'))
    return sorted(events,key=lambda event:event.start_tijd)
