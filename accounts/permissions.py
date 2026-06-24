from rest_framework import permissions

class IsAdmin(permissions.BasePermission):
    """
    Allows access only to Admin users.
    """
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.is_admin_role


class IsEngineerOrReadOnly(permissions.BasePermission):
    """
    Allows write access to Engineers and Admins, read-only to others.
    """
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_engineer_role


class IsOperatorOrReadOnly(permissions.BasePermission):
    """
    Allows write/update access to Operators, Engineers and Admins, read-only to others.
    """
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_operator_role
