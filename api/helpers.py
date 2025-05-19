from ulid import ULID
from django.db import models
from rest_framework.response import Response
from rest_framework import status
import random
import string
from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings
from django.utils.html import strip_tags
import os
from datetime import datetime
from django.http import HttpResponse, JsonResponse
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.authentication import BaseAuthentication
from rest_framework_simplejwt.tokens import AccessToken
from django.contrib.auth import get_user_model
from asgiref.sync import sync_to_async
from django.db.models import Q
from rest_framework_simplejwt.settings import api_settings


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
    A utility class to standardize API responses.
    """

    @staticmethod
    def success(data=None, message="Successful", http_status=status.HTTP_200_OK, http_async=False):
        response_data = {
            'status': True,
            'message': message,
            'data': data
        }

        if http_async:
            @sync_to_async
            def create_response():
                return Response(response_data, status=http_status)

            return create_response()

        return Response(response_data, status=http_status)

    @staticmethod
    def error(error="Bad Request", http_status=status.HTTP_400_BAD_REQUEST, http_data=None, http_async=False):
        response_data = {
            'status': False,
            'error': error,
            'data': http_data
        }

        if http_async:
            @sync_to_async
            def create_response():
                return Response(response_data, status=http_status)

            return create_response()

        return Response(response_data, status=http_status)


class Utils:
    @staticmethod
    def generate_random_password(length=8):
        characters = string.ascii_letters + string.digits + string.punctuation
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
        subject = 'Password Reset' if is_reset else 'Welcome to BenionML'
        template_name = 'emails/password_reset.html' if is_reset else 'emails/welcome_password.html'

        # Render HTML email
        html_message = render_to_string(
            template_name,
            {
                'year': datetime.now().year,
                'user': user,
                'app_name': os.getenv('APP_NAME'),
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
