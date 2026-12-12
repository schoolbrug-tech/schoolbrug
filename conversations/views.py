from accounts.permissions import require_action
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone
from datetime import datetime, timedelta
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from accounts.access import is_staff, children_for, groups_for
from .models import ConversationBooking, ConversationSlot

@login_required
def tijdvakken(request):
    now = timezone.localtime()
    today = now.date()
    available = ConversationSlot.objects.filter(groep__in=groups_for(request.user)).filter(
        Q(datum__gt=today) | Q(datum=today, start_tijd__gt=now.time()))
    weeks = sorted({day - timedelta(days=day.weekday()) for day in available.values_list('datum', flat=True)})
    try:
        selected = datetime.strptime(request.GET.get('week', ''), '%Y-%m-%d').date()
    except ValueError:
        selected = weeks[0] if weeks else today - timedelta(days=today.weekday())
    if selected not in weeks and weeks:
        selected = weeks[0]
    slots = available.filter(datum__gte=selected, datum__lt=selected + timedelta(days=7)).select_related('groep', 'mentor').annotate(
        occupied=Exists(ConversationBooking.objects.filter(slot_id=OuterRef('pk')).exclude(status='geannuleerd')))
    own = ConversationBooking.objects.filter(ouder=request.user).exclude(status='geannuleerd')
    return render(request, 'conversations/tijdvakken.html',
        {'slotjes': slots, 'weeks': weeks, 'selected_week': selected, 'kinderen': children_for(request.user), 'eigen_boekingen': own.select_related('slot', 'student')})

@login_required
@require_POST
def boeken(request, slot_id, student_id):
    student = get_object_or_404(children_for(request.user), pk=student_id)
    try:
        with transaction.atomic():
            slot = get_object_or_404(ConversationSlot.objects.select_for_update().filter(
                groep__school=request.user.school), pk=slot_id)
            now = timezone.localtime()
            if slot.datum < now.date() or (slot.datum == now.date() and slot.start_tijd <= now.time()):
                messages.error(request, 'Dit tijdvak is al begonnen of afgelopen. Kies een toekomstig tijdvak.')
            elif student.groep_id != slot.groep_id:
                messages.error(request, 'Dit tijdvak is niet voor jouw groep.')
            elif slot.boekingen.exclude(status='geannuleerd').exists():
                messages.error(request, 'Dit tijdvak is al geboekt.')
            else:
                ConversationBooking.objects.update_or_create(slot=slot, student=student,
                    defaults={'ouder': request.user, 'status': 'geboekt'})
                messages.success(request, 'Gesprek geboekt.')
    except IntegrityError:
        messages.error(request, 'Dit tijdvak is zojuist geboekt. Kies een ander tijdvak.')
    return redirect('tijdvakken')

@login_required
@require_POST
def annuleren(request, booking_id):
    booking = get_object_or_404(ConversationBooking.objects.filter(ouder=request.user,
        student__in=children_for(request.user)), pk=booking_id)
    booking.status = 'geannuleerd'
    booking.save(update_fields=['status'])
    messages.success(request, 'Gesprek geannuleerd.')
    return redirect('tijdvakken')

@login_required
def roster(request, slot_id):
    if is_staff(request.user): require_action(request.user,'manage_meetings')
    if not is_staff(request.user):
        return redirect('tijdvakken')
    slot = get_object_or_404(ConversationSlot.objects.filter(groep__in=groups_for(request.user)), pk=slot_id)
    return render(request, 'conversations/rooster.html',
        {'slot': slot, 'boekingen': slot.boekingen.exclude(status='geannuleerd').select_related('student', 'ouder')})
