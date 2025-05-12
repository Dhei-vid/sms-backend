from ulid import ULID
from django.db import models
from rest_framework.response import Response
from rest_framework import status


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
