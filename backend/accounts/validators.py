"""Shared request-file validation used by avatar and post image uploads."""

from rest_framework import serializers

from .services import has_allowed_image_signature


def validate_image_upload(file, max_bytes, allowed_types, label):
    """One validator for every uploaded image field.

    Checks the declared size, the declared content type, and the file's real
    magic bytes, so a renamed or mislabeled file cannot slip through.
    """
    if file.size > max_bytes:
        megabytes = max_bytes // (1024 * 1024)
        raise serializers.ValidationError(
            f"{label} must be {megabytes} MB or smaller."
        )
    if (
        file.content_type not in allowed_types
        or not has_allowed_image_signature(file)
    ):
        raise serializers.ValidationError(
            f"{label} must be a JPEG, PNG or WebP image."
        )
    return file
