from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth import authenticate, login
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from api.authentication import ApiKeyAuthentication
from rest_framework_simplejwt.tokens import RefreshToken
from users.serializers import LoginSerializer, CustomUserSerializer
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

                # Generate token
                refresh = RefreshToken.for_user(user)
                data = {
                    'access_token': str(refresh.access_token),
                    'refresh_token': str(refresh),
                    'token_type': 'Bearer',
                    'user': user_serializer.data
                }

                return ApiResponse.success(
                    data=data, message='Login Successful'
                )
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
            return ApiResponse.success(
                message='Logged out successfully',
                http_status=status.HTTP_200_OK
            )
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

