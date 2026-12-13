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
    from copy import copy
    activities = visible_group_items(Activity.objects.all(), request.user).prefetch_related('vrijwilligersvragen')
    children = list(children_for(request.user))
    from .planning import eligible
    for activity in activities:
        activity.eligible_children = [copy(c) for c in children if eligible(activity,c)]
        responses={r.student_id:r for r in activity.attendance.all()}
        for child in activity.eligible_children:child.activity_response=responses.get(child.pk)
        activity.signed_children = set(activity.inschrijvingen.values_list('student_id', flat=True))
    return render(request, 'activities/list.html', {'activiteiten': activities})

@login_required
@require_POST
@transaction.atomic
def aanmelden(request, activity_id, student_id):
    activity = get_object_or_404(Activity.objects.select_for_update(), pk=activity_id)
    get_object_or_404(visible_group_items(Activity.objects.all(), request.user),pk=activity.pk)
    student = get_object_or_404(children_for(request.user), pk=student_id)
    from .planning import eligible
    if not eligible(activity,student):
        messages.error(request, 'Deze activiteit is voor een andere groep.')
    elif activity.ask_attendance:
        messages.error(request,'Gebruik de aanwezigheidskeuze voor deze activiteit.')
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
    if activity.ask_attendance:
        writer.writerow(['Voornaam','Achternaam','Groep','Aanwezigheid'])
        from accounts.access import students_for_staff
        for answer in activity.attendance.filter(student__in=students_for_staff(request.user)).select_related('student__groep'):
            writer.writerow([csv_safe(v) for v in [answer.student.voornaam,answer.student.achternaam,answer.student.groep.naam,answer.get_answer_display()]])
        return response
    writer.writerow(['Voornaam', 'Achternaam', 'Groep', 'Ouder'])
    from accounts.access import students_for_staff
    for signup in activity.inschrijvingen.filter(student__in=students_for_staff(request.user)).select_related('student__groep', 'ouders'):
        writer.writerow([csv_safe(v) for v in [signup.student.voornaam, signup.student.achternaam,
            signup.student.groep.naam, signup.ouders.get_full_name() if signup.ouders else '']])
    return response
