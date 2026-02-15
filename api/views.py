from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth import authenticate, login
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from api.authentication import ApiKeyAuthentication
from rest_framework_simplejwt.tokens import RefreshToken
from users.serializers import LoginSerializer, CustomUserSerializer, GoogleSerializer
from .helpers import ApiResponse
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from django.contrib.auth import update_session_auth_hash
from users.serializers import ChangePasswordSerializer
from rest_framework_simplejwt.exceptions import TokenError
from users.models import CustomUser
from django.core.exceptions import ObjectDoesNotExist
from rest_framework import status
from .helpers import Utils
from users.serializers import ForgotPasswordSerializer  # We'll create this next
from rest_framework.permissions import AllowAny
from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.contrib.auth import get_backends
from .utils import (
    upload_file_to_s3, upload_to_folder, get_file_url, delete_file,
    file_exists, generate_presigned_upload_url, generate_safe_filename
)

app_env = settings.APP_ENVIRONMENT
user_password = settings.USER_PASSWORD


# Create your views here.
@method_decorator(csrf_exempt, name='dispatch')
class LoginView(APIView):
    authentication_classes = [ApiKeyAuthentication]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data['email']
            password = serializer.validated_data['password']
            user = authenticate(request, email=email, password=password)

            if user:
                login(request, user)
                user_serializer = CustomUserSerializer(user)
                data = Utils.get_login_data(user, user_serializer)

                response = ApiResponse.success(
                    data=data, message='Login Successful'
                )

                Utils.set_cookies(response, user)

                return response
            return ApiResponse.error(
                error='Invalid credentials', http_status=status.HTTP_401_UNAUTHORIZED
            )
        return ApiResponse.error(http_data=serializer.errors)


