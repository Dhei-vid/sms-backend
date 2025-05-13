from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from django.conf import settings
from rest_framework import authentication


class ApiKeyAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        api_key = request.META.get('HTTP_X_API_KEY')
        if not api_key:
            raise AuthenticationFailed('No API key provided')

        if api_key != settings.API_KEY:
            raise AuthenticationFailed('Invalid API key')

        # Return None for the user since we only care about API key validation
        return None, None

    def authenticate_header(self, request):
        return 'X-API-Key'

