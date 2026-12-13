"""Opt-in OIDC authorization code + PKCE, with administrator-bound subjects only."""
import base64
import hashlib
import json
import re
import secrets
from urllib.parse import urlencode,urlsplit
import jwt
import requests
from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404,HttpResponse
from django.shortcuts import get_object_or_404,redirect,render
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from .models import AppUser,ExternalIdentity
from .onboarding import require_admin
from .middleware import consume_bucket,client_address


def provider_config(provider):
    base=getattr(settings,'OIDC_PUBLIC_ORIGIN','').rstrip('/')
    url=urlsplit(base)
    if url.scheme!='https' or not url.netloc or url.path or url.query or url.fragment or url.username:return None
    options=getattr(settings,'OIDC_PROVIDERS',{}).get(provider,{})
    if not options.get('client_id') or not options.get('client_secret'):return None
    if provider=='google':
        endpoints={'issuer':'https://accounts.google.com','authorize':'https://accounts.google.com/o/oauth2/v2/auth','token':'https://oauth2.googleapis.com/token','jwks':'https://www.googleapis.com/oauth2/v3/certs'}
    elif provider=='microsoft':
        tenant=options.get('tenant','')
        if not re.fullmatch(r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}',tenant):return None
        authority='https://login.microsoftonline.com/'+tenant.lower()
        endpoints={'issuer':authority+'/v2.0','authorize':authority+'/oauth2/v2.0/authorize','token':authority+'/oauth2/v2.0/token','jwks':authority+'/discovery/v2.0/keys'}
    else:return None
    return {**options,**endpoints,'redirect_uri':base+reverse('external_callback',args=[provider])}


def available():return [p for p in ('google','microsoft') if provider_config(p)]


def bounded_json(method,url,**kwargs):
    # Endpoints come solely from constants above; token headers cannot supply URLs.
    with requests.Session() as session:
        session.trust_env=False
        with session.request(method,url,timeout=(5,10),allow_redirects=False,stream=True,**kwargs) as response:
            if response.status_code!=200:raise ValueError('Provider rejected request')
            raw=b''
            for chunk in response.iter_content(8192):
                raw+=chunk
                if len(raw)>256*1024:raise ValueError('Provider response too large')
            value=json.loads(raw)
            if not isinstance(value,dict):raise ValueError('Invalid provider response')
            return value


@require_POST
@never_cache
def start(request,provider):
    config=provider_config(provider)
    if not config:raise Http404
    if request.user.is_authenticated:return redirect('home')
    if not consume_bucket('oidc:start:'+client_address(request),50):return HttpResponse('Te veel pogingen.',status=429)
    verifier=secrets.token_urlsafe(48);state=secrets.token_urlsafe(32);nonce=secrets.token_urlsafe(32)
    request.session.cycle_key()
    request.session['oidc']={'provider':provider,'state':state,'nonce':nonce,'verifier':verifier,'at':timezone.now().timestamp()}
    params={'client_id':config['client_id'],'redirect_uri':config['redirect_uri'],'response_type':'code','response_mode':'query','scope':'openid','state':state,'nonce':nonce,'code_challenge':base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode(),'code_challenge_method':'S256'}
    return redirect(config['authorize']+'?'+urlencode(params))


def verify_token(token,config,nonce):
    if not isinstance(token,str) or len(token)>32000:raise ValueError('Invalid token')
    header=jwt.get_unverified_header(token)
    if header.get('alg')!='RS256' or not isinstance(header.get('kid'),str):raise ValueError('Invalid algorithm')
    keys=bounded_json('GET',config['jwks']).get('keys',[])
    if not isinstance(keys,list) or any(not isinstance(key,dict) for key in keys):raise ValueError('Invalid signing keys')
    matches=[key for key in keys if key.get('kid')==header['kid'] and key.get('kty')=='RSA' and key.get('use','sig')=='sig' and key.get('alg','RS256')=='RS256']
    if len(matches)!=1:raise ValueError('Invalid signing key')
    key=jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(matches[0]))
    claims=jwt.decode(token,key,algorithms=['RS256'],audience=config['client_id'],issuer=config['issuer'],leeway=30,options={'require':['exp','iat','iss','aud','sub','nonce']})
    if not isinstance(claims.get('sub'),str) or not claims['sub'] or len(claims['sub'])>255 or not isinstance(claims.get('nonce'),str) or not constant_time_compare(claims['nonce'],nonce):raise ValueError('Invalid subject or nonce')
    if claims.get('azp',config['client_id'])!=config['client_id']:raise ValueError('Invalid authorized party')
    if isinstance(claims['aud'],list) and len(claims['aud'])>1 and claims.get('azp')!=config['client_id']:raise ValueError('Missing authorized party')
    return claims


