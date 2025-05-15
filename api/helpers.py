from ulid import ULID
from django.db import models
from rest_framework.response import Response
from rest_framework import status
import random
import string
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings
from django.utils.html import strip_tags
import os
from datetime import datetime


class ULIDField(models.CharField):
    def __init__(self, *args, **kwargs):
        kwargs['max_length'] = 26
        kwargs['unique'] = True
        super().__init__(*args, **kwargs)

    def pre_save(self, model_instance, add):
        if add and not getattr(model_instance, self.attname):
            value = str(ULID())
            setattr(model_instance, self.attname, value)
            return value
        else:
            return super().pre_save(model_instance, add)


class ApiResponse:
    """
    A utility class to standardize API responses.
    """
    @staticmethod
    def success(data=None, message="Successful", http_status=status.HTTP_200_OK):
        return Response({
            'status': True,
            'message': message,
            'data': data
        }, status=http_status)

    @staticmethod
    def error(error="Bad Request", http_status=status.HTTP_400_BAD_REQUEST, http_data=None):
        return Response({
            'status': False,
            'error': error,
            'data': http_data
        }, status=http_status)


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
