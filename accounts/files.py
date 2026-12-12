from pathlib import Path
from uuid import uuid4
from django.core.exceptions import ValidationError
from django.http import FileResponse, Http404


def private_upload(instance, filename):
    return f'private/{uuid4().hex}{Path(filename).suffix.lower()}'


def validate_upload(file):
    if file.size > 50 * 1024 * 1024:
        raise ValidationError('Een bestand mag maximaal 50 MB groot zijn.')
    extension = Path(file.name).suffix.lower()
    header = file.read(16)
    file.seek(0)
    valid = {
        '.pdf': header.startswith(b'%PDF-'),
        '.jpg': header.startswith(b'\xff\xd8\xff'),
        '.jpeg': header.startswith(b'\xff\xd8\xff'),
        '.png': header.startswith(b'\x89PNG\r\n\x1a\n'),
        '.mp4': header[4:8] == b'ftyp',
        '.webm': header.startswith(b'\x1aE\xdf\xa3'),
    }
    if extension in ('.jpg','.jpeg','.png') and valid.get(extension):
        from students.photos import inspect_image
        inspect_image(file)
    if not valid.get(extension, False):
        raise ValidationError('Kies een geldig PDF-, JPEG-, PNG-, MP4- of WebM-bestand.')


def private_response(file, inline=False, filename=None):
    try:
        response = FileResponse(file.open('rb'), as_attachment=not inline, filename=filename or Path(file.name).name)
    except FileNotFoundError:
        raise Http404('Bestand niet gevonden.')
    response['Cache-Control'] = 'private, no-store'
    response['X-Content-Type-Options'] = 'nosniff'
    return response
