import uuid
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from accounts.access import children_for, students_for_staff, groups_for
from accounts.files import private_response
from accounts.models import School
from accounts.permissions import can, require_action
from accounts.previews import store_preview, load_preview
from .models import Student, StudentResult, DossierFile
from .dossier_models import validate_dossier_file


def is_dossier_staff(user):
    return user.is_superuser or user.role in ('leerkracht', 'mentor', 'beheerder')


def staff_students(user, action='view_dossiers'):
    if not is_dossier_staff(user):
        raise PermissionDenied
    require_action(user, 'view_pupils')
    require_action(user, 'view_dossiers')
    require_action(user, action)
    if user.is_superuser:
        return Student.objects.filter(school=user.school, groep__school=user.school, school__actief=True, actief=True)
    return students_for_staff(user)


def readable_students(user):
    if user.role in ('ouder', 'verzorger') and not user.is_superuser:
        if not user.school.portal_options.get('records',True):raise PermissionDenied
        return children_for(user).filter(groep__school=user.school)
    return staff_students(user)


def may_write(user, action):
    return is_dossier_staff(user) and can(user, 'view_pupils') and can(user, 'view_dossiers') and can(user, action)


@login_required
@never_cache
def dossier(request, student_id):
    student = get_object_or_404(readable_students(request.user).select_related('groep'), pk=student_id)
    staff = is_dossier_staff(request.user)
    tab = request.GET.get('tab', 'results')
    if tab not in ('results', 'documents', 'photos'):
        tab = 'results'
    results = student.results.all()
    files = student.dossier_files.select_related('result')
    if not staff:
        results = results.filter(withdrawn=False)
        files = files.filter(withdrawn=False).filter(Q(result__isnull=True) | Q(result__withdrawn=False))
    entries = results if tab == 'results' else files.filter(kind='photo' if tab == 'photos' else 'document')
    return render(request, 'students/dossier.html', {'student': student, 'tab': tab,
        'page': Paginator(entries, 25).get_page(request.GET.get('page')), 'dossier_staff': staff,
        'may_results': may_write(request.user, 'manage_results'),
        'may_files': may_write(request.user, 'manage_dossier_files')})


class ResultForm(forms.ModelForm):
    submission_key = forms.UUIDField(widget=forms.HiddenInput, initial=uuid.uuid4)
    class Meta:
        model = StudentResult
        fields = ['subject', 'title', 'date', 'value', 'note']
        widgets = {'date': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
                   'note': forms.Textarea(attrs={'rows': 4})}
        help_texts = {'value': 'Bijvoorbeeld 8,5, 17/20 of voldoende. Er wordt geen automatisch gemiddelde berekend.',
                      'note': 'Zichtbaar voor de gekoppelde ouders/verzorgers.'}


@login_required
@never_cache
def result_edit(request, student_id, result_id=None):
    student = get_object_or_404(staff_students(request.user, 'manage_results'), pk=student_id)
    result = get_object_or_404(StudentResult, student=student, pk=result_id) if result_id else None
    form = ResultForm(request.POST if request.method == 'POST' else None, instance=result)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            # Serialise repeated submissions for this pupil, including double taps.
            Student.objects.select_for_update().get(pk=student.pk)
            values = {key: form.cleaned_data[key] for key in ('subject', 'title', 'date', 'value', 'note')}
            if result:
                result = StudentResult.objects.select_for_update().get(pk=result.pk, student=student)
                for key, value in values.items():
                    setattr(result, key, value)
                result.updated_by = request.user
                result.save()
            else:
                StudentResult.objects.get_or_create(student=student, submission_key=form.cleaned_data['submission_key'],
                    defaults={**values, 'created_by': request.user, 'updated_by': request.user})
        messages.success(request, 'Resultaat opgeslagen en zichtbaar voor de gekoppelde ouders/verzorgers.')
        return redirect('student_dossier', student_id=student.pk)
    return render(request, 'shared/form.html', {'form': form,
        'title': f'Resultaat {"wijzigen" if result else "toevoegen"} — {student.voornaam} {student.achternaam}',
        'submit_label': 'Resultaat opslaan voor ouders'})


