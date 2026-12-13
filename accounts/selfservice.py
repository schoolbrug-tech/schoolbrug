"""Private account conveniences and school-reviewed requests."""
import hmac
from datetime import timedelta
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password,check_password
from django.db import transaction
from django.http import FileResponse,HttpResponse
from django.shortcuts import get_object_or_404,redirect,render
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.urls import reverse
from django.views.decorators.cache import never_cache
from .models import AppUser,ClosureRequest,FeedbackReport
from .onboarding import require_admin
from .middleware import consume_bucket,client_address


def pin_signature(user):
    return salted_hmac('app-pin',user.app_pin_hash+user.get_session_auth_hash()).hexdigest()


class AppLockMiddleware:
    def __init__(self,get_response):self.get_response=get_response
    def __call__(self,request):return self.get_response(request)
    def process_view(self,request,view_func,view_args,view_kwargs):
        # Health must report database failure without loading a session/user first.
        if request.path=='/healthz/':return None
        if not request.user.is_authenticated or not request.user.app_pin_hash:return None
        route=request.resolver_match.url_name if request.resolver_match else ''
        if route in ('app_unlock','app_pin','logout','login','health'):return None
        state=request.session.get('app_unlock',{})
        now=timezone.now().timestamp()
        valid=hmac.compare_digest(str(state.get('signature','')),pin_signature(request.user)) and 0<=now-state.get('at',0)<request.user.app_pin_minutes*60
        if not valid:return redirect('app_unlock')
        request.session['app_unlock']={'signature':pin_signature(request.user),'at':now}
        return None


@login_required
@never_cache
def app_unlock(request):
    if not request.user.app_pin_hash:return redirect('home')
    class UnlockForm(forms.Form):
        pin=forms.RegexField(r'^\d{5,8}$',label='App-pincode',widget=forms.PasswordInput(attrs={'inputmode':'numeric','autocomplete':'off'}),max_length=8)
    form=UnlockForm(request.POST if request.method=='POST' else None)
    status=200
    if request.method=='POST' and form.is_valid():
        if not consume_bucket(f'pin:user:{request.user.pk}',10) or not consume_bucket('pin:ip:'+client_address(request),100):
            form.add_error(None,'Te veel pogingen. Wacht 15 minuten of herstel met je wachtwoord.');status=429
        elif check_password(form.cleaned_data['pin'],request.user.app_pin_hash):
            request.session['app_unlock']={'signature':pin_signature(request.user),'at':timezone.now().timestamp()}
            return redirect('home')
        else:form.add_error('pin','Onjuiste pincode.')
    return render(request,'accounts/unlock.html',{'form':form},status=status)


@login_required
@never_cache
def app_pin(request):
    class PinForm(forms.Form):
        password=forms.CharField(label='Huidig SchoolBrug-wachtwoord',widget=forms.PasswordInput)
        pin=forms.RegexField(r'^\d{5,8}$',label='Nieuwe app-pincode (5–8 cijfers)',required=False,max_length=8,widget=forms.PasswordInput(attrs={'inputmode':'numeric','autocomplete':'new-password'}))
        repeat=forms.CharField(label='Herhaal app-pincode',required=False,max_length=8,widget=forms.PasswordInput)
        minutes=forms.TypedChoiceField(label='Vergrendelen na inactiviteit',coerce=int,choices=[(1,'1 minuut'),(5,'5 minuten'),(15,'15 minuten'),(30,'30 minuten')],initial=5)
        disable=forms.BooleanField(label='App-pincode uitschakelen',required=False)
        def clean(self):
            data=super().clean()
            if not request.user.check_password(data.get('password','')):self.add_error('password','Onjuist wachtwoord.')
            if not data.get('disable') and (not data.get('pin') or data.get('pin')!=data.get('repeat')):self.add_error('repeat','Vul tweemaal dezelfde nieuwe pincode in.')
            return data
    form=PinForm(request.POST if request.method=='POST' else None)
    if request.method=='POST':
        if not consume_bucket(f'pin-settings:{request.user.pk}',10):return HttpResponse('Te veel pogingen. Wacht 15 minuten.',status=429)
        if form.is_valid():
            request.user.app_pin_hash='' if form.cleaned_data['disable'] else make_password(form.cleaned_data['pin'])
            request.user.app_pin_minutes=form.cleaned_data['minutes'];request.user.save(update_fields=['app_pin_hash','app_pin_minutes'])
            request.session['app_unlock']={'signature':pin_signature(request.user),'at':timezone.now().timestamp()}
            messages.success(request,'Appvergrendeling bijgewerkt. Dit is een extra schermvergrendeling op al je sessies; geen tweede authenticatiefactor.')
            return redirect('instellingen')
    return render(request,'shared/form.html',{'form':form,'title':'Extra appvergrendeling instellen / herstellen'})


@login_required
@never_cache
def account_photo(request):
    from students.photos import validate_avatar,prepare_photo
    class PhotoForm(forms.Form):
        photo=forms.ImageField(label='Eigen accountfoto (JPEG/PNG, maximaal 3 MB)',validators=[validate_avatar],required=False)
        remove=forms.BooleanField(label='Mijn accountfoto verwijderen',required=False)
        def clean(self):
            data=super().clean()
            if not data.get('photo') and not data.get('remove'):raise forms.ValidationError('Kies een foto of verwijderen.')
            return data
    form=PhotoForm(request.POST if request.method=='POST' else None,request.FILES if request.method=='POST' else None)
    if request.method=='POST' and form.is_valid():
        with transaction.atomic():
            user=AppUser.objects.select_for_update().get(pk=request.user.pk);old=user.photo.name;storage=user.photo.storage
            user.photo='' if form.cleaned_data['remove'] else prepare_photo(form.cleaned_data['photo'],avatar=True)
            user.save(update_fields=['photo'])
            if old:transaction.on_commit(lambda:storage.delete(old))
        return redirect('instellingen')
    return render(request,'shared/form.html',{'form':form,'title':'Mijn eigen accountfoto — geen leerlingfoto'})


