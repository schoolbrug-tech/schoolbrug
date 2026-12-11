from accounts.permissions import require_action
import csv
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from accounts.access import is_staff, children_for, visible_group_items
from .models import Activity, ActivitySignup, VolunteerRequest, VolunteerResponse

@login_required
def activiteitenlijst(request):
    activities = visible_group_items(Activity.objects.all(), request.user).prefetch_related('vrijwilligersvragen')
    children = list(children_for(request.user))
    for activity in activities:
        activity.eligible_children = [c for c in children if activity.groep_id in (None, c.groep_id)]
        activity.signed_children = set(activity.inschrijvingen.values_list('student_id', flat=True))
    return render(request, 'activities/list.html', {'activiteiten': activities})

@login_required
@require_POST
@transaction.atomic
def aanmelden(request, activity_id, student_id):
    activity = get_object_or_404(visible_group_items(Activity.objects.select_for_update(), request.user), pk=activity_id)
    student = get_object_or_404(children_for(request.user), pk=student_id)
    if activity.groep_id not in (None, student.groep_id):
        messages.error(request, 'Deze activiteit is voor een andere groep.')
    elif activity.inschrijvingen.filter(student=student).exists():
        messages.info(request, 'Kind is al aangemeld.')
    elif activity.capaciteit is not None and activity.inschrijvingen.count() >= activity.capaciteit:
        messages.error(request, 'Deze activiteit is vol.')
    else:
        ActivitySignup.objects.create(activity=activity, student=student, ouders=request.user)
        messages.success(request, f'{student.voornaam} aangemeld.')
    return redirect('activiteitenlijst')

@login_required
@require_POST
def afmelden(request, activity_id, student_id):
    activity = get_object_or_404(visible_group_items(Activity.objects.all(), request.user), pk=activity_id)
    student = get_object_or_404(children_for(request.user), pk=student_id)
    activity.inschrijvingen.filter(student=student).delete()
    messages.success(request, 'Aanmelding ingetrokken.')
    return redirect('activiteitenlijst')

@login_required
@require_POST
def vrijwilligers_reageren(request, request_id):
    vraag = get_object_or_404(VolunteerRequest.objects.filter(
        activity__in=visible_group_items(Activity.objects.all(), request.user)), pk=request_id)
    value = request.POST.get('toezegging')
    if value not in dict(VolunteerResponse.STATUS_CHOICES):
        messages.error(request, 'Kies een geldige reactie.')
    else:
        VolunteerResponse.objects.update_or_create(request=vraag, ouder=request.user,
            defaults={'toezegging': value, 'opmerking': request.POST.get('opmerking', '')[:2000]})
        messages.success(request, 'Reactie opgeslagen.')
    return redirect('activiteitenlijst')

def csv_safe(value):
    value = str(value)
    return "'" + value if value.lstrip().startswith(('=', '+', '-', '@')) else value

@login_required
def roster_export(request, activity_id):
    if is_staff(request.user): require_action(request.user,'manage_activities')
    if not is_staff(request.user):
        return redirect('activiteitenlijst')
    activity = get_object_or_404(visible_group_items(Activity.objects.all(), request.user), pk=activity_id)
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename=rooster-{activity_id}.csv'
    writer = csv.writer(response)
    writer.writerow(['Voornaam', 'Achternaam', 'Groep', 'Ouder'])
    for signup in activity.inschrijvingen.filter(student__school=request.user.school).select_related('student__groep', 'ouders'):
        writer.writerow([csv_safe(v) for v in [signup.student.voornaam, signup.student.achternaam,
            signup.student.groep.naam, signup.ouders.get_full_name() if signup.ouders else '']])
    return response
