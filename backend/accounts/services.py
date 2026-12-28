"""Service layer for Cloudinary image storage.

Keeping upload/delete/url logic in one class means image handling can change
(renaming folders, swapping providers) without touching serializers or views.
"""

import uuid

import cloudinary


class CloudinaryImageStorage:
    """Uploads and deletes image assets, and builds their display URLs."""

    AVATAR_FOLDER = "minisocial/avatars"
    POST_FOLDER = "minisocial/posts"

    def __init__(self, folder):
        self.folder = folder

    def upload(self, uploaded_file):
        """Stores the file on Cloudinary and returns its public id."""
        result = cloudinary.uploader.upload(
            uploaded_file,
            folder=self.folder,
            public_id=f"{uuid.uuid4()}",
            resource_type="image",
        )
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
        """Derives the display URL, or None when there is no image."""
        if not public_id:
            return None
        return cloudinary.CloudinaryImage(public_id).build_url()


avatar_storage = CloudinaryImageStorage(CloudinaryImageStorage.AVATAR_FOLDER)
post_image_storage = CloudinaryImageStorage(CloudinaryImageStorage.POST_FOLDER)