@login_required
@never_cache
def own_photo(request):
    if not request.user.photo:
        from django.http import Http404
        raise Http404
    response=FileResponse(request.user.photo.open('rb'),content_type='image/jpeg')
    response['Content-Disposition']='inline';response['X-Content-Type-Options']='nosniff'
    return response


@login_required
@never_cache
def help_page(request):
    return render(request,'accounts/help.html',{})


@login_required
@never_cache
def feedback(request):
    class FeedbackForm(forms.Form):
        body=forms.CharField(label='Wat werkt niet of kan beter? Geen namen van kinderen, medische gegevens of wachtwoorden.',max_length=2000,widget=forms.Textarea)
        checked=forms.BooleanField(label='Deze feedback gaat alleen naar mijn eigen school. Ik heb geen gevoelige leerlinggegevens toegevoegd.')
    form=FeedbackForm(request.POST if request.method=='POST' else None)
    if request.method=='POST' and form.is_valid():
        if not consume_bucket(f'feedback:{request.user.pk}',5):return HttpResponse('Te veel inzendingen. Probeer later opnieuw.',status=429)
        FeedbackReport.objects.create(school=request.user.school,user=request.user,body=form.cleaned_data['body'])
        messages.success(request,'Je feedback is aan je school doorgegeven.');return redirect('help')
    return render(request,'shared/form.html',{'form':form,'title':'Feedback aan school'})


@login_required
@never_cache
def closure(request):
    class ClosureForm(forms.Form):
        password=forms.CharField(label='Huidig wachtwoord',widget=forms.PasswordInput)
        reason=forms.CharField(label='Toelichting (optioneel; geen medische gegevens)',max_length=1000,required=False,widget=forms.Textarea)
        checked=forms.BooleanField(label='Ik vraag mijn school het account te sluiten en mijn persoonsgegevens te beoordelen voor verwijdering. De school beoordeelt apart welke schoolgegevens bewaard moeten worden.')
        def clean_password(self):
            value=self.cleaned_data['password']
            if not request.user.check_password(value):raise forms.ValidationError('Onjuist wachtwoord.')
            return value
    pending=ClosureRequest.objects.filter(user=request.user,status='pending').first()
    if request.method=='POST' and request.POST.get('withdraw') and pending:
        pending.status='withdrawn';pending.save(update_fields=['status']);return redirect('account_closure')
    form=ClosureForm(request.POST if request.method=='POST' else None)
    if request.method=='POST':
        if not consume_bucket(f'closure:{request.user.pk}',5):return HttpResponse('Te veel pogingen. Probeer later opnieuw.',status=429)
        if form.is_valid():
            with transaction.atomic():
                AppUser.objects.select_for_update().get(pk=request.user.pk)
                ClosureRequest.objects.get_or_create(user=request.user,status='pending',defaults={'school':request.user.school,'reason':form.cleaned_data['reason']})
            return redirect('account_closure')
    return render(request,'accounts/closure.html',{'form':form,'pending':pending,'history':ClosureRequest.objects.filter(user=request.user).order_by('-created_at')})


@login_required
@never_cache
def request_queue(request):
    require_admin(request.user)
    if request.method=='POST':
        if request.POST.get('feedback'):
            report=get_object_or_404(FeedbackReport,pk=request.POST['feedback'],school=request.user.school)
            report.reviewed_at=timezone.now();report.save(update_fields=['reviewed_at']);return redirect('request_queue')
        with transaction.atomic():
            # Serialize decisions within the school, including last-admin checks.
            from .models import School
            School.objects.select_for_update().get(pk=request.user.school_id)
            item=get_object_or_404(ClosureRequest.objects.select_for_update(),pk=request.POST.get('closure'),school=request.user.school,status='pending')
            decision=request.POST.get('decision','').strip();action=request.POST.get('action')
            if action not in ('closed','declined') or len(decision)<10 or len(decision)>2000 or not request.POST.get('reviewed'):
                messages.error(request,'Kies een besluit en beschrijf de bewaarbeoordeling (10–2000 tekens).');return redirect('request_queue')
            if action=='closed':
                user=item.user
                if user.pk==request.user.pk or (user.role=='beheerder' and not AppUser.objects.filter(school=user.school,role='beheerder',is_active=True,actief=True).exclude(pk=user.pk).exists()):
                    messages.error(request,'Wijs eerst een andere actieve beheerder aan en laat die dit verzoek behandelen.');return redirect('request_queue')
                user.is_active=False;user.actief=False;user.save(update_fields=['is_active','actief'])
                user.push_subscriptions.all().delete()
            item.status=action;item.decision=decision;item.reviewed_at=timezone.now();item.reviewed_by=request.user;item.save()
        messages.success(request,'Besluit vastgelegd. Schoolgegevens zijn niet automatisch gewist.');return redirect('request_queue')
    return render(request,'accounts/request_queue.html',{'closures':ClosureRequest.objects.filter(school=request.user.school,status='pending').select_related('user'),'feedback':FeedbackReport.objects.filter(school=request.user.school,reviewed_at=None).select_related('user')})
