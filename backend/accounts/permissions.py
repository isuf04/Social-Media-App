"""Object-level permissions shared across MiniSocial apps."""

from rest_framework import permissions


class IsOwnerOrReadOnly(permissions.BasePermission):
    """Reads are open to any authenticated user; writes only to the owner.

    The attribute linking the object to its owner is configurable per view
    via `owner_field`, defaulting to `author` (posts, comments).
    """

    owner_field = "author"
    message = "Only the owner of this object can modify or delete it."

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return getattr(obj, self.owner_field) == request.user
