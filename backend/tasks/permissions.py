from rest_framework.permissions import BasePermission, SAFE_METHODS


class AdminReaderPermission(BasePermission):
    """
    Admin : toutes les actions.
    Reader : lecture uniquement.
    Les autres utilisateurs : accès refusé.
    """

    def has_permission(self, request, view):

        user = request.user

        if not user or not user.is_authenticated:
            return False

        is_admin = user.groups.filter(name="Admin").exists()
        is_reader = user.groups.filter(name="Reader").exists()

        # Admin : accès à toutes les actions
        if is_admin:
            return True

        # Reader : accès uniquement en lecture
        if is_reader and request.method in SAFE_METHODS:
            return True

        return False
