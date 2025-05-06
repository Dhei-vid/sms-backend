from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth import authenticate, login
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from .authentication import ApiKeyAuthentication
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import LoginSerializer, CustomUserSerializer
from django.shortcuts import get_object_or_404
from ulid import ULID
from .models import CustomUser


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
                access_token = str(refresh.access_token)

                return Response({
                    'status': True,
                    'message': 'Login Successful',
                    'data': {
                        'access_token': access_token,
                        'user': user_serializer.data
                    }
                })
            return Response(
                {
                    'status': False,
                    'error': 'Invalid credentials'
                },
                status=status.HTTP_401_UNAUTHORIZED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UsersView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        users = CustomUser.objects.all()
        serializer = CustomUserSerializer(users, many=True)
        return Response({
            'status': True,
            'message': 'Users Retrieved Successfully',
            'data': serializer.data
        }, status=status.HTTP_200_OK)


class UserDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    # def get(self, request, user_id):
    #     user = get_object_or_404(CustomUser, id=user_id)
    #     serializer = CustomUserSerializer(user)
    #     return Response({
    #         'status': True,
    #         'message': 'User Retrieved Successfully',
    #         'data': serializer.data
    #     }, status=status.HTTP_200_OK)

    def get(self, request, user_id):
        try:
            # Validate ULID string format
            print(user_id)
            ulid_obj = ULID.from_str(user_id)
            user = get_object_or_404(CustomUser, id=str(ulid_obj))
            serializer = CustomUserSerializer(user)
            return Response({
                'status': True,
                'message': 'User Retrieved Successfully',
                'data': serializer.data
            }, status=status.HTTP_200_OK)
        except ValueError:
            return Response({
                'status': False,
                'message': 'Invalid ULID format'
            }, status=status.HTTP_400_BAD_REQUEST)
