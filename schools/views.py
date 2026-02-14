from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import SchoolBasicSerializer, SchoolRelationSerializer
from ulid import ULID
from .models import School
from api.helpers import ApiResponse
from django.contrib.auth import get_user_model

User = get_user_model()
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter


# Create your views here.
class SchoolsView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = SchoolRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        # queryset = School.objects.all()
        if self.request.user.role in ['admin', 'moderator']:
            queryset = School.objects.all()
        else:
            if self.request.user.school_id:
                queryset = School.objects.filter(id=self.request.user.school_id)
            else:
                queryset = School.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if request.user.role == 'admin':
            queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Schools Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Schools Retrieved Successfully'
        )

    def post(self, request):
        try:
            data = request.data.copy()
            serializer = SchoolBasicSerializer(data=data)
            if serializer.is_valid():
                serializer.save(
                    creator_id=request.user.id,
                )
                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='School Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating school: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class SchoolDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, school_id):
        try:
            ulid_obj = ULID.from_str(school_id.upper())
            school_id_str = str(ulid_obj).lower()  # Match ULIDField storage (lowercase)
            school = School.objects.get(id=school_id_str)
            if not school:
                return ApiResponse.error(
                    error='School Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            serializer = SchoolRelationSerializer(school)
            return ApiResponse.success(
                data=serializer.data,
                message='School Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='School Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving school: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, school_id):
        try:
            ulid_obj = ULID.from_str(school_id.upper())
            school_id_str = str(ulid_obj).lower()  # Match ULIDField storage (lowercase)
            school = School.objects.get(id=school_id_str)
            data = request.data.copy()
            serializer = SchoolBasicSerializer(school, data=data, partial=True)
            if serializer.is_valid():
                serializer.save(updated_by_id=request.user.id)
                return ApiResponse.success(
                    data=serializer.data,
                    message='School Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='School Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating school: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, school_id):
        if request.user.role != 'admin':
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(school_id.upper())
            school_id_str = str(ulid_obj).lower()  # Match ULIDField storage (lowercase)
            school = School.objects.get(id=school_id_str)
            if request.user.role == 'admin':
                school.delete()
            else:
                if school.is_deleted:
                    return ApiResponse.error(
                        error='School already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                school.soft_delete()
            return ApiResponse.success(
                message='School Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='School Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting school: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class SchoolApplicationConfigView(APIView):
    """GET/PUT application configuration for a school (term, score, timetable)."""
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def _school_id_ok(self, request, school_id):
        try:
            sid = str(ULID.from_str(school_id.upper())).lower()
        except (ValueError, TypeError):
            return None, 'Invalid school id'
        if request.user.role not in ['admin', 'moderator']:
            if getattr(request.user, 'school_id', None) != sid:
                return None, 'Forbidden'
        school = School.objects.filter(id=sid, is_deleted=False).first()
        if not school:
            return None, 'School not found'
        return school, None

    def get(self, request, school_id):
        school, err = self._school_id_ok(request, school_id)
        if err:
            status_code = status.HTTP_403_FORBIDDEN if err == 'Forbidden' else (
                status.HTTP_404_NOT_FOUND if err == 'School not found' else status.HTTP_400_BAD_REQUEST
            )
            return ApiResponse.error(error=err, http_status=status_code)
        data = {
            'term': school.term or {},
            'score': school.score or {},
            'timetable_name': school.timetable_name,
            'applicable_school_grade': school.applicable_school_grade,
            'academic_term': school.academic_term,
            'school_days': school.school_days or [],
            'no_of_periods_per_day': school.no_of_periods_per_day,
            'default_period_duration': school.default_period_duration,
            'break_periods': school.break_periods or [],
        }
        return ApiResponse.success(data=data, message='Application config retrieved')

    def put(self, request, school_id):
        school, err = self._school_id_ok(request, school_id)
        if err:
            status_code = status.HTTP_403_FORBIDDEN if err == 'Forbidden' else (
                status.HTTP_404_NOT_FOUND if err == 'School not found' else status.HTTP_400_BAD_REQUEST
            )
            return ApiResponse.error(error=err, http_status=status_code)
        payload = request.data or {}
        update_fields = []
        if 'term' in payload and payload['term'] is not None:
            school.term = payload['term']
            update_fields.append('term')
        if 'score' in payload and payload['score'] is not None:
            school.score = payload['score']
            update_fields.append('score')
        if 'timetable_name' in payload:
            school.timetable_name = payload.get('timetable_name')
            update_fields.append('timetable_name')
        if 'applicable_school_grade' in payload:
            school.applicable_school_grade = payload.get('applicable_school_grade')
            update_fields.append('applicable_school_grade')
        if 'academic_term' in payload:
            school.academic_term = payload.get('academic_term')
            update_fields.append('academic_term')
        if 'school_days' in payload:
            school.school_days = payload.get('school_days') or []
            update_fields.append('school_days')
        if 'no_of_periods_per_day' in payload:
            school.no_of_periods_per_day = payload.get('no_of_periods_per_day')
            update_fields.append('no_of_periods_per_day')
        if 'default_period_duration' in payload:
            school.default_period_duration = payload.get('default_period_duration')
            update_fields.append('default_period_duration')
        if 'break_periods' in payload:
            school.break_periods = payload.get('break_periods') or []
            update_fields.append('break_periods')
        if update_fields:
            school.updated_by_id = request.user.id
            update_fields.append('updated_at')
            school.save(update_fields=update_fields)
        data = {
            'term': school.term or {},
            'score': school.score or {},
            'timetable_name': school.timetable_name,
            'applicable_school_grade': school.applicable_school_grade,
            'academic_term': school.academic_term,
            'school_days': school.school_days or [],
            'no_of_periods_per_day': school.no_of_periods_per_day,
            'default_period_duration': school.default_period_duration,
            'break_periods': school.break_periods or [],
        }
        return ApiResponse.success(data=data, message='Application config updated')


class SchoolSettingsDashboardView(APIView):
    """GET settings dashboard: metrics + admin roster (for system settings page)."""
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def _school_id_ok(self, request, school_id):
        try:
            sid = str(ULID.from_str(school_id.upper())).lower()
        except (ValueError, TypeError):
            return None, 'Invalid school id'
        if request.user.role not in ['admin', 'moderator']:
            if getattr(request.user, 'school_id', None) != sid:
                return None, 'Forbidden'
        school = School.objects.filter(id=sid, is_deleted=False).first()
        if not school:
            return None, 'School not found'
        return school, None

    def get(self, request, school_id):
        school, err = self._school_id_ok(request, school_id)
        if err:
            status_code = status.HTTP_403_FORBIDDEN if err == 'Forbidden' else (
                status.HTTP_404_NOT_FOUND if err == 'School not found' else status.HTTP_400_BAD_REQUEST
            )
            return ApiResponse.error(error=err, http_status=status_code)
        admin_users = User.objects.filter(
            school_id=school.id,
            role__in=['admin', 'moderator'],
            is_deleted=False,
        ).order_by('-updated_at')
        count = admin_users.count()
        role_display = {
            'admin': 'Super Admin',
            'moderator': 'Moderator',
        }
        modules_display = {
            'admin': 'ALL Modules (Full Access)',
            'moderator': 'System Settings, User Management',
        }
        roster = []
        for u in admin_users:
            name = ' '.join(filter(None, [getattr(u, 'first_name', None), getattr(u, 'last_name', None)])).strip() or u.username or u.id
            perms = getattr(u, 'permissions', None) or []
            modules = modules_display.get(u.role) or (', '.join(perms) if perms else '—')
            roster.append({
                'id': u.id,
                'primaryRole': role_display.get(u.role) or (u.role or '').replace('_', ' ').title(),
                'assignedTo': name,
                'coreModulesAccessible': modules,
                'lastPermissionUpdate': u.updated_at.isoformat() if u.updated_at else None,
            })
        last_audit = school.last_security_audit_at
        data = {
            'activeAdminsCount': count,
            'lastSecurityAudit': last_audit.isoformat() if last_audit else None,
            'systemUptime': school.system_uptime_display or None,
            'adminRoster': roster,
        }
        return ApiResponse.success(data=data, message='Settings dashboard retrieved')

    def put(self, request, school_id):
        school, err = self._school_id_ok(request, school_id)
        if err:
            status_code = status.HTTP_403_FORBIDDEN if err == 'Forbidden' else (
                status.HTTP_404_NOT_FOUND if err == 'School not found' else status.HTTP_400_BAD_REQUEST
            )
            return ApiResponse.error(error=err, http_status=status_code)
        if request.user.role not in ['admin', 'moderator']:
            return ApiResponse.error(error='Forbidden', http_status=status.HTTP_403_FORBIDDEN)
        payload = request.data or {}
        update_fields = []
        if 'lastSecurityAudit' in payload:
            val = payload['lastSecurityAudit']
            if val is None or val == '':
                school.last_security_audit_at = None
            else:
                from datetime import datetime
                try:
                    school.last_security_audit_at = datetime.fromisoformat(str(val).replace('Z', '+00:00'))
                except Exception:
                    pass
            update_fields.append('last_security_audit_at')
        if 'systemUptime' in payload:
            school.system_uptime_display = (payload['systemUptime'] or '').strip() or None
            update_fields.append('system_uptime_display')
        if update_fields:
            school.updated_by_id = request.user.id
            update_fields.append('updated_at')
            school.save(update_fields=update_fields)
        last_audit = school.last_security_audit_at
        data = {
            'activeAdminsCount': User.objects.filter(school_id=school.id, role__in=['admin', 'moderator'], is_deleted=False).count(),
            'lastSecurityAudit': last_audit.isoformat() if last_audit else None,
            'systemUptime': school.system_uptime_display or None,
            'adminRoster': [],  # same as GET; could refactor to shared builder
        }
        admin_users = User.objects.filter(school_id=school.id, role__in=['admin', 'moderator'], is_deleted=False).order_by('-updated_at')
        role_display = {'admin': 'Super Admin', 'moderator': 'Moderator'}
        modules_display = {'admin': 'ALL Modules (Full Access)', 'moderator': 'System Settings, User Management'}
        for u in admin_users:
            name = ' '.join(filter(None, [getattr(u, 'first_name', None), getattr(u, 'last_name', None)])).strip() or u.username or u.id
            data['adminRoster'].append({
                'id': u.id,
                'primaryRole': role_display.get(u.role) or (u.role or '').replace('_', ' ').title(),
                'assignedTo': name,
                'coreModulesAccessible': modules_display.get(u.role) or '—',
                'lastPermissionUpdate': u.updated_at.isoformat() if u.updated_at else None,
            })
        return ApiResponse.success(data=data, message='Settings dashboard updated')


# Default module list for role templates (must match frontend edit-role)
ROLE_TEMPLATE_MODULES = [
    'Assessment & Grading',
    'System Settings',
    'CBT Management',
    'LMS Management',
    'Academic Management',
    'Staff Management',
    'Admissions and Students',
    'Finance Management',
]

# Map each module to permission strings (aligned with api.permissions.HasPermission and
# users.CustomUser.permissions). Stakeholders expose permissions via stakeholder.user.permissions
# (and user_permissions). When assigning a role template to a user/stakeholder, set
# user.permissions = template['permissions'] (the resolved list returned in GET/PUT responses).
MODULE_TO_PERMISSIONS = {
    'Assessment & Grading': {
        'read': ['view_cbt_exam', 'view_cbt_results', 'view_cbt_result'],
        'write': ['add_cbt_exam', 'edit_cbt_exam', 'delete_cbt_exam', 'add_cbt_result', 'edit_cbt_result', 'delete_cbt_result'],
    },
    'System Settings': {
        'read': ['view_user'],
        'write': ['view_all_users', 'add_user', 'edit_user', 'delete_user'],
    },
    'CBT Management': {
        'read': ['view_cbt_exam', 'view_cbt_results', 'view_cbt_result'],
        'write': ['add_cbt_exam', 'edit_cbt_exam', 'delete_cbt_exam', 'add_cbt_result', 'edit_cbt_result', 'delete_cbt_result'],
    },
    'LMS Management': {
        'read': [],  # Add course/view permissions when defined in HasPermission
        'write': [],
    },
    'Academic Management': {
        'read': [],
        'write': [],
    },
    'Staff Management': {
        'read': ['view_user'],
        'write': ['view_all_users', 'add_user', 'edit_user', 'delete_user'],
    },
    'Admissions and Students': {
        'read': [],
        'write': [],
    },
    'Finance Management': {
        'read': ['view_transaction'],
        'write': ['add_transaction', 'edit_transaction', 'delete_transaction'],
    },
}


def _resolve_template_permissions(module_permissions):
    """Build the flat list of permission strings from modulePermissions (readOnly -> read, readWrite -> read+write)."""
    result = []
    for mp in (module_permissions or []):
        if not isinstance(mp, dict):
            continue
        module_name = mp.get('module') or ''
        mapping = MODULE_TO_PERMISSIONS.get(module_name, {'read': [], 'write': []})
        read_perms = mapping.get('read') or []
        write_perms = mapping.get('write') or []
        if mp.get('readWrite'):
            result.extend(read_perms)
            result.extend(write_perms)
        elif mp.get('readOnly'):
            result.extend(read_perms)
    return list(dict.fromkeys(result))  # unique, order preserved


def _default_module_permissions():
    return [{'module': m, 'readOnly': False, 'readWrite': False, 'none': True} for m in ROLE_TEMPLATE_MODULES]


def _default_role_templates():
    return [
        {'id': 'hod', 'name': 'HOD (Head of Department)', 'description': '', 'modulePermissions': _default_module_permissions()},
        {'id': 'teacher', 'name': 'Teacher', 'description': '', 'modulePermissions': _default_module_permissions()},
        {'id': 'exam-officer', 'name': 'Exam Officer', 'description': '', 'modulePermissions': _default_module_permissions()},
        {'id': 'finance-admin', 'name': 'Finance Admin', 'description': '', 'modulePermissions': _default_module_permissions()},
        {'id': 'academic-dean', 'name': 'Academic Dean', 'description': '', 'modulePermissions': _default_module_permissions()},
        {'id': 'super-admin', 'name': 'Super Admin', 'description': '', 'modulePermissions': _default_module_permissions()},
    ]


def _school_id_ok_role_templates(request, school_id):
    try:
        sid = str(ULID.from_str(school_id.upper())).lower()
    except (ValueError, TypeError):
        return None, 'Invalid school id'
    if request.user.role not in ['admin', 'moderator']:
        if getattr(request.user, 'school_id', None) != sid:
            return None, 'Forbidden'
    school = School.objects.filter(id=sid, is_deleted=False).first()
    if not school:
        return None, 'School not found'
    return school, None


class SchoolRoleTemplateModulesView(APIView):
    """GET canonical list of module names for role-template permissions (edit-role). Single source of truth from backend."""
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, school_id):
        school, err = _school_id_ok_role_templates(request, school_id)
        if err:
            status_code = status.HTTP_403_FORBIDDEN if err == 'Forbidden' else (
                status.HTTP_404_NOT_FOUND if err == 'School not found' else status.HTTP_400_BAD_REQUEST
            )
            return ApiResponse.error(error=err, http_status=status_code)
        return ApiResponse.success(
            data={'modules': list(ROLE_TEMPLATE_MODULES)},
            message='Role template modules retrieved'
        )


class SchoolRoleTemplatesListView(APIView):
    """GET list of role templates for the school."""
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, school_id):
        school, err = _school_id_ok_role_templates(request, school_id)
        if err:
            status_code = status.HTTP_403_FORBIDDEN if err == 'Forbidden' else (
                status.HTTP_404_NOT_FOUND if err == 'School not found' else status.HTTP_400_BAD_REQUEST
            )
            return ApiResponse.error(error=err, http_status=status_code)
        templates = school.role_templates if isinstance(school.role_templates, list) and school.role_templates else None
        if not templates:
            templates = _default_role_templates()
        # Enrich each template with resolved permissions (for user.permissions / stakeholder.user)
        out = []
        for t in templates:
            if not isinstance(t, dict):
                continue
            copy = dict(t)
            copy['permissions'] = _resolve_template_permissions(copy.get('modulePermissions'))
            out.append(copy)
        return ApiResponse.success(
            data={'roleTemplates': out, 'modules': ROLE_TEMPLATE_MODULES},
            message='Role templates retrieved'
        )


class SchoolRoleTemplateDetailView(APIView):
    """GET one role template by id; PUT to save (create/update) one template."""
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, school_id, template_id):
        school, err = _school_id_ok_role_templates(request, school_id)
        if err:
            status_code = status.HTTP_403_FORBIDDEN if err == 'Forbidden' else (
                status.HTTP_404_NOT_FOUND if err == 'School not found' else status.HTTP_400_BAD_REQUEST
            )
            return ApiResponse.error(error=err, http_status=status_code)
        templates = school.role_templates if isinstance(school.role_templates, list) and school.role_templates else None
        if not templates:
            templates = _default_role_templates()
        one = next((t for t in templates if isinstance(t, dict) and t.get('id') == template_id), None)
        if not one:
            return ApiResponse.error(error='Template not found', http_status=status.HTTP_404_NOT_FOUND)
        out = dict(one)
        out['permissions'] = _resolve_template_permissions(out.get('modulePermissions'))
        return ApiResponse.success(data=out, message='Role template retrieved')

    def put(self, request, school_id, template_id):
        school, err = _school_id_ok_role_templates(request, school_id)
        if err:
            status_code = status.HTTP_403_FORBIDDEN if err == 'Forbidden' else (
                status.HTTP_404_NOT_FOUND if err == 'School not found' else status.HTTP_400_BAD_REQUEST
            )
            return ApiResponse.error(error=err, http_status=status_code)
        if request.user.role not in ['admin', 'moderator']:
            return ApiResponse.error(error='Forbidden', http_status=status.HTTP_403_FORBIDDEN)
        payload = request.data or {}
        templates = school.role_templates if isinstance(school.role_templates, list) else []
        if not templates:
            templates = _default_role_templates()
        templates = [dict(t) for t in templates if isinstance(t, dict)]
        payload_id = (payload.get('id') or template_id or '').strip()
        if not payload_id:
            return ApiResponse.error(error='Template id is required', http_status=status.HTTP_400_BAD_REQUEST)
        module_perms = payload.get('modulePermissions') or []
        if not module_perms and ROLE_TEMPLATE_MODULES:
            module_perms = _default_module_permissions()
        updated = {
            'id': payload_id,
            'name': (payload.get('name') or '').strip() or payload_id,
            'description': (payload.get('description') or '').strip(),
            'modulePermissions': module_perms,
        }
        found = False
        for i, t in enumerate(templates):
            if isinstance(t, dict) and t.get('id') == template_id:
                templates[i] = updated
                found = True
                break
        if not found:
            templates.append(updated)
        school.role_templates = templates
        school.updated_by_id = request.user.id
        school.save(update_fields=['role_templates', 'updated_at'])
        out = dict(updated)
        out['permissions'] = _resolve_template_permissions(updated.get('modulePermissions'))
        return ApiResponse.success(data=out, message='Role template saved')
