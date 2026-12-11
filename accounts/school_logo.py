import io

from django.core.files.base import ContentFile
from PIL import Image, ImageOps
from students.photos import inspect_image


def validate_logo(file):
    inspect_image(file, max_bytes=2 * 1024 * 1024, max_pixels=8_000_000)


def prepare_logo(file):
    validate_logo(file)
    file.seek(0)
    with Image.open(file) as original:
        image = ImageOps.exif_transpose(original).convert('RGBA')
        image.thumbnail((512, 512))
        output = io.BytesIO()
        image.save(output, 'PNG', optimize=True)
    return ContentFile(output.getvalue(), name='schoollogo.png')
