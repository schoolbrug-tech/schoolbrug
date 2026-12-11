from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render
from accounts.previews import store_preview, load_preview
from .importing import parse_roster, validate_rows, apply_roster


class RosterImportForm(forms.Form):
    file = forms.FileField(label='Excel- of CSV-bestand')
    create_groups = forms.BooleanField(required=False, label='Ontbrekende groepen aanmaken')
    update_existing = forms.BooleanField(required=False, label='Bestaande leerlingen op leerlingnummer bijwerken',
        help_text='Alleen aanvinken na controle. Een groepswijziging kan de toegang tot oude groepsberichten veranderen.')


@login_required
def import_roster(request):
    if request.user.role not in ('leiding', 'beheerder') and not request.user.is_superuser:
        raise PermissionDenied
    key = 'pending_roster_import'
    if request.method == 'POST' and request.POST.get('action') == 'cancel':
        request.session.pop(key, None)
        return redirect('import_roster')
    if request.method == 'POST' and request.POST.get('action') == 'apply':
        preview = load_preview(request, key, request.POST.get('token', ''))
        if not preview:
            messages.error(request, 'Dit importvoorbeeld is verlopen of vervangen. Upload het bestand opnieuw.')
            return redirect('import_roster')
        if preview['errors']:
            messages.error(request, 'Corrigeer eerst de fouten in het bestand.')
        else:
            try:
                counts = apply_roster(request.user.school, preview['rows'], preview['create_groups'], preview['update_existing'])
            except ValueError as exc:
                messages.error(request, str(exc))
            else:
                request.session.pop(key, None)
                messages.success(request, f"Import voltooid: {counts['students_created']} nieuwe leerlingen, "
                    f"{counts['students_updated']} bijgewerkt, {counts['groups_created']} nieuwe groepen, "
                    f"{counts['parents_created']} nieuwe ouderaccounts en {counts['links_created']} ouderkoppelingen. "
                    'Nieuwe ouders moeten nog een persoonlijke activatielink ontvangen.')
                return redirect('staff_portal')
        return render(request, 'students/import_preview.html', {'preview': preview, 'rows': preview['rows'][:100]})
    form = RosterImportForm(request.POST if request.method == 'POST' else None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        try:
            rows = parse_roster(form.cleaned_data['file'])
            errors = validate_rows(request.user.school, rows, form.cleaned_data['create_groups'], form.cleaned_data['update_existing'])
        except (ValueError, forms.ValidationError) as exc:
            form.add_error('file', str(exc))
        else:
            preview = store_preview(request, key, {'rows': rows, 'errors': errors,
                'create_groups': form.cleaned_data['create_groups'], 'update_existing': form.cleaned_data['update_existing']})
            return render(request, 'students/import_preview.html', {'preview': preview, 'rows': rows[:100]})
    return render(request, 'students/import_form.html', {'form': form})
