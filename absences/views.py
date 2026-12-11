from accounts.permissions import require_action
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from accounts.access import is_staff, children_for, students_for_staff
from .models import Absence
from .forms import AbsenceForm
from django.db.models import Q

@login_required
def absence_melden(request, student_id):
    student = get_object_or_404(children_for(request.user), pk=student_id)
    if not request.user.school.absenties_melden_ouders:
        messages.error(request, 'De school heeft absentiemeldingen door ouders uitgezet.')
        return redirect('parent_portal')
    if not student.verzorgers.filter(guardian=request.user, mag_afwezig_melden=True).exists():
        messages.error(request, 'Je mag geen absenties melden voor dit kind.')
        return redirect('parent_portal')
    form = AbsenceForm(request.POST or None, initial={'datum': timezone.localdate()})
    if request.method == 'POST' and form.is_valid():
        absence, created = Absence.objects.get_or_create(student=student, datum=form.cleaned_data['datum'],
            defaults={'type': form.cleaned_data['type'], 'reden': form.cleaned_data['reden'],
                      'gemeld_door': request.user, 'eind_datum': form.cleaned_data['eind_datum'],
                      'start_tijd':form.cleaned_data['start_tijd'], 'eind_tijd':form.cleaned_data['eind_tijd']})
        if not created:
            for field in ['eind_datum','start_tijd','eind_tijd']:
                setattr(absence, field, form.cleaned_data[field])
            absence.type = form.cleaned_data['type']
            absence.reden = form.cleaned_data['reden']
            absence.gemeld_door = request.user
            absence.status = 'gewijzigd'
            absence.goedgekeurd_door = None
            absence.save()
        messages.success(request, 'Absentie gemeld.')
        return redirect('parent_portal')
    return render(request, 'absences/melden.html', {'student': student, 'form': form})

@login_required
def dagoverzicht(request):
    if is_staff(request.user): require_action(request.user,'manage_absences')
    if not is_staff(request.user):
        return redirect('parent_portal')
    vandaag = timezone.localdate()
    absenties = Absence.objects.filter(datum__lte=vandaag, student__in=students_for_staff(request.user)).filter(Q(eind_datum__isnull=True) | Q(eind_datum__gte=vandaag)).select_related('student__groep')
    return render(request, 'absences/dagoverzicht.html', {'absenties': absenties, 'vandaag': vandaag})

@login_required
@require_POST
def bevestigen(request, absence_id):
    if is_staff(request.user): require_action(request.user,'manage_absences')
    if not is_staff(request.user):
        return redirect('parent_portal')
    absence = get_object_or_404(Absence.objects.filter(student__in=students_for_staff(request.user)), pk=absence_id)
    absence.status = 'bevestigd'
    absence.goedgekeurd_door = request.user
    absence.save()
    messages.success(request, 'Absentie bevestigd.')
    return redirect('dagoverzicht')


@login_required
@require_POST
def beter_melden(request, absence_id):
    absence = get_object_or_404(Absence.objects.filter(student__in=children_for(request.user),
        student__verzorgers__guardian=request.user, student__verzorgers__mag_afwezig_melden=True), pk=absence_id)
    if request.user.school.absenties_melden_ouders and absence.datum <= timezone.localdate():
        absence.eind_datum = timezone.localdate()
        absence.status = 'gewijzigd'
        absence.goedgekeurd_door = None
        absence.save()
        messages.success(request, 'Beter gemeld; de absentie eindigt vandaag.')
    return redirect('parent_portal')

@login_required
def staff_bewerken(request, absence_id=None):
    if is_staff(request.user): require_action(request.user,'manage_absences')
    from django.core.exceptions import PermissionDenied
    from .forms import StaffAbsenceForm
    if not is_staff(request.user): raise PermissionDenied
    instance = get_object_or_404(Absence.objects.filter(student__in=students_for_staff(request.user)), pk=absence_id) if absence_id else None
    form = StaffAbsenceForm(request.POST or None, instance=instance, initial={'datum':timezone.localdate()})
    form.fields['student'].queryset = students_for_staff(request.user)
    if request.method == 'POST' and form.is_valid():
        absence = form.save(commit=False)
        absence.gemeld_door = request.user
        absence.goedgekeurd_door = request.user if absence.status == 'bevestigd' else None
        absence.save()
        return redirect('dagoverzicht')
    return render(request, 'shared/form.html', {'form':form,'title':'Absentie beheren'})
