from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework.authentication import CSRFCheck
from rest_framework import exceptions
from django.conf import settings


def _enforce_csrf(request):
    """Enforce Django CSRF validation for cookie-authenticated unsafe requests."""
    check = CSRFCheck(lambda req: None)
    check.process_request(request)
    reason = check.process_view(request, None, (), {})
    if reason:
        raise exceptions.PermissionDenied(f'CSRF Failed: {reason}')


class CookieJWTAuthentication(JWTAuthentication):
    def authenticate(self, request):
        # Check header first (stateless Bearer auth does not use cookies)
        header = self.get_header(request)
        if header is not None:
            raw_token = self.get_raw_token(header)
            if raw_token:
                return super().authenticate(request)

        # If no header, check cookies and enforce CSRF on unsafe methods.
        # Stale/expired cookies are ignored so AllowAny endpoints still succeed;
        # protected views reject anonymous requests with 401/403.
        raw_token = request.COOKIES.get(settings.SIMPLE_JWT.get('AUTH_COOKIE', 'access_token'))
        if raw_token is not None:
            try:
                validated_token = self.get_validated_token(raw_token)
                user = self.get_user(validated_token)
            except (InvalidToken, TokenError, exceptions.AuthenticationFailed):
                return None

            if request.method not in ('GET', 'HEAD', 'OPTIONS', 'TRACE'):
                _enforce_csrf(request)
            return user, validated_token

        return None
