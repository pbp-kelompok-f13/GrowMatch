"""Validation for plant image uploads, shared by the web form and the REST API."""

import os

from django.core.exceptions import ValidationError

MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5 MB, as promised in the upload UI
ALLOWED_IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png")
ALLOWED_IMAGE_FORMATS = ("JPEG", "PNG")


def validate_plant_image(upload):
    """Accept only JPG/PNG files of at most 5 MB.

    The extension is checked first (cheap and gives a clear message), then the
    real format that Pillow detected, so a renamed file cannot slip through.
    """
    if not upload:
        return

    name = getattr(upload, "name", "") or ""
    if os.path.splitext(name)[1].lower() not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError("Upload a JPG or PNG image.", code="invalid_extension")

    size = getattr(upload, "size", None)
    if size is not None and size > MAX_IMAGE_SIZE:
        raise ValidationError("The image must be 5 MB or smaller.", code="file_too_large")

    # forms.ImageField / DRF ImageField attach the Pillow image to the upload.
    image = getattr(upload, "image", None)
    if image is not None and image.format not in ALLOWED_IMAGE_FORMATS:
        raise ValidationError("Upload a JPG or PNG image.", code="invalid_format")