class FileForm(forms.Form):
    title = forms.CharField(label='Titel', max_length=200)
    date = forms.DateField(label='Datum', initial=timezone.localdate,
                           widget=forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}))
    description = forms.CharField(label='Toelichting voor ouders', max_length=5000, required=False, widget=forms.Textarea(attrs={'rows': 3}))
    result = forms.ModelChoiceField(label='Koppelen aan resultaat (optioneel)', queryset=StudentResult.objects.none(), required=False)
    file = forms.FileField(label='PDF of foto (JPEG/PNG), maximaal 10 MB', validators=[validate_dossier_file])
    checked = forms.BooleanField(label='Ik heb het juiste kind, de inhoud en de geldende afspraken voor delen met de gekoppelde ouders gecontroleerd.')
    submission_key = forms.UUIDField(widget=forms.HiddenInput, initial=uuid.uuid4)

    def __init__(self, *args, student, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['result'].queryset = StudentResult.objects.filter(student=student, withdrawn=False)


@login_required
@never_cache
def file_upload(request, student_id):
    student = get_object_or_404(staff_students(request.user, 'manage_dossier_files'), pk=student_id)
    form = FileForm(request.POST if request.method == 'POST' else None, request.FILES or None, student=student)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            Student.objects.select_for_update().get(pk=student.pk)
            data = form.cleaned_data
            DossierFile.objects.get_or_create(student=student, submission_key=data['submission_key'], defaults={
                **{key: data[key] for key in ('title', 'date', 'description', 'result', 'file')}, 'created_by': request.user})
        messages.success(request, 'Bestand toegevoegd aan het dossier van dit kind.')
        return redirect('student_dossier', student_id=student.pk)
    return render(request, 'shared/form.html', {'form': form, 'title': f'Dossierbestand voor {student.voornaam} {student.achternaam}',
        'submit_label': 'Bestand delen met ouders van dit kind'})


@login_required
@never_cache
def file_download(request, file_id):
    files = DossierFile.objects.filter(student__in=readable_students(request.user))
    if not is_dossier_staff(request.user):
        files = files.filter(withdrawn=False).filter(Q(result__isnull=True) | Q(result__withdrawn=False))
    file = get_object_or_404(files, pk=file_id)
    return private_response(file.file, inline=file.kind == 'photo' and request.GET.get('preview') == '1',
                            filename=file.original_name)


@login_required
@never_cache
def visibility(request, student_id, kind, entry_id):
    action = 'manage_results' if kind == 'result' else 'manage_dossier_files'
    student = get_object_or_404(staff_students(request.user, action), pk=student_id)
    model = StudentResult if kind == 'result' else DossierFile if kind == 'file' else None
    if model is None:
        from django.http import Http404
        raise Http404
    entry = get_object_or_404(model, pk=entry_id, student=student)
    if request.method == 'POST':
        # Set an explicit state: replaying a POST must not toggle it back.
        hide = request.POST.get('withdrawn') == '1'
        entry.withdrawn = hide
        if kind == 'result':
            entry.updated_by = request.user
        entry.save()
        messages.success(request, 'Ingetrokken voor ouders.' if hide else 'Weer zichtbaar voor ouders.')
        return redirect('student_dossier', student_id=student.pk)
    return render(request, 'students/dossier_visibility.html', {'student': student, 'entry': entry})


class ClassResultForm(forms.Form):
    subject = forms.CharField(label='Vak of onderdeel', max_length=100)
    title = forms.CharField(label='Toets of opdracht', max_length=200)
    date = forms.DateField(label='Datum', initial=timezone.localdate,
                          widget=forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}))


