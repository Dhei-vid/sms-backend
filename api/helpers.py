from ulid import ULID
from django.db import models
import random
import string
from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings
from django.utils.html import strip_tags
import os
from datetime import datetime
from rest_framework_simplejwt.authentication import JWTAuthentication
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.settings import api_settings
from rest_framework import status
from rest_framework.response import Response
import socket
from rest_framework_simplejwt.tokens import RefreshToken

app_env = settings.APP_ENVIRONMENT

class ULIDField(models.CharField):
    def __init__(self, *args, **kwargs):
        kwargs['max_length'] = 26
        kwargs['unique'] = True
        super().__init__(*args, **kwargs)

    def pre_save(self, model_instance, add):
        if add and not getattr(model_instance, self.attname):
            value = str(ULID()).lower()
            setattr(model_instance, self.attname, value)
            return value
        else:
            return super().pre_save(model_instance, add)


class ApiResponse:
    """
    Async-compatible response handler that returns Response objects for async views
    """

    @staticmethod
    def _format_response(http_status: bool, message=None, data=None, error=None, status_code=None, pagination=None):
        """Standardized response format"""
        response = {
            'status': http_status,
            'status_code': status_code or (status.HTTP_200_OK if http_status else status.HTTP_400_BAD_REQUEST)
        }
        if message is not None:
            response['message'] = message
        if data is not None:
            response['data'] = data
        if pagination is not None:
            response['pagination'] = pagination
        if error is not None:
            response['error'] = error
        return response

    @classmethod
    async def async_success(cls, data=None, message="Successful", http_status=status.HTTP_200_OK, pagination=None):
        """For async views - returns a Response"""
        response_data = cls._format_response(
            http_status=True,
            status_code=http_status,
            message=message,
            data=data,
            pagination=pagination
        )
        return Response(response_data, status=http_status)

    @classmethod
    async def async_error(cls, error="Bad Request", http_status=status.HTTP_400_BAD_REQUEST, data=None):
        """For async views - returns a Response"""
        error_text = error
        descriptive = cls._format_validation_message(data) if data is not None else None
        if descriptive:
            error_text = descriptive
        response_data = cls._format_response(
            http_status=False,
            status_code=http_status,
            error=error_text,
            data=data,
        )
        if descriptive:
            response_data['message'] = descriptive
        return Response(response_data, status=http_status)

    @staticmethod
    def success(data=None, message="Successful", http_status=status.HTTP_200_OK, pagination=None):
        request_status = True
        response = {
            'status': request_status,
            'status_code': http_status or (status.HTTP_200_OK if status else status.HTTP_400_BAD_REQUEST)
        }
        if message is not None:
            response['message'] = message
        if data is not None:
            response['data'] = data
        if pagination is not None:
            response['pagination'] = pagination
        return Response(response, status=http_status)

    @staticmethod
    def _format_validation_message(http_data):
        """Build a single descriptive message from Django-style field errors (e.g. serializer.errors)."""
        if not isinstance(http_data, dict):
            return None
        parts = []
        for key, value in http_data.items():
            if isinstance(value, list):
                msgs = [str(m) for m in value if isinstance(m, str)]
                if msgs:
                    parts.append(f"{key}: {' '.join(msgs)}")
            elif isinstance(value, str):
                parts.append(f"{key}: {value}")
        return ' '.join(parts) if parts else None

    @staticmethod
    def error(error="Bad Request", http_status=status.HTTP_400_BAD_REQUEST, http_data=None):
        request_status = False
        response = {
            'status': request_status,
            'status_code': http_status or (status.HTTP_200_OK if status else status.HTTP_400_BAD_REQUEST)
        }
        if http_data is not None:
            response['data'] = http_data
            # So clients see a descriptive message instead of "Bad Request"
            descriptive = ApiResponse._format_validation_message(http_data)
            if descriptive:
                response['message'] = descriptive
                response['error'] = descriptive
            else:
                response['error'] = error
        elif error is not None:
            response['error'] = error
        return Response(response, status=http_status)


