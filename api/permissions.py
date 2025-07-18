from rest_framework.permissions import BasePermission


class HasPermission(BasePermission):
    """
    Custom permission class to check if a user has the required permission for an action.
    """

    class UserViewSet:
        list = 'view_all_users'
        retrieve = 'view_user'
        create = 'add_user'
        update = 'edit_user'
        partial_update = 'edit_user'
        destroy = 'delete_user'

    class CbtExamView:
        get = 'view_cbt_exam'
        post = 'add_cbt_exam'
        put = 'edit_cbt_exam'
        delete = 'delete_cbt_exam'

    class CbtResultsView:
        get = 'view_cbt_results'
        post = 'add_cbt_result'

    class CbtResultDetailView:
        get = 'view_cbt_result'
        put = 'edit_cbt_result'
        delete = 'delete_cbt_result'

    class TransactionView:
        get = 'view_transaction'
        post = 'add_transaction'
        put = 'edit_transaction'
        delete = 'delete_transaction'

    def has_permission(self, request, view):
        # Allow admins to bypass all permission checks
        if request.user.role == 'admin':
            return True

        # Allow moderators to bypass all except delete permissions
        if request.user.role == 'moderator' and view.action != 'destroy':
            return True

        # Get the view name and action
        view_name = view.__class__.__name__
        action = getattr(view, 'action', request.method.lower())

        # Dynamically check if the permission exists
        if hasattr(self, view_name) and hasattr(getattr(self, view_name), action):
            required_permission = getattr(getattr(self, view_name), action)
            return request.user and request.user.permissions(required_permission)

        # Default to deny if no permission is defined
        return False