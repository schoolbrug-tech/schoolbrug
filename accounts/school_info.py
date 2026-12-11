from urllib.parse import urlsplit

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import redirect, render

from .files import private_response
from .models import School


def can_manage_school(user):
    return user.is_authenticated and (user.is_superuser or user.role == 'beheerder')


class SchoolInformationForm(forms.ModelForm):
    class Meta:
        model = School
        fields = ['naam', 'logo', 'algemene_informatie', 'openingstijden', 'adres',
                  'postcode', 'plaats', 'contact_email', 'telefoon', 'website']
        labels = {'naam': 'Schoolnaam', 'logo': 'Schoollogo', 'algemene_informatie': 'Algemene informatie',
                  'openingstijden': 'Openingstijden', 'adres': 'Adres', 'postcode': 'Postcode',
                  'plaats': 'Plaats', 'contact_email': 'Contact-e-mailadres', 'telefoon': 'Telefoonnummer',
                  'website': 'Website'}
        widgets = {'algemene_informatie': forms.Textarea(attrs={'rows': 5}),
                   'openingstijden': forms.Textarea(attrs={'rows': 7, 'placeholder': 'Maandag: …\nDinsdag: …\nWoensdag: …\nDonderdag: …\nVrijdag: …'}),
                   'adres': forms.Textarea(attrs={'rows': 2})}
        help_texts = {'logo': 'JPEG of PNG, maximaal 2 MB. Verschijnt naast de schoolnaam.',
                      'openingstijden': 'Vermeld bijvoorbeeld de tijden per weekdag en wanneer de school bereikbaar is.'}

    def clean_website(self):
        value = self.cleaned_data['website']
        if value and urlsplit(value).scheme not in ('http', 'https'):
            raise forms.ValidationError('Gebruik een websiteadres met https:// of http://.')
        return value


@login_required
def school_information(request):
    tab = request.GET.get('tab', 'algemeen')
    if tab not in ('algemeen', 'openingstijden', 'contact'):
        tab = 'algemeen'
    return render(request, 'accounts/school_information.html', {
        'school': request.user.school, 'tab': tab, 'can_manage_school': can_manage_school(request.user)})


@login_required
def school_information_edit(request):
    if not can_manage_school(request.user):
        raise PermissionDenied
    # The form always edits the user's own school; no client-supplied school ID.
    form = SchoolInformationForm(request.POST if request.method == 'POST' else None,
                                 request.FILES or None, instance=request.user.school)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'De schoolinformatie is bijgewerkt.')
        return redirect('school_information')
    return render(request, 'accounts/school_information_edit.html', {'form': form})


@login_required
def school_logo(request):
    logo = request.user.school.logo
    if not logo:
        raise Http404
    return private_response(logo, inline=True)