class Utils:
    admin_email = 'admin@example.com'

    @staticmethod
    def generate_random_password(length=8):
        characters = string.ascii_letters + string.digits + string.punctuation
        return ''.join(random.choice(characters) for _ in range(length))

    @staticmethod
    def generate_random_characters(length=8, letters=False, digits=True, punctuation=False):
        characters = ''
        if letters:
            characters += string.ascii_letters
        if digits:
            characters += string.digits
        if punctuation:
            characters += string.punctuation

        if not characters:
            raise ValueError("At least one character type must be selected")

        return ''.join(random.choice(characters) for _ in range(length))

    @staticmethod
    def send_password_email(user, password, is_reset=False):
        # subject = 'Password Reset' if is_reset else 'Welcome to Our Platform'
        # message = f"""
        # {'Your password has been reset.' if is_reset else 'Welcome! Your account has been created.'}
        #
        # Your {'new ' if is_reset else ''}password is: {password}
        #
        # Please change this password after logging in.
        # """
        #
        # return send_mail(
        #     subject,
        #     message,
        #     settings.DEFAULT_FROM_EMAIL,
        #     [user.email],
        #     fail_silently=False,
        # )
        app_name = settings.APP_NAME
        subject = 'Password Reset' if is_reset else f'Welcome to {app_name}'
        template_name = 'emails/password_reset.html' if is_reset else 'emails/welcome_password.html'

        # Render HTML email
        html_message = render_to_string(
            template_name,
            {
                'year': datetime.now().year,
                'user': user,
                'app_name': app_name,
                'temporary_password': password,
            }
        )

        # Strip HTML for plain text version
        plain_message = strip_tags(html_message)

        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=html_message
        )

    @staticmethod
    def verify_ids(request, data, state='update', school_required=False):
        from schools.models import School
        from stakeholders.models import Stakeholder
        from users.models import CustomUser
        from user_requests.models import LeavePolicy, UserRequest
        from transactions.models import Transaction

        school_id = data.get('school_id', request.user.school_id)
        driver_id = data.get('driver_id')
        user_id = data.get('user_id')
        guardian_id = data.get('guardian_id')
        primary_contact_id = data.get('primary_contact_id')
        emergency_contact_id = data.get('emergency_contact_id')
        supervisor_id = data.get('supervisor_id')
        staff_member_id = data.get('staff_member_id')
        coverage_staff_id = data.get('coverage_staff_id')
        leave_policy_id = data.get('leave_policy_id')
        leave_request_id = data.get('leave_request_id')
        invigilator_id = data.get('invigilator_id')
        teacher_id = data.get('teacher_id')
        stakeholder_id = data.get('stakeholder_id')
        head_of_department_id = data.get('head_of_department_id')
        transaction_id = data.get('transaction_id')
        subject_id = data.get('subject_id')
        lead_instructor_id = data.get('lead_instructor_id')
        course_id = data.get('course_id')
        submitted_by_id = data.get('submitted_by_id')

        if school_required and state == 'create' and not school_id:
            return False, 'School is required for creating'

        save_params = {}

        if school_id:
            found_school = School.objects.filter(id=school_id).first()
            if not found_school:
                return False, 'School does not exist'
            save_params['school_id'] = school_id

        if user_id:
            found_user = CustomUser.objects.filter(id=user_id).first()
            if not found_user:
                return False, 'User does not exist'
            save_params['user_id'] = user_id

        if driver_id:
            found_driver = Stakeholder.objects.filter(id=driver_id, type='staff').first()
            if not found_driver:
                return False, 'Driver Staff does not exist'
            save_params['driver_id'] = driver_id

        if guardian_id:
            found_guardian = Stakeholder.objects.filter(id=guardian_id).first()
            if not found_guardian:
                return False, 'Guardian does not exist'
            if found_guardian.type != 'parent':
                return False, 'Guardian must be a parent type stakeholder'
            save_params['guardian_id'] = guardian_id

        if head_of_department_id:
            found_head_of_department = Stakeholder.objects.filter(id=head_of_department_id).first()
            if not found_head_of_department:
                return False, 'Head of department does not exist'
            save_params['head_of_department_id'] = head_of_department_id

        if emergency_contact_id:
            found_emergency_contact = Stakeholder.objects.filter(id=emergency_contact_id).first()
            if not found_emergency_contact:
                return False, 'Emergency contact is not a valid user'
            save_params['emergency_contact_id'] = emergency_contact_id

        if primary_contact_id:
            found_primary_contact = Stakeholder.objects.filter(id=primary_contact_id).first()
            if not found_primary_contact:
                return False, 'Primary contact is not a valid stakeholder'
            save_params['primary_contact_id'] = primary_contact_id

        if staff_member_id:
            found_staff_member = Stakeholder.objects.filter(id=staff_member_id).first()
            if not found_staff_member:
                return False, 'Staff member is not a valid stakeholder'
            save_params['staff_member_id'] = staff_member_id

        if supervisor_id:
            found_supervisor = Stakeholder.objects.filter(id=supervisor_id).first()
            if not found_supervisor:
                return False, 'Supervisor is not a valid stakeholder'
            save_params['supervisor_id'] = supervisor_id

        if coverage_staff_id:
            found_coverage_staff = Stakeholder.objects.filter(id=coverage_staff_id).first()
            if not found_coverage_staff:
                return False, 'Coverage Staff is not a valid stakeholder'
            save_params['coverage_staff_id'] = coverage_staff_id

        if teacher_id:
            found_teacher = Stakeholder.objects.filter(id=teacher_id).first()
            if not found_teacher:
                return False, 'Teacher is not a valid stakeholder'
            save_params['teacher_id'] = teacher_id

        if stakeholder_id:
            found_stakeholder = Stakeholder.objects.filter(id=stakeholder_id).first()
            if not found_stakeholder:
                return False, 'Stakeholder is not valid'
            save_params['stakeholder_id'] = stakeholder_id

        if invigilator_id:
            found_invigilator = Stakeholder.objects.filter(id=invigilator_id).first()
            if not found_invigilator:
                return False, 'Invigilator is not a valid stakeholder'
            save_params['invigilator_id'] = invigilator_id

        if leave_policy_id:
            found_leave_policy = LeavePolicy.objects.filter(id=leave_policy_id).first()
            if not found_leave_policy:
                return False, 'Leave policy is not a valid policy'
            save_params['leave_policy_id'] = leave_policy_id

        if leave_request_id:
            found_leave_request = UserRequest.objects.filter(id=leave_request_id).first()
            if not found_leave_request:
                return False, 'Request is not a valid user request'
            save_params['leave_request_id'] = leave_request_id

        if transaction_id:
            found_transaction = Transaction.objects.filter(id=transaction_id).first()
            if not found_transaction:
                return False, 'Transaction does not exist'
            save_params['transaction_id'] = transaction_id

        if subject_id:
            from subjects.models import Subject
            found_subject = Subject.objects.filter(id=subject_id).first()
            if not found_subject:
                return False, 'Subject does not exist'
            save_params['subject_id'] = subject_id

        if lead_instructor_id:
            found_lead = Stakeholder.objects.filter(id=lead_instructor_id).first()
            if not found_lead:
                return False, 'Lead instructor is not a valid stakeholder'
            save_params['lead_instructor_id'] = lead_instructor_id

        if course_id:
            from courses.models import Course
            found_course = Course.objects.filter(id=course_id, is_deleted=False).first()
            if not found_course:
                return False, 'Course does not exist'
            save_params['course_id'] = course_id

        if submitted_by_id:
            found_submitter = Stakeholder.objects.filter(id=submitted_by_id).first()
            if not found_submitter:
                return False, 'Submitted by stakeholder does not exist'
            save_params['submitted_by_id'] = submitted_by_id

        if state == 'create':
            save_params['creator_id'] = request.user.id
        else:
            save_params['updated_by_id'] = request.user.id

        return True, save_params

    @staticmethod
    def generate_reference(text_prefix='REF'):
        return f"{text_prefix.upper()}-{datetime.now().strftime('%Y%m%d%H%M%S')}"

    @staticmethod
    def get_stakeholder_stage(value):
        stage = 'Inquires/Interest'

        match value:
            case 2:
                stage = 'Application Started'
            case 3:
                stage = 'Submitted Forms'
            case 4:
                stage = 'Under Review'
            case 5:
                stage = 'Accepted Offers'
            case 6:
                stage = 'Enrolled/Confirmed'
            case _:
                pass

        return stage

    @staticmethod
    def get_ip_address():
        hostname = socket.gethostname()
        if app_env == 'development':
            print(f'Hostname: {hostname}')
        ip = socket.gethostbyname(hostname)
        if app_env == 'development':
            print(f'IP Address: {ip}')
        return ip

    @staticmethod
    def get_login_data(user, user_serializer):
        # Generate token
        refresh = RefreshToken.for_user(user)
        data = {
            'access_token': str(refresh.access_token),
            'refresh_token': str(refresh),
            'token_type': 'Bearer',
            'user': user_serializer.data
        }
        return data

    @staticmethod
    def set_cookies(response, user):
        # Set cookies for tokens
        refresh = RefreshToken.for_user(user)
        access_token_expiry = settings.SIMPLE_JWT['ACCESS_TOKEN_LIFETIME']
        refresh_token_expiry = settings.SIMPLE_JWT['REFRESH_TOKEN_LIFETIME']
        env_prod = settings.APP_ENVIRONMENT == 'production' or settings.APP_ENVIRONMENT == 'staging'

        response.set_cookie(
            key="access_token",
            value=refresh.access_token,
            httponly=True,
            secure=env_prod,  # use True in production with HTTPS
            samesite="Lax",
            max_age=int(access_token_expiry.total_seconds())
        )

        response.set_cookie(
            key="refresh_token",
            value=refresh,
            httponly=True,
            secure=True,
            samesite="Lax",
            max_age=int(refresh_token_expiry.total_seconds())
        )

        ip_address = Utils.get_ip_address()
        response.set_cookie(
            key="ip_address",
            value=ip_address,
            httponly=False,
            secure=env_prod,  # use True in production with HTTPS
            samesite="Lax",
            max_age=int(refresh_token_expiry.total_seconds())
        )

        if ip_address:
            user.last_login_ip = ip_address

            if ip_address not in user.ip_addresses:
                user.ip_addresses.append(ip_address)

            user.save()


