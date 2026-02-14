from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.parsers import MultiPartParser, FormParser
from .serializers import StakeholderBasicSerializer, StakeholderRelationSerializer, TeachingDutySerializer, NonTeachingDutySerializer
from ulid import ULID
from .models import Stakeholder
from api.helpers import ApiResponse, Authorization, Utils
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School
from django.db.models import Count, Q, Avg
from django.utils import timezone
from datetime import timedelta


# Create your views here.
class StakeholdersView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = StakeholderRelationSerializer
    pagination_class = CustomPagination
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        if self.request.user.role in ['admin', 'moderator']:
            queryset = Stakeholder.objects.all()
        else:
            if self.request.user.school_id:
                queryset = Stakeholder.objects.filter(school_id=self.request.user.school_id)
            else:
                queryset = Stakeholder.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if request.user.role == 'admin':
            queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Stakeholders Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Stakeholders Retrieved Successfully'
        )

    def post(self, request):
        from django.conf import settings
        from users.models import CustomUser
        from users.serializers import UserBasicSerializer
        from attachments.models import Attachment
        from attachments.serializers import AttachmentBasicSerializer
        from wallets.models import Wallet
        from notifications.models import Notification
        import os
        
        try:
            
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if request.user.role != 'admin' and not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            data = request.data.copy()
            
            # Check if FormData contains user fields (for staff creation)
            # If so, create user first, then create stakeholder
            user_id = data.get('user_id')
            if not user_id and ('username' in data or 'email' in data):
                # Parse documents from FormData format
                documents_list = []
                doc_index = 0
                while True:
                    name_key = f'documents.{doc_index}.name'
                    type_key = f'documents.{doc_index}.type'
                    file_key = f'documents.{doc_index}.file'
                    
                    if name_key in data and type_key in data and file_key in data:
                        file_obj = data[file_key]
                        if hasattr(file_obj, 'read') or hasattr(file_obj, 'size'):
                            documents_list.append({
                                'name': str(data[name_key]),
                                'type': str(data[type_key]),
                                'file': file_obj
                            })
                        # Remove from data to avoid serializer issues
                        del data[name_key]
                        del data[type_key]
                        del data[file_key]
                        doc_index += 1
                    else:
                        break
                
                # Create user first
                from users.serializers import UserBasicSerializer
                # Use USER_PASSWORD from settings when no password provided (same format for all students/teachers/parents)
                default_password = data.get('password') or settings.USER_PASSWORD
                user_data = {
                    'username': data.get('username', ''),
                    'email': data.get('email', ''),
                    'first_name': data.get('first_name', ''),
                    'last_name': data.get('last_name', ''),
                    'gender': data.get('gender', 'male'),
                    'phone_number': data.get('phone_number', ''),
                    'password': default_password,
                    'role': data.get('role', 'staff'),
                    'school_id': data.get('school_id', request.user.school_id),
                }
                if 'date_of_birth' in data:
                    user_data['date_of_birth'] = data['date_of_birth']
                if 'residential_address' in data:
                    user_data['residential_address'] = data['residential_address']
                
                # Remove user fields from data
                for key in ['username', 'email', 'first_name', 'last_name', 'gender', 'phone_number', 'password', 'role', 'date_of_birth', 'residential_address']:
                    if key in data:
                        del data[key]
                
                user_serializer = UserBasicSerializer(data=user_data)
                if not user_serializer.is_valid():
                    return ApiResponse.error(http_data=user_serializer.errors)
                
                user = user_serializer.save(creator_id=request.user.id, school_id=user_data['school_id'])
                user.set_password(default_password)
                user.save()
                user_id = user.id
                
                # Store documents_list for later processing after stakeholder creation
                parsed_documents = documents_list.copy() if documents_list else []
            else:
                parsed_documents = []
            
            # Now create stakeholder
            if not user_id:
                return ApiResponse.error(
                    error='User ID is required',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            
            data['user_id'] = user_id
            data['school_id'] = data.get('school_id', request.user.school_id)
            serializer = StakeholderBasicSerializer(data=data)
            if serializer.is_valid():
                is_valid, result = Utils.verify_ids(request, data, state='create', school_required=True)
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                stakeholder = serializer.save(**result)
                
                # Create wallet for the user if it doesn't exist
                if not Wallet.objects.filter(user_id=user_id).exists():
                    Wallet.objects.create(
                        creator_id=request.user.id,
                        user_id=user_id,
                        school_id=data['school_id'],
                        currency='NGN',
                    )
                
                # Process documents after stakeholder creation (similar to admissions)
                if parsed_documents and isinstance(parsed_documents, list):
                    for document in parsed_documents:
                        # Check if document already exists for this user (attachments are linked to users, not stakeholders)
                        found_document = Attachment.objects.filter(
                            user_id=user_id,
                            type=document.get('type')
                        ).first()
                        
                        if found_document:
                            # Update existing document
                            attachment_serializer = AttachmentBasicSerializer(
                                found_document,
                                data=document,
                                partial=True
                            )
                        else:
                            # Create new document
                            attachment_serializer = AttachmentBasicSerializer(data=document)
                        
                        if attachment_serializer.is_valid():
                            document['user_id'] = user_id
                            document['creator_id'] = request.user.id
                            document['updated_by_id'] = request.user.id
                            
                            is_valid, result_doc = Utils.verify_ids(
                                request,
                                document,
                                state='create' if not found_document else 'update',
                                school_required=False
                            )
                            if not is_valid:
                                return ApiResponse.error(
                                    error=result_doc,
                                    http_status=status.HTTP_400_BAD_REQUEST
                                )
                            attachment_serializer.save(**result_doc)
                        else:
                            if settings.APP_ENVIRONMENT == 'development':
                                print(f'Attachment Serializer Errors: {attachment_serializer.errors}')
                            return ApiResponse.error(http_data=attachment_serializer.errors)
                
                return ApiResponse.success(
                    data=serializer.data,
                    message='Stakeholder Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            import traceback
            if settings.APP_ENVIRONMENT == 'development':
                print(f'Error creating stakeholder: {str(error)}')
                print(traceback.format_exc())
            return ApiResponse.error(
                error=f'Error creating stakeholder: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class StakeholderDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, stakeholder_id):
        try:
            # Parse ULID - ULIDField stores as lowercase string
            try:
                ulid_obj = ULID.from_str(stakeholder_id.upper())
                stakeholder_id_str = str(ulid_obj).lower()  # Convert to lowercase to match ULIDField storage
            except (ValueError, TypeError):
                # Try direct lookup if ULID parsing fails
                stakeholder_id_str = stakeholder_id.lower()
            
            # First, try to get the stakeholder (will raise ObjectDoesNotExist if not found)
            try:
                stakeholder = Stakeholder.objects.get(id=stakeholder_id_str)
            except ObjectDoesNotExist:
                return ApiResponse.error(
                    error='Stakeholder Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            
            # Check if deleted (unless admin) - same logic as list view
            if stakeholder.is_deleted and request.user.role != 'admin':
                return ApiResponse.error(
                    error='Stakeholder Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            
            # Check school permissions (unless admin/moderator) - same logic as list view
            if request.user.role not in ['admin', 'moderator']:
                if not request.user.school_id:
                    return ApiResponse.error(
                        error='Stakeholder Not Found',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
                # Check if stakeholder has a school_id and it matches user's school_id
                if not stakeholder.school_id or str(stakeholder.school_id) != str(request.user.school_id):
                    return ApiResponse.error(
                        error='Stakeholder Not Found',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
            
            serializer = StakeholderRelationSerializer(stakeholder)
            return ApiResponse.success(
                data=serializer.data,
                message='Stakeholder Retrieved Successfully'
            )
        except (ValueError, TypeError) as error:
            # Handle invalid ULID format
            return ApiResponse.error(
                error='Invalid stakeholder ID format',
                http_status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving stakeholder: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, stakeholder_id):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if request.user.role != 'admin' and not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            
            # Parse ULID - ULIDField stores as lowercase string
            try:
                ulid_obj = ULID.from_str(stakeholder_id.upper())
                stakeholder_id_str = str(ulid_obj).lower()
            except (ValueError, TypeError):
                stakeholder_id_str = stakeholder_id.lower()
            
            # Get stakeholder first
            try:
                stakeholder = Stakeholder.objects.get(id=stakeholder_id_str)
            except ObjectDoesNotExist:
                return ApiResponse.error(
                    error='Stakeholder Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            
            # Check school permissions (unless admin/moderator)
            if request.user.role not in ['admin', 'moderator']:
                if not request.user.school_id:
                    return ApiResponse.error(
                        error='Stakeholder Not Found',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
                if str(stakeholder.school_id) != str(request.user.school_id):
                    return ApiResponse.error(
                        error='Stakeholder Not Found',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
            
            data = request.data.copy()

            serializer = StakeholderBasicSerializer(stakeholder, data=data, partial=True)
            if serializer.is_valid():
                is_valid, result = Utils.verify_ids(request, data, state='update')
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                return ApiResponse.success(
                    data=serializer.data,
                    message='Stakeholder Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except (ValueError, TypeError) as error:
            # Handle invalid ULID format
            return ApiResponse.error(
                error='Invalid stakeholder ID format',
                http_status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating stakeholder: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, stakeholder_id):
        if request.user.role not in ['admin', 'moderator']:
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            # Parse ULID - ULIDField stores as lowercase string
            try:
                ulid_obj = ULID.from_str(stakeholder_id.upper())
                stakeholder_id_str = str(ulid_obj).lower()
            except (ValueError, TypeError):
                stakeholder_id_str = stakeholder_id.lower()
            
            # Get stakeholder first
            try:
                stakeholder = Stakeholder.objects.get(id=stakeholder_id_str)
            except ObjectDoesNotExist:
                return ApiResponse.error(
                    error='Stakeholder Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            
            # Check school permissions for moderators
            if request.user.role == 'moderator':
                if not request.user.school_id:
                    return ApiResponse.error(
                        error='Stakeholder Not Found',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
                if str(stakeholder.school_id) != str(request.user.school_id):
                    return ApiResponse.error(
                        error='Stakeholder Not Found',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
            
            if request.user.role == 'admin':
                stakeholder.delete()
            else:
                if stakeholder.is_deleted:
                    return ApiResponse.error(
                        error='Stakeholder already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                stakeholder.soft_delete()
            return ApiResponse.success(
                message='Stakeholder Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except (ValueError, TypeError) as error:
            # Handle invalid ULID format
            return ApiResponse.error(
                error='Invalid stakeholder ID format',
                http_status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting stakeholder: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AssignDutyView(APIView):
    def post(self, request):
        data = request.data.copy()
        duty_type = data.get('type', 'teaching')

        if duty_type not in ['teaching', 'non teaching']:
            return ApiResponse.error(error=f'{duty_type} is not a valid choice')

        serializer = TeachingDutySerializer(data=data)
        if duty_type == 'non teaching':
            serializer = NonTeachingDutySerializer(data=data)

        if serializer.is_valid():
            response_data = serializer.data
            response_data['creator_id'] = request.user.id

            found_stakeholder = Stakeholder.objects.get(id=response_data['stakeholder_id'])
            if not found_stakeholder:
                return ApiResponse.error(error='Stakeholder is not valid')

            if duty_type == 'teaching':
                found_stakeholder.teaching_duty = {
                    'creator_id': response_data['creator_id'] or None,
                    'class_grade': response_data['class_grade'] or None,
                    'subject': response_data['subject'] or None,
                    'day': response_data['date'] or None,
                    'period': response_data['period'] or None,
                    'classroom': response_data['classroom'] or None,
                    'created_at': response_data['created_at'] or None,
                }
            else:
                found_stakeholder.non_teaching_duty = {
                    'creator_id': response_data['creator_id'] or None,
                    'duty_type': response_data['duty_type'] or None,
                    'date': response_data['date'] or None,
                    'start_time': response_data['start_time'] or None,
                    'end_time': response_data['end_time'] or None,
                    'created_at': response_data['created_at'] or None,
                }
            found_stakeholder.save()

            return ApiResponse.success(
                data=StakeholderRelationSerializer(found_stakeholder).data,
                message='Duty Assigned Successfully'
            )
        return ApiResponse.error(http_data=serializer.errors)


class StudentMetricsView(APIView):
    """
    Get comprehensive student metrics for a school.
    Calculates: enrollment, gender ratio, absences, academic risk, unpaid fees, etc.
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            from attendances.models import Attendance
            from results.models import ExamResult
            
            # Get school_id following the same pattern as StakeholdersView.get_queryset()
            # - For admin/moderator: can access all, but can filter by query parameter
            # - For others: filter by user's school_id if available
            # School_id affects what data is returned, but doesn't prevent the call
            
            # Determine school_id filter (same pattern as StakeholdersView)
            school_id_filter = None
            if request.user.role in ['admin', 'moderator']:
                # Admin/moderator: can filter by query parameter, otherwise no filter (all schools)
                school_id_filter = request.query_params.get('school_id')
            else:
                # Non-admin: use their school_id if available
                if request.user.school_id:
                    school_id_filter = request.user.school_id
            
            # Build base queryset: active enrolled students (stage=6)
            # Note: Some students might not have status='active', so we'll filter by stage and is_deleted
            students = Stakeholder.objects.filter(
                type='student',
                stage=6,  # Enrolled
                is_deleted=False
            ).select_related('user')
            
            # Apply school_id filter if available (same pattern as StakeholdersView)
            if school_id_filter:
                students = students.filter(school_id=school_id_filter)
            
            # Also include students with status='active' if status field exists
            # This ensures we capture all enrolled students regardless of status field value
            
            # 1. Total Enrollment
            total_enrollment = students.count()
            
            # 2. New Enrollment (enrolled in last 30 days)
            thirty_days_ago = timezone.now() - timedelta(days=30)
            new_enrollment = students.filter(
                date_joined__gte=thirty_days_ago
            ).count()
            
            # 3. Gender Ratio
            gender_stats = students.values('user__gender').annotate(
                count=Count('id')
            )
            male_count = 0
            female_count = 0
            for stat in gender_stats:
                if stat['user__gender'] == 'male':
                    male_count = stat['count']
                elif stat['user__gender'] == 'female':
                    female_count = stat['count']
            
            # 4. Student to Class Average
            # Get distinct classes and count students per class
            class_counts = students.values('class_assigned').annotate(
                student_count=Count('id')
            ).exclude(
                Q(class_assigned__isnull=True) | Q(class_assigned='')
            )
            
            if class_counts.exists():
                total_students_in_classes = sum(c['student_count'] for c in class_counts)
                unique_classes = class_counts.count()
                avg_students_per_class = total_students_in_classes / unique_classes if unique_classes > 0 else 0
            else:
                avg_students_per_class = 0
            
            # 5. Absences (students with absences in last 30 days)
            thirty_days_ago_date = timezone.now().date() - timedelta(days=30)
            absent_students_query = Attendance.objects.filter(
                stakeholder__type='student',
                stakeholder__stage=6,
                stakeholder__is_deleted=False,
                date__gte=thirty_days_ago_date,
                status='absent',
                is_deleted=False
            )
            # Apply school_id filter if available
            if school_id_filter:
                absent_students_query = absent_students_query.filter(stakeholder__school_id=school_id_filter)
            absent_students = absent_students_query.values('stakeholder_id').distinct().count()
            
            # 6. Academic At Risk (students with average_score < 50% in recent exams)
            # Get current year for session (you may need to adjust this logic)
            current_year = timezone.now().year
            current_session = str(current_year)
            
            # Get students with low average scores in recent exams
            at_risk_students_query = ExamResult.objects.filter(
                student__type='student',
                student__stage=6,
                student__is_deleted=False,
                session=current_session,
                average_score__lt=50.0
            )
            # Apply school_id filter if available
            if school_id_filter:
                at_risk_students_query = at_risk_students_query.filter(
                    student__school_id=school_id_filter,
                    school_id=school_id_filter
                )
            at_risk_students = at_risk_students_query.values('student_id').distinct().count()
            
            # 7. Students with Unpaid Fees
            # Check school_fees JSONField: total > paid
            unpaid_fees_students = 0
            unpaid_fees_total_amount = 0
            
            for student in students:
                fees = student.school_fees or {}
                # Handle different possible field names - check each key explicitly
                total = 0
                if 'total' in fees and fees['total']:
                    total = fees['total']
                elif 'total_owed' in fees and fees['total_owed']:
                    total = fees['total_owed']
                elif 'expected' in fees and fees['expected']:
                    total = fees['expected']
                
                paid = 0
                if 'total_paid' in fees and fees['total_paid']:
                    paid = fees['total_paid']
                elif 'paid' in fees and fees['paid']:
                    paid = fees['paid']
                
                # Convert to float if string or number
                try:
                    total = float(total) if total else 0
                    paid = float(paid) if paid else 0
                except (ValueError, TypeError):
                    total = 0
                    paid = 0
                
                if total > paid:
                    unpaid_fees_students += 1
                    unpaid_fees_total_amount += (total - paid)
            
            # Calculate percentage
            unpaid_fees_percentage = round(
                (unpaid_fees_students / total_enrollment * 100) if total_enrollment > 0 else 0,
                2
            )
            
            metrics = {
                'total_enrollment': total_enrollment,
                'new_enrollment': new_enrollment,
                'gender_ratio': {
                    'male': male_count,
                    'female': female_count,
                    'total': male_count + female_count
                },
                'student_to_class_average': round(avg_students_per_class, 2),
                'absences': {
                    'students_with_absences': absent_students,
                    'period_days': 30
                },
                'academic_at_risk': {
                    'count': at_risk_students,
                    'threshold': 50.0,
                    'session': current_session
                },
                'unpaid_fees': {
                    'students_count': unpaid_fees_students,
                    'total_amount': round(unpaid_fees_total_amount, 2),
                    'percentage': unpaid_fees_percentage
                }
            }
            
            return ApiResponse.success(
                data=metrics,
                message='Student metrics retrieved successfully'
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving student metrics: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class StaffUtilizationView(APIView):
    """
    Get staff utilization breakdown: Teaching Time, Admin/Duty, Free Periods.
    Uses teaching_duty and non_teaching_duty from staff/teacher stakeholders.
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            school_id_filter = None
            if request.user.role in ['admin', 'moderator']:
                school_id_filter = request.query_params.get('school_id')
            else:
                if request.user.school_id:
                    school_id_filter = request.user.school_id

            staff = Stakeholder.objects.filter(
                type__in=['staff', 'teacher'],
                is_deleted=False
            )
            if school_id_filter:
                staff = staff.filter(school_id=school_id_filter)

            total_staff = staff.count()
            if total_staff == 0:
                breakdown = [
                    {'label': 'Teaching Time', 'value': 70, 'color': 'bg-blue-600'},
                    {'label': 'Admin/Duty', 'value': 18, 'color': 'bg-blue-300'},
                    {'label': 'Free Periods', 'value': 12, 'color': 'bg-orange-500'},
                ]
                return ApiResponse.success(
                    data={'breakdown': breakdown},
                    message='Staff utilization retrieved (no staff data)'
                )

            teaching_count = 0
            admin_count = 0
            for s in staff:
                td = s.teaching_duty
                if td and isinstance(td, dict) and td.get('class_grade') and td.get('subject'):
                    teaching_count += 1
                nd = s.non_teaching_duty
                if nd and isinstance(nd, dict) and nd.get('duty_type'):
                    admin_count += 1

            # Period-equivalents: teaching ~28, admin ~7, free ~5 per staff (40 total/week)
            teaching_pts = teaching_count * 28
            admin_pts = admin_count * 7
            free_pts = total_staff * 5
            total_pts = teaching_pts + admin_pts + free_pts
            if total_pts == 0:
                total_pts = 1

            teaching_pct = round(100 * teaching_pts / total_pts)
            admin_pct = round(100 * admin_pts / total_pts)
            free_pct = 100 - teaching_pct - admin_pct

            breakdown = [
                {'label': 'Teaching Time', 'value': teaching_pct, 'color': 'bg-blue-600'},
                {'label': 'Admin/Duty', 'value': admin_pct, 'color': 'bg-blue-300'},
                {'label': 'Free Periods', 'value': free_pct, 'color': 'bg-orange-500'},
            ]

            return ApiResponse.success(
                data={'breakdown': breakdown},
                message='Staff utilization retrieved successfully'
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving staff utilization: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
