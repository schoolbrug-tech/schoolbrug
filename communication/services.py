"""Optional self-hosted translation; failures never replace original messages."""
from django.conf import settings
import json
import logging
import os
import re
import urllib.request
import urllib.parse
logger = logging.getLogger(__name__)

def vertaal_bericht(message, talen=None):
    if not settings.TRANSLATION_ENABLED:
        return {}
    base_url = os.environ.get('LIBRETRANSLATE_URL', '').rstrip('/')
    cache = dict(message.translated_bodies or {})
    if not base_url: return cache
    for language in set(talen or []):
        if not re.fullmatch(r'[a-z]{2,3}(-[A-Za-z]{2,4})?', language) or cache.get(language): continue
        try:
            data = urllib.parse.urlencode({'q':message.body, 'source':'auto', 'target':language}).encode()
            request = urllib.request.Request(base_url+'/translate', data=data,
                headers={'Content-Type':'application/x-www-form-urlencoded'})
            with urllib.request.urlopen(request, timeout=10) as response:
                value = json.loads(response.read(200000)).get('translatedText')
                if isinstance(value, str) and value: cache[language] = value
        except (OSError, ValueError, TypeError, AttributeError):
            logger.warning('Vertaalservice niet beschikbaar voor taal %s', language)
    message.translated_bodies = cache
    message.save(update_fields=['translated_bodies'])
    return cache