class LogoutView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data.get('refresh_token')
            if not refresh_token:
                return ApiResponse.error(
                    error='Refresh token is required',
                    http_status=status.HTTP_400_BAD_REQUEST
                )

            token = RefreshToken(refresh_token)
            token.blacklist()
            response = ApiResponse.success(
                message='Logged out successfully',
                http_status=status.HTTP_200_OK
            )

            # Clear cookies if tokens are stored in cookies
            response.delete_cookie('access_token')
            response.delete_cookie('refresh_token')
            response.delete_cookie('ip_address')

            return response
        except TokenError:
            return ApiResponse.error(
                error='Invalid or expired token',
                http_status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Logout failed: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ChangePasswordView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def put(self, request):
        try:
            serializer = ChangePasswordSerializer(data=request.data)
            if serializer.is_valid():
                user = request.user
                if user.check_password(serializer.validated_data['old_password']):
                    user.set_password(serializer.validated_data['new_password'])
                    user.save()
                    # Update session to prevent logout
                    update_session_auth_hash(request, user)
                    return ApiResponse.success(
                        message='Password changed successfully',
                        http_status=status.HTTP_200_OK
                    )
                return ApiResponse.error(
                    error='Current password is incorrect',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Password change failed: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


@method_decorator(csrf_exempt, name='dispatch')
class ForgotPasswordView(APIView):
    authentication_classes = [ApiKeyAuthentication]
    permission_classes = [AllowAny]  # Add this line

    def post(self, request):
        try:
            serializer = ForgotPasswordSerializer(data=request.data)
            if not serializer.is_valid():
                return ApiResponse.error(http_data=serializer.errors)

            email = serializer.validated_data['email']
            try:
                user = CustomUser.objects.get(email=email)
            except ObjectDoesNotExist:
                return ApiResponse.error(
                    error='No user found with this email address',
                    http_status=status.HTTP_404_NOT_FOUND
                )

            # Generate and set new password
            new_password = Utils.generate_random_password()
            user.set_password(new_password)
            user.save()

            # Send password reset email
            Utils.send_password_email(user, new_password, is_reset=True)

            return ApiResponse.success(
                message='Password reset successful. Please check your email.',
                http_status=status.HTTP_200_OK
            )

        except Exception as error:
            return ApiResponse.error(
                error=f'Error resetting password: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


@method_decorator(csrf_exempt, name='dispatch')
class GoogleView(APIView):
    authentication_classes = [ApiKeyAuthentication]

    def post(self, request):
        try:
            serializer = GoogleSerializer(data=request.data)
            if not serializer.is_valid():
                return ApiResponse.error(http_data=serializer.errors, http_status=status.HTTP_422_UNPROCESSABLE_ENTITY)

            user = CustomUser.objects.filter(email=serializer.validated_data['email']).first()
            message = 'Google login successful'
            profile_image_url = serializer.validated_data.get('profile_image_url', '')
            first_name = serializer.validated_data.get('first_name')
            enable_create = serializer.validated_data.get('enable_create')
            last_name = serializer.validated_data.get('last_name', False)
            username = first_name.lower() + last_name.lower() + Utils.generate_random_characters(length=4,  digits=True)

            if not user:
                if not enable_create:
                    return ApiResponse.error(
                        error='Google user creation is disabled',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )

                ip_address = Utils.get_ip_address()

                # If user does not exist, we can create a new user
                user = CustomUser.objects.create(
                    first_name=first_name,
                    last_name=last_name,
                    email=serializer.validated_data['email'],
                    username=username,
                    profile_image_url=profile_image_url,
                    password=make_password(user_password),
                    is_active=True,
                    ip_address=ip_address if ip_address else None
                )
                message = 'Google created and login successful'
            else:
                if not user.profile_image_url and profile_image_url:
                    user.profile_image_url = profile_image_url
                    user.save()

            # Specify the backend explicitly
            backend = get_backends()[0]  # Use the first configured backend
            user.backend = f"{backend.__module__}.{backend.__class__.__name__}"
            login(request, user)
            user_serializer = CustomUserSerializer(user)

            data = Utils.get_login_data(user, user_serializer)

            response = ApiResponse.success(
                message=message,
                http_status=status.HTTP_200_OK,
                data=data
            )

            Utils.set_cookies(response, user)

            return response
        except Exception as error:
            if app_env == 'development':
                print(f"Google login error: {str(error)}")
            return ApiResponse.error(
                error=f'Google login failed: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class FileUploadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """
        Upload a file to S3 (normal upload via Django).
        """
        if "file" not in request.FILES:
            return Response({"error": "file is required"}, status=400)

        file = request.FILES["file"]
        safe_name = generate_safe_filename(file.name)

        # Upload to root folder
        stored_path = upload_file_to_s3(file, safe_name)
        file_url = get_file_url(stored_path)

        return Response({
            "status": True,
            "filename": stored_path,
            "url": file_url
        })


class FolderUploadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """
        Upload into a folder: e.g. /documents/file.png
        """
        if "file" not in request.FILES or "folder" not in request.data:
            return Response({"error": "file and folder are required"}, status=400)

        file = request.FILES["file"]
        folder = request.data["folder"]

        stored_path = upload_to_folder(folder, file, file.name)
        file_url = get_file_url(stored_path)

        return Response({
            "status": True,
            "filename": stored_path,
            "url": file_url
        })


class FileDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request):
        """
        Delete file from S3.
        """
        filename = request.data.get("filename")

        if not filename:
            return Response({"error": "filename is required"}, status=400)

        if not file_exists(filename):
            return Response({"error": "file not found"}, status=404)

        delete_file(filename)

        return Response({"status": True, "message": "file deleted"})


class PresignedUrlView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """
        Get a presigned URL so frontend can upload directly to S3.
        """
        if "filename" not in request.data:
            return Response({"error": "filename is required"}, status=400)

        filename = request.data["filename"]
        safe_name = generate_safe_filename(filename)

        presigned = generate_presigned_upload_url(safe_name)

        return Response({
            "status": True,
            "upload": presigned,
            "filename": safe_name
        })


class GradesProxyView(APIView):
    """Proxy /grades to results API for frontend compatibility."""
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from results.models import ExamResult
        from results.serializers import ExamResultSerializer
        from stakeholders.models import Stakeholder
        from api.filters import QueryFilter

        student_id = request.query_params.get('studentId')
        limit = request.query_params.get('limit')
        queryset = ExamResult.objects.all()

        if request.user.role not in ['admin', 'moderator'] and request.user.school_id:
            queryset = queryset.filter(school_id=request.user.school_id)

        if student_id:
            stakeholder = Stakeholder.objects.filter(user_id=student_id, type='student').first()
            if stakeholder:
                queryset = queryset.filter(student_id=stakeholder.id)

        queryset = QueryFilter.apply_filters(queryset, request.query_params)

        if limit:
            try:
                queryset = queryset[:int(limit)]
            except (ValueError, TypeError):
                pass

        serializer = ExamResultSerializer(queryset, many=True)
        return ApiResponse.success(
            data=serializer.data,
            message='Grades Retrieved Successfully'
        )


class AssignmentsProxyView(APIView):
    """Proxy /assignments to CBT exams for frontend compatibility."""
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from cbts.models import CbtExam
        from api.filters import QueryFilter

        student_id = request.query_params.get('studentId')
        limit = request.query_params.get('limit')
        queryset = CbtExam.objects.filter(is_deleted=False)

        if request.user.role not in ['admin', 'moderator'] and request.user.school_id:
            queryset = queryset.filter(school_id=request.user.school_id)

        if student_id:
            from stakeholders.models import Stakeholder
            stakeholder = Stakeholder.objects.filter(user_id=student_id, type='student').first()
            if stakeholder and stakeholder.school_id:
                queryset = queryset.filter(school_id=stakeholder.school_id)

        queryset = QueryFilter.apply_filters(queryset, request.query_params)
        queryset = queryset.order_by('-schedule_date', '-created_at')

        if limit:
            try:
                queryset = queryset[:int(limit)]
            except (ValueError, TypeError):
                pass

        data = []
        for exam in queryset:
            due_date = None
            if exam.schedule_date:
                due_date = exam.schedule_date.isoformat()
                if exam.schedule_time:
                    due_date = f"{due_date}T{exam.schedule_time.strftime('%H:%M:%S')}"
            data.append({
                'id': str(exam.id),
                'title': exam.title,
                'dueDate': due_date,
                'subject': exam.subject,
                'category': exam.category,
                'schedule_date': exam.schedule_date.isoformat() if exam.schedule_date else None,
                'type': exam.type,
            })
        return ApiResponse.success(
            data=data,
            message='Assignments Retrieved Successfully'
        )
