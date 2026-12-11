import io
from pathlib import Path
from PIL import Image, ImageOps, UnidentifiedImageError
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile


def inspect_image(file, max_bytes=50 * 1024 * 1024, max_pixels=40_000_000):
    if file.size > max_bytes:
        raise ValidationError('De afbeelding is te groot.')
    try:
        file.seek(0)
        raw = file.read()
        file.seek(0)
        with Image.open(io.BytesIO(raw)) as image:
            if image.format not in ('JPEG', 'PNG') or image.width * image.height > max_pixels:
                raise ValidationError('Gebruik een JPEG- of PNG-afbeelding met een beperkte resolutie.')
            image.verify()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise ValidationError('Het bestand is geen geldige, veilige afbeelding.')


def validate_avatar(file):
    inspect_image(file, max_bytes=3 * 1024 * 1024, max_pixels=16_000_000)


def prepare_photo(file, avatar=False):
    inspect_image(file, max_bytes=3 * 1024 * 1024 if avatar else 50 * 1024 * 1024,
                  max_pixels=16_000_000 if avatar else 40_000_000)
    file.seek(0)
    with Image.open(file) as original:
        image = ImageOps.exif_transpose(original).convert('RGBA')
        image.thumbnail((512, 512) if avatar else (2560, 2560))
        background = Image.new('RGB', image.size, 'white')
        background.paste(image, mask=image.getchannel('A'))
        output = io.BytesIO()
        background.save(output, 'JPEG', quality=85, optimize=True)
    return ContentFile(output.getvalue(), name='profielfoto.jpg' if avatar else 'foto.jpg')
