from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from .models import Tenant


class ApiKeyAuthentication(BaseAuthentication):
    def authenticate(self, request):
        api_key = request.headers.get("X-API-Key")
        if not api_key:
            raise AuthenticationFailed("Missing X-API-Key header.")

        tenant = Tenant.objects.filter(api_key=api_key).first()
        if not tenant:
            raise AuthenticationFailed("Invalid API key.")

        return (tenant, None)

    def authenticate_header(self, request):
        return "X-API-Key"