@never_cache
def callback(request,provider):
    config=provider_config(provider);pending=request.session.pop('oidc',None)
    valid=config and pending and pending.get('provider')==provider and 0<=timezone.now().timestamp()-pending.get('at',0)<600 and constant_time_compare(request.GET.get('state',''),pending.get('state',''))
    code=request.GET.get('code','')
    if request.user.is_authenticated:return redirect('home')
    if not valid or not code or len(code)>4096 or request.GET.get('error'):return HttpResponse('Externe aanmelding verlopen of ongeldig. Begin opnieuw bij Inloggen.',status=400)
    if not consume_bucket('oidc:callback:'+client_address(request),50):return HttpResponse('Te veel pogingen.',status=429)
    try:
        result=bounded_json('POST',config['token'],data={'grant_type':'authorization_code','code':code,'redirect_uri':config['redirect_uri'],'client_id':config['client_id'],'client_secret':config['client_secret'],'code_verifier':pending['verifier']})
        claims=verify_token(result.get('id_token'),config,pending['nonce'])
        identity=ExternalIdentity.objects.select_related('user__school').filter(provider=provider,issuer=config['issuer'],subject=claims['sub'],active=True,user__is_active=True,user__actief=True,user__school__actief=True).first()
        if not identity:raise ValueError('No school binding')
    except (ValueError,TypeError,KeyError,jwt.PyJWTError,requests.RequestException):
        return HttpResponse('Externe aanmelding is niet gelukt of dit account is niet door school gekoppeld. Gebruik je SchoolBrug-wachtwoord of neem contact op met school.',status=403)
    from .login_codes import SchoolLoginView
    user=identity.user;user.backend=settings.AUTHENTICATION_BACKENDS[0]
    class VerifiedForm(forms.Form):
        def get_user(self):return user
    view=SchoolLoginView();view.setup(request);view.next_page=reverse('home')
    return view.form_valid(VerifiedForm())


@login_required
@never_cache
def identities(request):
    require_admin(request.user)
    choices=available()
    class IdentityForm(forms.Form):
        user=forms.ModelChoiceField(label='Bestaand SchoolBrug-account',queryset=AppUser.objects.filter(school=request.user.school,is_active=True,actief=True))
        provider=forms.ChoiceField(label='Provider',choices=[(p,p.title()) for p in choices])
        subject=forms.CharField(label='Exact OIDC subject (sub), door de eigen identiteitsbeheerder gecontroleerd; geen e-mailadres',max_length=255)
        checked=forms.BooleanField(label='Ik heb bij de identiteitsbeheerder gecontroleerd dat dit subject bij deze persoon en deze applicatie hoort.')
    form=IdentityForm(request.POST if request.method=='POST' else None)
    if request.method=='POST' and request.POST.get('revoke'):
        item=get_object_or_404(ExternalIdentity,pk=request.POST['revoke'],user__school=request.user.school)
        item.active=False;item.save(update_fields=['active']);return redirect('external_identities')
    if request.method=='POST' and form.is_valid():
        config=provider_config(form.cleaned_data['provider'])
        if ExternalIdentity.objects.filter(issuer=config['issuer'],subject=form.cleaned_data['subject']).exists():form.add_error('subject','Dit subject is al gekoppeld; controleer de bestaande koppeling.')
        else:
            ExternalIdentity.objects.create(user=form.cleaned_data['user'],provider=form.cleaned_data['provider'],issuer=config['issuer'],subject=form.cleaned_data['subject'])
            messages.success(request,'Externe identiteit gekoppeld. Er zijn geen rechten gewijzigd.');return redirect('external_identities')
    return render(request,'accounts/identities.html',{'form':form,'configured':bool(choices),'identities':ExternalIdentity.objects.filter(user__school=request.user.school).select_related('user')})