class PupilResultForm(forms.Form):
    student = forms.ModelChoiceField(queryset=Student.objects.none(), widget=forms.HiddenInput)
    value = forms.CharField(label='Resultaat', max_length=50, required=False)
    note = forms.CharField(label='Toelichting voor ouders', max_length=5000, required=False, widget=forms.Textarea(attrs={'rows': 2}))

    def __init__(self, *args, pupils, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['student'].queryset = pupils

    def clean(self):
        data = super().clean()
        if data.get('note') and not data.get('value'):
            self.add_error('value', 'Vul een resultaat in bij deze toelichting, of laat beide leeg.')
        return data


@login_required
@never_cache
def class_results(request, group_id):
    pupils = staff_students(request.user, 'manage_results').filter(groep_id=group_id).order_by('achternaam', 'voornaam')
    group = get_object_or_404(groups_for(request.user), pk=group_id)
    key = f'pending_class_results_{group.pk}'
    if request.method == 'POST' and request.POST.get('action') == 'apply':
        preview = load_preview(request, key, request.POST.get('token', ''))
        if not preview:
            messages.error(request, 'Dit controlevoorbeeld is verlopen of al verwerkt. Controleer de invoer opnieuw.')
            return redirect('class_results', group_id=group.pk)
        with transaction.atomic():
            School.objects.select_for_update().get(pk=request.user.school_id)
            ids = [row['student'] for row in preview['rows']]
            if set(pupils.filter(pk__in=ids).values_list('pk', flat=True)) != set(ids):
                request.session.pop(key, None)
                messages.error(request, 'De groep of je toegang is gewijzigd. Er is niets opgeslagen; controleer de leerlingen opnieuw.')
                return redirect('class_results', group_id=group.pk)
            for row in preview['rows']:
                StudentResult.objects.get_or_create(student_id=row['student'], submission_key=preview['submission_key'],
                    defaults={**preview['common'], 'value': row['value'], 'note': row['note'],
                              'created_by': request.user, 'updated_by': request.user})
        request.session.pop(key, None)
        messages.success(request, f'{len(ids)} resultaten opgeslagen. Iedere ouder ziet alleen het resultaat van het eigen kind.')
        return redirect('class_results', group_id=group.pk)
    form = ClassResultForm(request.POST if request.method == 'POST' else None)
    FormSet = forms.formset_factory(PupilResultForm, extra=0, max_num=300, validate_max=True, absolute_max=300)
    forms_ = FormSet(request.POST if request.method == 'POST' else None, prefix='pupils',
        initial=[{'student': pupil.pk} for pupil in pupils], form_kwargs={'pupils': pupils})
    if request.method == 'POST' and form.is_valid() and forms_.is_valid():
        rows = [row for row in forms_.cleaned_data if row.get('value')]
        if not rows:
            form.add_error(None, 'Vul minstens één resultaat in. Lege resultaten worden overgeslagen.')
        elif len({row['student'].pk for row in rows}) != len(rows):
            form.add_error(None, 'Een leerling staat meer dan één keer in de invoer.')
        else:
            common = dict(form.cleaned_data, date=form.cleaned_data['date'].isoformat())
            preview = store_preview(request, key, {'common': common, 'submission_key': str(uuid.uuid4()),
                'rows': [{'student': row['student'].pk, 'name': f"{row['student'].voornaam} {row['student'].achternaam}",
                          'value': row['value'], 'note': row['note']} for row in rows]})
            return render(request, 'students/class_results_preview.html', {'group': group, 'preview': preview})
    pupil_map = {str(pupil.pk): pupil for pupil in pupils}
    for row in forms_:
        pupil = pupil_map.get(str(row['student'].value()))
        row.pupil_name = f'{pupil.voornaam} {pupil.achternaam}' if pupil else 'Onbekende leerling'
    return render(request, 'students/class_results.html', {'group': group, 'form': form, 'pupil_forms': forms_})
