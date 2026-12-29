"""Service layer for Cloudinary image storage.

Keeping upload/delete/url logic in one class means image handling can change
(renaming folders, swapping providers) without touching serializers or views.
"""

import uuid

import cloudinary
import cloudinary.uploader
from cloudinary import CloudinaryImage


class ImageUploadError(Exception):
    """Raised when an upload cannot be performed, e.g. missing credentials."""


class CloudinaryImageStorage:
    """Uploads and deletes image assets, and builds their display URLs."""

    AVATAR_FOLDER = "minisocial/avatars"
    POST_FOLDER = "minisocial/posts"

    def __init__(self, folder):
        self.folder = folder

    def upload(self, uploaded_file):
        """Stores the file on Cloudinary and returns its public id."""
        if not cloudinary.config().cloud_name:
            raise ImageUploadError(
                "Image uploads are not configured: add your Cloudinary "
                "credentials to backend/.env and restart the server."
            )
        try:
            result = cloudinary.uploader.upload(
                uploaded_file,
                folder=self.folder,
                public_id=f"{uuid.uuid4()}",
                resource_type="image",
            )
        except Exception as exc:
            # Catches cloudinary.exceptions.AuthorizationRequired and any
            # network error so they surface as a clean 400 to the caller.
            raise ImageUploadError(
                f"Image upload failed: {exc}. "
                "Check your Cloudinary credentials in backend/.env."
            ) from exc
        return result["public_id"]

    def delete(self, public_id):
        """Removes an existing asset; ignores empty ids (no image yet).

        Cloud API failures are tolerated so a remote hiccup can never roll
        back an already-committed database change; the remote asset is then
        simply an orphan that can be cleaned up from the Cloudinary console.
        """
        if not public_id:
            return
        try:
            cloudinary.uploader.destroy(public_id)
        except Exception:
            pass

    @staticmethod
    def build_url(public_id):
        """Derives the display URL, or None when there is no image.

        `fetch_format`/`quality` ask Cloudinary to deliver an auto-negotiated
        format and compression for the requesting browser, which keeps avatar
        and post images light without storing multiple variants.
        """
        if not public_id:
            return None
        return CloudinaryImage(public_id).build_url(
            fetch_format="auto", quality="auto"
        )


def has_allowed_image_signature(uploaded_file):
    """Checks the file's actual magic bytes instead of trusting its declared
    content type. Accepts JPEG, PNG and WebP; rewinds the file afterwards."""
    uploaded_file.seek(0)
    header = uploaded_file.read(12)
    uploaded_file.seek(0)

    is_jpeg = header.startswith(b"\xff\xd8\xff")
    is_png = header.startswith(b"\x89PNG")
    is_webp = header.startswith(b"RIFF") and header[8:12] == b"WEBP"
    return is_jpeg or is_png or is_webp


avatar_storage = CloudinaryImageStorage(CloudinaryImageStorage.AVATAR_FOLDER)
post_image_storage = CloudinaryImageStorage(CloudinaryImageStorage.POST_FOLDER)
