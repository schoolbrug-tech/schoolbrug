"""Explicit self-test to the currently registered device, without pupil content."""
import json
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from pywebpush import WebPushException, webpush
from accounts.middleware import consume_bucket
from .push import valid_endpoint


@login_required
@require_POST
def test_notification(request):
    if not consume_bucket(f'push-test:{request.user.pk}', 5):
        return JsonResponse({'error': 'Te veel tests. Probeer het over 15 minuten opnieuw.'}, status=429)
    try:
        data = json.loads(request.body)
        endpoint = data.get('endpoint') if isinstance(data, dict) else None
        if not isinstance(endpoint, str) or not valid_endpoint(endpoint):
            raise ValueError
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'error': 'Ongeldige apparaatregistratie.'}, status=400)
    subscription = request.user.push_subscriptions.filter(endpoint=endpoint).first()
    if not subscription:
        return JsonResponse({'error': 'Schakel meldingen eerst in op dit apparaat.'}, status=404)
    if not settings.WEBPUSH_PRIVATE_KEY or not settings.WEBPUSH_SUBJECT:
        return JsonResponse({'error': 'De schoolbeheerder moet pushmeldingen nog instellen.'}, status=503)
    try:
        webpush(subscription_info={'endpoint': subscription.endpoint, 'keys': subscription.keys},
            data=json.dumps({'title': 'SchoolBrug — testmelding', 'body': 'De testmelding heeft dit apparaat bereikt.',
                             'url': '/accounts/instellingen/'}),
            vapid_private_key=settings.WEBPUSH_PRIVATE_KEY, vapid_claims={'sub': settings.WEBPUSH_SUBJECT},
            timeout=10, ttl=120)
    except WebPushException as exc:
        status = exc.response.status_code if exc.response is not None else None
        if status in (404, 410):
            subscription.delete()
        return JsonResponse({'error': 'Testmelding niet verstuurd. Schakel meldingen opnieuw in en probeer nogmaals.'}, status=502)
    except (OSError, ValueError):
        return JsonResponse({'error': 'Testmelding niet verstuurd. Laat de pushinstellingen controleren.'}, status=502)
    return JsonResponse({'message': 'Test aangeboden aan de pushdienst. Controleer of je de melding op dit apparaat ziet.'})
