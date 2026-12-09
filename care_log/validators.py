import os

from django.core.exceptions import ValidationError

ALLOWED_PHOTO_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_PHOTO_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


def validate_care_photo(file_obj):
    """Validasi ekstensi (JPG, PNG, WEBP) dan ukuran maksimal 5 MB."""
    if not file_obj:
        return file_obj

    ext = os.path.splitext(getattr(file_obj, "name", "") or "")[1].lower()
    if ext not in ALLOWED_PHOTO_EXTENSIONS:
        raise ValidationError(
            "Format foto tidak didukung. Gunakan file JPG, PNG, atau WEBP."
        )

    size = getattr(file_obj, "size", 0) or 0
    if size > MAX_PHOTO_SIZE_BYTES:
        raise ValidationError("Ukuran foto maksimal 5 MB.")

    return file_obj