class AsyncJWTAuthentication(JWTAuthentication):
    def authenticate(self, request):
        header = request.META.get('HTTP_AUTHORIZATION')
        if not header:
            return None

        try:
            # Remove 'Bearer ' prefix
            raw_token = header.split(' ')[1]
            validated_token = self.get_validated_token(raw_token)

            # Get user synchronously
            user = self.get_user(validated_token)
            if user is None:
                return None

            return user, validated_token

        except Exception:
            return None

    def get_user(self, validated_token):
        """
        Synchronous user lookup
        """
        try:
            user_id = validated_token[api_settings.USER_ID_FIELD]
            user = get_user_model().objects.get(id=user_id)
            return user
        except (get_user_model().DoesNotExist, KeyError):
            return None


class Authorization:
    @staticmethod
    def subscription_verification(user, school):
        # Implement your subscription verification logic here
        # For example, check if the user's subscription is active
        is_valid = False
        if school and school.subscription:
            start_date = school.subscription.get('start_date')
            end_date = school.subscription.get('end_date')
            if start_date and end_date:
                # Determine the format of the date string and parse accordingly
                if 'T' in start_date:
                    start_date = datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%S.%f').date()
                else:
                    start_date = datetime.strptime(start_date, '%Y-%m-%d').date()

                if 'T' in end_date:
                    end_date = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%S.%f').date()
                else:
                    end_date = datetime.strptime(end_date, '%Y-%m-%d').date()

                today = datetime.now().date()
                is_valid = user.role == 'admin' or user.role == 'moderator' or (start_date <= today <= end_date)
        return is_valid
