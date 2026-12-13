"""Database-backed login throttling, minimal request audit and response policy."""
import hashlib
import hmac
import ipaddress
from datetime import timedelta
from django.conf import settings
from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from .models import LoginRateBucket, AuditEvent


def consume_bucket(identifier, limit):
    key = hmac.new(settings.SECRET_KEY.encode(), identifier.encode(), hashlib.sha256).hexdigest()
    now = timezone.now()
    with transaction.atomic():
        bucket, _ = LoginRateBucket.objects.select_for_update().get_or_create(key=key,
            defaults={'window_start':now})
        if bucket.window_start <= now-timedelta(minutes=15):
            bucket.window_start, bucket.count = now, 0
        if bucket.count >= limit:
            return False
        bucket.count += 1
        bucket.save(update_fields=['window_start','count'])
    return True


def client_address(request):
    value = request.META.get('REMOTE_ADDR','unknown')
    # Only enable forwarded headers behind the private, trusted Compose proxy.
    if getattr(settings, 'SECURE_PROXY_SSL_HEADER', None):
        value = request.META.get('HTTP_X_FORWARDED_FOR',value).split(',')[-1].strip()
    try: return str(ipaddress.ip_address(value))
    except ValueError: return 'unknown'


class AuthenticationRateLimitMiddleware:
    def __init__(self,get_response): self.get_response=get_response
    def __call__(self,request): return self.get_response(request)
    def process_view(self,request,view_func,view_args,view_kwargs):
        route=request.resolver_match.url_name if request.resolver_match else ''
        if request.method != 'POST' or route not in ('login','password_reset'): return None
        address=client_address(request)
        account=request.POST.get('username',request.POST.get('email','')).strip().casefold()
        limit=10 if route=='login' else 5
        if not consume_bucket(f'{route}:ip:{address}',200) or not consume_bucket(f'{route}:pair:{address}:{account}',limit):
            response=HttpResponse('Te veel inlog- of herstelpogingen. Probeer het over 15 minuten opnieuw.',status=429,content_type='text/plain; charset=utf-8')
            response['Retry-After']='900'
            return response
        return None


class AuditAndPolicyMiddleware:
    def __init__(self,get_response): self.get_response=get_response
    def __call__(self,request):
        mutating=request.method in ('POST','PUT','PATCH','DELETE')
        actor_before=request.user if mutating and request.user.is_authenticated else None
        if request.path != '/healthz/' and request.user.is_authenticated and request.user.school.login_email_code_required:
            from .login_codes import signature
            verified=request.session.get('email_code_verified',{})
            if verified.get('user_id')!=request.user.pk or not hmac.compare_digest(verified.get('signature',''),signature(request.user)):
                from django.contrib.auth import logout
                from django.shortcuts import redirect
                logout(request)
                return redirect('login')
        response=self.get_response(request)
        actor=request.user if mutating and request.user.is_authenticated else actor_before
        if mutating and actor is not None:
            match=request.resolver_match
            targets={key:value for key,value in (match.kwargs.items() if match else []) if key.endswith('_id') and isinstance(value,int)}
            AuditEvent.objects.create(school=actor.school,actor=actor,
                route=(match.view_name if match else 'unknown')[:150],target_ids=targets,status_code=response.status_code)
        if request.path.startswith('/privacy/gezondheid/'):
            response['Cache-Control']='private, no-store, max-age=0'
            response['Referrer-Policy']='no-referrer'
            response['X-Robots-Tag']='noindex, nofollow'
        response['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; media-src 'self'; connect-src 'self'; font-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'; worker-src 'self'"
        return response
