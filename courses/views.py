from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.generics import ListCreateAPIView
from django.core.exceptions import ObjectDoesNotExist
from ulid import ULID

from .models import Course, ContentSubmission, StaffAdministrativeNote
from .serializers import (
    CourseBasicSerializer,
    CourseRelationSerializer,
    ContentSubmissionBasicSerializer,
    ContentSubmissionRelationSerializer,
)
from api.helpers import ApiResponse, Authorization, Utils
from api.pagination import CustomPagination
from api.filters import QueryFilter
from schools.models import School
from stakeholders.models import Stakeholder
from django.conf import settings
from django.db.models import Count, Q

app_env = settings.APP_ENVIRONMENT


class CoursesView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = CourseRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        qs = Course.objects.select_related(
            'school', 'subject', 'creator', 'updated_by', 'lead_instructor', 'lead_instructor__user'
        ).filter(is_deleted=False)
        if self.request.user.role not in ['admin', 'moderator']:
            if self.request.user.school_id:
                qs = qs.filter(school_id=self.request.user.school_id)
            else:
                qs = qs.none()
        return QueryFilter.apply_filters(qs, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Courses retrieved successfully'
            )
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Courses retrieved successfully'
        )

    def post(self, request):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if request.user.role != 'admin' and not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            data = request.data.copy()
            data['school_id'] = data.get('school_id') or request.user.school_id
            serializer = CourseBasicSerializer(data=data)
            if serializer.is_valid():
                is_valid, result = Utils.verify_ids(
                    request, data, state='create', school_required=True
                )
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                return ApiResponse.success(
                    data=serializer.data,
                    message='Course created successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            if app_env == 'development':
                print(f"Error creating course: {str(error)}")
            return ApiResponse.error(
                error=f'Error creating course: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class CourseDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, course_id):
        try:
            cid = str(ULID.from_str(course_id.upper())).lower()
            course = Course.objects.select_related(
                'school', 'subject', 'creator', 'updated_by', 'lead_instructor', 'lead_instructor__user'
            ).get(id=cid)
            if course.is_deleted:
                return ApiResponse.error(error='Course not found', http_status=status.HTTP_404_NOT_FOUND)
            if request.user.role not in ['admin', 'moderator'] and course.school_id != request.user.school_id:
                return ApiResponse.error(error='Forbidden', http_status=status.HTTP_403_FORBIDDEN)
            serializer = CourseRelationSerializer(course)
            return ApiResponse.success(data=serializer.data, message='Course retrieved successfully')
        except (ObjectDoesNotExist, ValueError):
            return ApiResponse.error(error='Course not found', http_status=status.HTTP_404_NOT_FOUND)

    def put(self, request, course_id):
        try:
            cid = str(ULID.from_str(course_id.upper())).lower()
            course = Course.objects.get(id=cid)
            if course.is_deleted:
                return ApiResponse.error(error='Course not found', http_status=status.HTTP_404_NOT_FOUND)
            if request.user.role not in ['admin', 'moderator'] and course.school_id != request.user.school_id:
                return ApiResponse.error(error='Forbidden', http_status=status.HTTP_403_FORBIDDEN)
            data = request.data.copy()
            serializer = CourseBasicSerializer(course, data=data, partial=True)
            if serializer.is_valid():
                is_valid, result = Utils.verify_ids(request, data, state='update')
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(updated_by_id=request.user.id, **result)
                out = CourseRelationSerializer(course).data
                return ApiResponse.success(data=out, message='Course updated successfully')
            return ApiResponse.error(http_data=serializer.errors)
        except (ObjectDoesNotExist, ValueError):
            return ApiResponse.error(error='Course not found', http_status=status.HTTP_404_NOT_FOUND)

    def delete(self, request, course_id):
        try:
            cid = str(ULID.from_str(course_id.upper())).lower()
            course = Course.objects.get(id=cid)
            if request.user.role not in ['admin', 'moderator'] and course.school_id != request.user.school_id:
                return ApiResponse.error(error='Forbidden', http_status=status.HTTP_403_FORBIDDEN)
            course.soft_delete()
            return ApiResponse.success(message='Course deleted successfully')
        except (ObjectDoesNotExist, ValueError):
            return ApiResponse.error(error='Course not found', http_status=status.HTTP_404_NOT_FOUND)


class ContentSubmissionsView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = ContentSubmissionRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        qs = ContentSubmission.objects.select_related(
            'course', 'course__school', 'course__subject', 'submitted_by', 'submitted_by__user',
            'creator', 'updated_by'
        ).filter(is_deleted=False)
        if self.request.user.role not in ['admin', 'moderator']:
            if self.request.user.school_id:
                qs = qs.filter(course__school_id=self.request.user.school_id)
            else:
                qs = qs.none()
        return QueryFilter.apply_filters(qs, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Content submissions retrieved successfully'
            )
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Content submissions retrieved successfully'
        )

    def post(self, request):
        try:
            data = request.data.copy()
            serializer = ContentSubmissionBasicSerializer(data=data)
            if serializer.is_valid():
                is_valid, result = Utils.verify_ids(request, data, state='create')
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                return ApiResponse.success(
                    data=serializer.data,
                    message='Content submission created successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            if app_env == 'development':
                print(f"Error creating content submission: {str(error)}")
            return ApiResponse.error(
                error=f'Error creating content submission: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ContentSubmissionDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, submission_id):
        try:
            sid = str(ULID.from_str(submission_id.upper())).lower()
            sub = ContentSubmission.objects.select_related(
                'course', 'submitted_by', 'submitted_by__user', 'creator', 'updated_by'
            ).get(id=sid)
            if sub.is_deleted:
                return ApiResponse.error(error='Not found', http_status=status.HTTP_404_NOT_FOUND)
            if request.user.role not in ['admin', 'moderator'] and sub.course and sub.course.school_id != request.user.school_id:
                return ApiResponse.error(error='Forbidden', http_status=status.HTTP_403_FORBIDDEN)
            serializer = ContentSubmissionRelationSerializer(sub)
            return ApiResponse.success(data=serializer.data, message='Content submission retrieved successfully')
        except (ObjectDoesNotExist, ValueError):
            return ApiResponse.error(error='Not found', http_status=status.HTTP_404_NOT_FOUND)

    def patch(self, request, submission_id):
        try:
            sid = str(ULID.from_str(submission_id.upper())).lower()
            sub = ContentSubmission.objects.get(id=sid)
            if sub.is_deleted:
                return ApiResponse.error(error='Not found', http_status=status.HTTP_404_NOT_FOUND)
            if request.user.role not in ['admin', 'moderator'] and sub.course and sub.course.school_id != request.user.school_id:
                return ApiResponse.error(error='Forbidden', http_status=status.HTTP_403_FORBIDDEN)
            data = request.data.copy()
            allowed = {'status', 'course_location', 'resource_name', 'file_type', 'file_url'}
            update_data = {k: data[k] for k in allowed if k in data}
            for key, value in update_data.items():
                setattr(sub, key, value)
            sub.updated_by_id = request.user.id
            sub.save(update_fields=list(update_data.keys()) + ['updated_by_id', 'updated_at'])
            serializer = ContentSubmissionRelationSerializer(sub)
            return ApiResponse.success(data=serializer.data, message='Content submission updated successfully')
        except (ObjectDoesNotExist, ValueError):
            return ApiResponse.error(error='Not found', http_status=status.HTTP_404_NOT_FOUND)

    def delete(self, request, submission_id):
        try:
            sid = str(ULID.from_str(submission_id.upper())).lower()
            sub = ContentSubmission.objects.get(id=sid)
            if request.user.role not in ['admin', 'moderator'] and sub.course and sub.course.school_id != request.user.school_id:
                return ApiResponse.error(error='Forbidden', http_status=status.HTTP_403_FORBIDDEN)
            sub.soft_delete()
            return ApiResponse.success(message='Content submission deleted successfully')
        except (ObjectDoesNotExist, ValueError):
            return ApiResponse.error(error='Not found', http_status=status.HTTP_404_NOT_FOUND)


class TeacherActivityView(APIView):
    """List teachers with LMS activity stats (contributions, compliance)."""
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        school_id = getattr(request.user, 'school_id', None)
        if request.user.role not in ['admin', 'moderator'] and not school_id:
            return ApiResponse.success(data=[], message='Teacher activity retrieved')
        qs = Stakeholder.objects.filter(type='teacher', is_deleted=False)
        if request.user.role not in ['admin', 'moderator']:
            qs = qs.filter(school_id=school_id)
        qs = qs.select_related('user').annotate(
            content_count=Count('content_submissions', filter=Q(content_submissions__is_deleted=False)),
            approved_count=Count(
                'content_submissions',
                filter=Q(content_submissions__is_deleted=False, content_submissions__status='approved')
            ),
        )
        result = []
        for s in qs:
            display_name = ''
            if getattr(s, 'user', None):
                u = s.user
                display_name = ' '.join(filter(None, [getattr(u, 'first_name', None), getattr(u, 'last_name', None)])).strip() or s.id
            else:
                display_name = s.id
            total = s.content_count or 0
            approved = s.approved_count or 0
            compliance_rate = '100%' if total == 0 else f'{round(100 * approved / total)}%'
            result.append({
                'id': s.id,
                'fullName': display_name,
                'staffId': getattr(s, 'staff_id', None) or s.id,
                'department': getattr(s, 'department', None) or '',
                'lmsLogin': 0,
                'contentSubmissionsCount': total,
                'approvedCount': approved,
                'complianceRate': compliance_rate,
                'complianceStatus': 'On Time' if total == 0 or approved == total else 'Pending',
            })
        return ApiResponse.success(data=result, message='Teacher activity retrieved')


class TeacherActivityLogView(APIView):
    """Activity log for a single teacher (content submissions, etc.)."""
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, staff_id):
        try:
            staff_id_lower = str(ULID.from_str(staff_id.upper())).lower()
        except (ValueError, TypeError):
            return ApiResponse.error(error='Invalid staff id', http_status=status.HTTP_400_BAD_REQUEST)
        teacher = Stakeholder.objects.filter(
            id=staff_id_lower, type='teacher', is_deleted=False
        ).first()
        if not teacher:
            return ApiResponse.error(error='Teacher not found', http_status=status.HTTP_404_NOT_FOUND)
        if request.user.role not in ['admin', 'moderator']:
            if request.user.school_id and teacher.school_id != request.user.school_id:
                return ApiResponse.error(error='Forbidden', http_status=status.HTTP_403_FORBIDDEN)
        qs = ContentSubmission.objects.filter(
            submitted_by_id=staff_id_lower, is_deleted=False
        ).select_related('course').order_by('-created_at')
        if request.user.role not in ['admin', 'moderator'] and request.user.school_id:
            qs = qs.filter(course__school_id=request.user.school_id)
        result = []
        for sub in qs:
            course_title = (getattr(sub.course, 'title', None) if sub.course else None) or (sub.course_location or '').strip() or 'N/A'
            resource_display = (sub.resource_name or '').strip() or course_title or 'N/A'
            status_display = sub.status.replace('_', ' ').title() if sub.status else 'N/A'
            result.append({
                'id': sub.id,
                'loggedAction': 'Content Upload',
                'dateTime': sub.created_at.isoformat() if sub.created_at else None,
                'associatedCourseResource': resource_display,
                'status': status_display,
            })
        # Include administrative notes in activity log (merged, sorted by date desc)
        notes_qs = StaffAdministrativeNote.objects.filter(staff_id=staff_id_lower).order_by('-created_at')
        for n in notes_qs:
            result.append({
                'id': n.id,
                'loggedAction': 'Administrative Note Added',
                'dateTime': n.created_at.isoformat() if n.created_at else None,
                'associatedCourseResource': 'N/A',
                'status': (n.note or '').strip() or 'N/A',
            })
        result.sort(key=lambda x: (x['dateTime'] or ''), reverse=True)
        return ApiResponse.success(data=result, message='Activity log retrieved')


class TeacherAdministrativeNoteView(APIView):
    """Create an administrative note for a teacher (staff)."""
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, staff_id):
        try:
            staff_id_lower = str(ULID.from_str(staff_id.upper())).lower()
        except (ValueError, TypeError):
            return ApiResponse.error(error='Invalid staff id', http_status=status.HTTP_400_BAD_REQUEST)
        teacher = Stakeholder.objects.filter(
            id=staff_id_lower, type='teacher', is_deleted=False
        ).first()
        if not teacher:
            return ApiResponse.error(error='Teacher not found', http_status=status.HTTP_404_NOT_FOUND)
        if request.user.role not in ['admin', 'moderator']:
            if request.user.school_id and teacher.school_id != request.user.school_id:
                return ApiResponse.error(error='Forbidden', http_status=status.HTTP_403_FORBIDDEN)
        note_text = (request.data.get('note') or '').strip()
        if not note_text:
            return ApiResponse.error(error='Note content is required', http_status=status.HTTP_400_BAD_REQUEST)
        obj = StaffAdministrativeNote.objects.create(
            staff_id=staff_id_lower,
            note=note_text,
            created_by=request.user,
        )
        return ApiResponse.success(
            data={
                'id': obj.id,
                'loggedAction': 'Administrative Note Added',
                'dateTime': obj.created_at.isoformat() if obj.created_at else None,
                'associatedCourseResource': 'N/A',
                'status': obj.note,
            },
            message='Administrative note added',
            http_status=status.HTTP_201_CREATED,
        )
