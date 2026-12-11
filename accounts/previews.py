import secrets
import time


def store_preview(request, name, payload):
    payload = dict(payload, token=secrets.token_urlsafe(24), user_id=request.user.pk,
                   expires_at=time.time() + 1200)
    request.session[name] = payload
    return payload


def load_preview(request, name, token):
    payload = request.session.get(name)
    if not payload or payload.get('user_id') != request.user.pk:
        return None
    if payload.get('expires_at', 0) < time.time() or not secrets.compare_digest(payload.get('token', ''), token):
        return None
    return payload
