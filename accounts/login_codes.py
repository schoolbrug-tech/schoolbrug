"""Optional email confirmation after a valid password; not phishing-resistant MFA."""
import re
import secrets
from datetime import timedelta
from smtplib import SMTPException
from django import forms
from django.conf import settings
from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.contrib.auth.forms import AuthenticationForm
from django.core.mail import send_mail
from django.db import transaction
from django.shortcuts import redirect,render
from django.utils import timezone
from django.utils.crypto import salted_hmac,constant_time_compare
from .models import AppUser,LoginEmailChallenge
from .middleware import consume_bucket,client_address


def signature(user):
    return salted_hmac('login-context',f'{user.get_session_auth_hash()}:{user.email}').hexdigest()


def digest(token,code):return salted_hmac('login-code',f'{token}:{code}').hexdigest()


class SchoolAuthenticationForm(AuthenticationForm):
    username=forms.CharField(label='Gebruikersnaam of e-mailadres',widget=forms.TextInput(attrs={'autofocus':True,'autocomplete':'username'}))


class SchoolLoginView(LoginView):
    template_name='registration/login.html'
    authentication_form=SchoolAuthenticationForm
    redirect_authenticated_user=True
    def get_context_data(self, **kwargs):
        from .models import InstallationSetup, School
        context = super().get_context_data(**kwargs)
        from .external_login import available
        context['external_providers']=available()
        context['show_first_setup'] = (
            not School.objects.exists() and not AppUser.objects.exists()
            and InstallationSetup.objects.filter(pk=1, school__isnull=True,
                expires_at__gt=timezone.now()).exclude(token_digest='').exists()
        )
        return context

    def form_valid(self,form):
        user=form.get_user()
        if not user.school.login_email_code_required:return super().form_valid(form)
        if not user.email:
            form.add_error(None,'Dit account heeft geen geregistreerd e-mailadres. Neem contact op met school.')
            return self.form_invalid(form)
        if not consume_bucket(f'email-code:user:{user.pk}',5):
            form.add_error(None,'Te veel codes aangevraagd. Probeer het over 15 minuten opnieuw.')
            return self.form_invalid(form)
        token=secrets.token_urlsafe(32);code=f'{secrets.randbelow(1000000):06d}'
        challenge,_=LoginEmailChallenge.objects.update_or_create(user=user,defaults={
            'token':token,'code_digest':digest(token,code),'auth_signature':signature(user),
            'expires_at':timezone.now()+timedelta(minutes=10),'attempts':0})
        try:
            sent=send_mail('SchoolBrug — inlogcode',f'Je inlogcode is {code}. Deze verloopt over 10 minuten. Deel de code niet. Niet zelf aangevraagd? Neem contact op met school.',settings.DEFAULT_FROM_EMAIL,[user.email])
            if not sent:raise ValueError('Mail niet verstuurd')
        except (SMTPException,OSError,ValueError):
            challenge.delete()
            form.add_error(None,'De inlogcode kon niet worden verstuurd. Neem contact op met school.')
            return self.form_invalid(form)
        self.request.session.cycle_key()
        self.request.session['pending_login']={'user_id':user.pk,'token':token,'backend':user.backend,'next':self.get_success_url()}
        return redirect('login_code')


class CodeForm(forms.Form):
    code=forms.CharField(min_length=6,max_length=6,label='Zescijferige e-mailcode',widget=forms.TextInput(attrs={'inputmode':'numeric','autocomplete':'one-time-code','pattern':'[0-9]{6}'}))


def verify_code(request):
    if request.user.is_authenticated:return redirect('home')
    pending=request.session.get('pending_login')
    if not pending:return redirect('login')
    form=CodeForm(request.POST if request.method=='POST' else None)
    if request.method=='POST':
        if not consume_bucket(f'email-code:verify:{client_address(request)}',50):
            from django.http import HttpResponse
            return HttpResponse('Te veel pogingen. Probeer het later opnieuw.',status=429)
        with transaction.atomic():
            challenge=LoginEmailChallenge.objects.select_for_update().filter(user_id=pending['user_id'],token=pending['token']).select_related('user__school').first()
            valid=bool(challenge and challenge.expires_at>timezone.now() and challenge.attempts<5)
            if valid:
                user=challenge.user
                valid=user.is_active and user.actief and user.school.actief and constant_time_compare(challenge.auth_signature,signature(user))
            if not valid:
                request.session.pop('pending_login',None)
                return redirect('login')
            challenge.attempts+=1;challenge.save(update_fields=['attempts'])
            code=request.POST.get('code','')
            if re.fullmatch(r'[0-9]{6}',code) and constant_time_compare(challenge.code_digest,digest(challenge.token,code)):
                challenge.delete()
                request.session.pop('pending_login',None)
                login(request,user,backend=pending['backend'])
                request.session['email_code_verified']={'user_id':user.pk,'signature':signature(user)}
                return redirect(pending['next'])
            form.is_valid();form.add_error(None,'Ongeldige code. Na vijf pogingen moet je opnieuw aanmelden.')
    response=render(request,'accounts/login_code.html',{'form':form})
    response['Cache-Control']='no-store'
    return response
