"""
Reusable base views and helpers for API endpoints.
Keeps list/create/detail patterns consistent and DRY across apps.
"""
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.generics import ListCreateAPIView
from django.core.exceptions import ObjectDoesNotExist

from ulid import ULID

from .helpers import ApiResponse, Authorization
from .pagination import CustomPagination


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def parse_ulid_id(uid, not_found_message="Resource not found"):
    """
    Parse a string as ULID and return lowercase id string.
    Returns (id_str, None) on success, (None, Response) on error.
    """
    if not uid:
        return None, ApiResponse.error(
            error="Invalid ID",
            http_status=status.HTTP_400_BAD_REQUEST,
        )
    try:
        ulid_obj = ULID.from_str(str(uid).strip().upper())
        return str(ulid_obj).lower(), None
    except (ValueError, TypeError):
        return None, ApiResponse.error(
            error=not_found_message,
            http_status=status.HTTP_404_NOT_FOUND,
        )


def require_subscription(request):
    """
    Enforce subscription for non-admin users.
    Returns None if allowed, or a Response to return if not allowed.
    """
    if getattr(request.user, "role", None) == "admin":
        return None
    from schools.models import School

    school = School.objects.filter(id=request.user.school_id).first()
    is_valid = Authorization().subscription_verification(request.user, school)
    if not is_valid:
        return ApiResponse.error(
            error="Your subscription plan has expired. Please contact the administrator.",
            http_status=status.HTTP_403_FORBIDDEN,
        )
    return None


# ---------------------------------------------------------------------------
# Mixins
# ---------------------------------------------------------------------------


class JWTAuthMixin:
    """Standard JWT auth for API views."""
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]


class SchoolFilterQuerysetMixin:
    """
    Restrict queryset by school_id for non-admin/non-moderator.
    Set .school_lookup = 'school_id' (default) or the model's FK attribute.
    """

    school_lookup = "school_id"

    def get_queryset_base(self, model, request):
        if request.user.role in ("admin", "moderator"):
            return model.objects.all()
        school_id = getattr(request.user, "school_id", None)
        if not school_id:
            return model.objects.none()
        return model.objects.filter(**{self.school_lookup: school_id})


class SoftDeleteListMixin:
    """
    For list(): filter is_deleted=False; admin sees all.
    Use with a queryset that has is_deleted field.
    """

    def get_list_queryset(self, queryset, request):
        queryset = queryset.filter(is_deleted=False)
        if request.user.role == "admin":
            queryset = self.get_queryset()
        return queryset


class StandardListCreateMixin:
    """
    Standard list() behaviour: _all -> full list; else paginate or return {data: [...]}.
    Use with ListCreateAPIView; requires pagination_class, get_serializer, get_queryset.
    """

    list_message = "Retrieved successfully"

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        if hasattr(self, "get_list_queryset"):
            queryset = self.get_list_queryset(queryset, request)
        if "_all" in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message=self.list_message,
            )
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={"data": serializer.data},
            message=self.list_message,
        )


# ---------------------------------------------------------------------------
# Base views (optional use)
# ---------------------------------------------------------------------------


class BaseListCreateView(
    JWTAuthMixin,
    ListCreateAPIView,
):
    """ListCreateAPIView with JWT auth and CustomPagination."""
    pagination_class = CustomPagination


class BaseDetailView(JWTAuthMixin, APIView):
    """
    Base for get/put/delete by ULID.
    Subclass must set: model, serializer_class, not_found_message,
    and optionally basic_serializer_class (for put), allow_soft_delete (bool).
    """

    model = None
    serializer_class = None
    basic_serializer_class = None
    not_found_message = "Resource not found"
    allow_soft_delete = True
    delete_require_roles = ("admin", "moderator")

    def get_object(self, pk):
        return self.model.objects.get(pk=pk)

    def get(self, request, pk):
        pk_str, err = parse_ulid_id(pk, self.not_found_message)
        if err is not None:
            return err
        try:
            obj = self.get_object(pk_str)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error=self.not_found_message,
                http_status=status.HTTP_404_NOT_FOUND,
            )
        except Exception as e:
            return ApiResponse.error(
                error=str(e),
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        serializer = self.serializer_class(obj)
        return ApiResponse.success(
            data=serializer.data,
            message=f"{self.model.__name__} retrieved successfully",
        )

    def put(self, request, pk):
        pk_str, err = parse_ulid_id(pk, self.not_found_message)
        if err is not None:
            return err
        sub_err = require_subscription(request)
        if sub_err is not None:
            return sub_err
        try:
            obj = self.get_object(pk_str)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error=self.not_found_message,
                http_status=status.HTTP_404_NOT_FOUND,
            )
        serializer_class = self.basic_serializer_class or self.serializer_class
        serializer = serializer_class(obj, data=request.data, partial=True)
        if not serializer.is_valid():
            return ApiResponse.error(http_data=serializer.errors)
        serializer.save()
        out_serializer = self.serializer_class(obj)
        return ApiResponse.success(
            data=out_serializer.data,
            message=f"{self.model.__name__} updated successfully",
        )

    def delete(self, request, pk):
        if request.user.role not in self.delete_require_roles:
            return ApiResponse.error(
                error="You do not have permission to delete this resource",
                http_status=status.HTTP_403_FORBIDDEN,
            )
        pk_str, err = parse_ulid_id(pk, self.not_found_message)
        if err is not None:
            return err
        try:
            obj = self.get_object(pk_str)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error=self.not_found_message,
                http_status=status.HTTP_404_NOT_FOUND,
            )
        if request.user.role == "admin":
            obj.delete()
        elif self.allow_soft_delete and getattr(obj, "soft_delete", None):
            if getattr(obj, "is_deleted", False):
                return ApiResponse.error(
                    error="Resource already deleted",
                    http_status=status.HTTP_400_BAD_REQUEST,
                )
            obj.soft_delete()
        else:
            obj.delete()
        return ApiResponse.success(
            message=f"{self.model.__name__} deleted successfully",
            http_status=status.HTTP_204_NO_CONTENT,
        )
