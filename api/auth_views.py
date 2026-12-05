from rest_framework import generics
from rest_framework.parsers import JSONParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from apps.accounts.models import User
from .auth_serializers import ProfileSerializer, RegisterSerializer, UserSerializer, StoreRegisterSerializer
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from django.conf import settings

import ipaddress
import secrets
import hashlib
import logging
from html import escape as html_escape

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _mask_email(email: str) -> str:
    """Return a***@domain. Never log a full address."""
    if '@' not in email:
        return '***'
    local, domain = email.rsplit('@', 1)
    return f"{local[:1]}***@{domain}"


def _make_otp() -> str:
    """6-digit OTP using secrets module (cryptographically random)."""
    return f"{secrets.randbelow(1_000_000):06d}"


def _valid_ip(value: str):
    """Return the normalized IP string, or None if `value` is not an IP address."""
    try:
        return str(ipaddress.ip_address(value.strip()))
    except ValueError:
        return None


def _get_client_ip(request) -> str:
    """
    Derive the real client IP behind settings.NUM_PROXIES trusted proxies.

    Every proxy APPENDS the address it received the request from to
    X-Forwarded-For, so behind N trusted proxies the real client IP is the
    N-th entry from the RIGHT. Entries further left are client-controlled
    (anyone can send their own X-Forwarded-For) and are never used.

    Falls back to REMOTE_ADDR when NUM_PROXIES is 0, when the header has fewer
    than N entries, or when the chosen entry is not a valid IP address.

    Used for rate limiting and view/click dedup only, never for authentication.
    """
    remote_addr = _valid_ip(request.META.get('REMOTE_ADDR') or '') or '0.0.0.0'

    num_proxies = max(0, int(getattr(settings, 'NUM_PROXIES', 1)))
    if num_proxies == 0:
        return remote_addr

    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR') or ''
    if not x_forwarded_for.strip():
        return remote_addr

    entries = x_forwarded_for.split(',')
    if len(entries) < num_proxies:
        return remote_addr

    return _valid_ip(entries[-num_proxies]) or remote_addr


def _rate_limit_check(email: str, request) -> tuple:
    """
    Returns (blocked: bool, retry_after_seconds: int).

    Per-email: 60-second cooldown after any successful send (primary control).
    Per-IP: max 20 sends per 10-minute window (secondary, generous limit).
    Email keys are normalized (strip + lowercase) before hashing.
    No PII is stored in cache keys.

    Uses Django's default in-process LocMemCache. On multi-worker deployments
    each worker has its own cache; this is acceptable at current traffic levels.
    """
    from django.core.cache import cache

    email_norm = email.strip().lower()
    email_key = 'otp_cd_' + hashlib.sha256(email_norm.encode()).hexdigest()[:20]
    ip = _get_client_ip(request)
    ip_key = 'otp_ip_' + hashlib.sha256(ip.encode()).hexdigest()[:20]

    if cache.get(email_key):
        return True, 60  # conservative static value; actual TTL may be shorter

    ip_count = cache.get(ip_key, 0)
    if ip_count >= 20:
        return True, 600

    return False, 0


def _rate_limit_record(email: str, request) -> None:
    """Record a successful send against both rate-limit keys."""
    from django.core.cache import cache
    email_norm = email.strip().lower()
    email_key = 'otp_cd_' + hashlib.sha256(email_norm.encode()).hexdigest()[:20]
    ip = _get_client_ip(request)
    ip_key = 'otp_ip_' + hashlib.sha256(ip.encode()).hexdigest()[:20]

    cache.set(email_key, 1, timeout=60)
    ip_count = cache.get(ip_key, 0)
    cache.set(ip_key, ip_count + 1, timeout=600)


def _verify_rate_limit_check(email: str, request, prefix: str = 'otp_ver') -> tuple:
    """Block repeated OTP verification attempts (10 attempts per 10 min per email+IP)."""
    from django.core.cache import cache

    email_norm = (email or '').strip().lower()
    ip = _get_client_ip(request)
    key = f"{prefix}_" + hashlib.sha256(f"{email_norm}:{ip}".encode()).hexdigest()[:24]
    attempts = cache.get(key, 0)
    if attempts >= 10:
        return True, 600
    return False, 0


def _verify_rate_limit_record(email: str, request, prefix: str = 'otp_ver') -> None:
    from django.core.cache import cache

    email_norm = (email or '').strip().lower()
    ip = _get_client_ip(request)
    key = f"{prefix}_" + hashlib.sha256(f"{email_norm}:{ip}".encode()).hexdigest()[:24]
    attempts = cache.get(key, 0)
    cache.set(key, attempts + 1, timeout=600)


def _send_otp_email(user_username: str, user_email: str, otp: str, subject: str, intro_line: str = None) -> None:
    """
    Send OTP email via Anymail/Resend (HTTPS, port 443).
    Raises AnymailError or requests.Timeout on failure.
    All interpolated values are HTML-escaped.
    """
    from django.core.mail import EmailMultiAlternatives

    safe_username = html_escape(user_username)
    safe_otp = html_escape(otp)
    prompt_text = intro_line or 'Sizin e-poçt təsdiqləmə kodunuz:'
    safe_prompt = html_escape(prompt_text)

    text_body = (
        f"Salam {user_username},\n\n"
        f"{prompt_text} {otp}\n\n"
        "Bu kod 10 dəqiqə ərzində etibarlıdır.\n\n"
        "Əgər bu sorğunu siz göndərməmişsinizsə, bu e-poçtu nəzərə almayın.\n\n"
        "AzCloth\nhttps://www.azcloth.store"
    )

    html_body = (
        '<div style="font-family:sans-serif;max-width:480px;margin:0 auto;padding:24px;">'
        f'<h1 style="font-size:18px;color:#111;">Salam {safe_username},</h1>'
        f'<p style="color:#444;">{safe_prompt}</p>'
        f'<div style="font-size:36px;font-weight:bold;letter-spacing:8px;color:#f97316;'
        f'background:#fff7ed;border-radius:8px;padding:16px;text-align:center;'
        f'margin:16px 0;">{safe_otp}</div>'
        '<p style="color:#555;">Bu kod <strong>10 d&#601;qiq&#601;</strong> &#601;rzind&#601; etibarlıdır.</p>'
        '<p style="color:#999;font-size:12px;">'
        'Bu sorğunu siz g&#246;nd&#601;rm&#601;mişsinizsə, bu e-poçtu n&#601;z&#601;r&#601; almayın.'
        '</p>'
        '<hr style="border:none;border-top:1px solid #eee;margin:24px 0;">'
        '<p style="color:#999;font-size:12px;">'
        'AzCloth &mdash; <a href="https://www.azcloth.store">azcloth.store</a>'
        '</p>'
        '</div>'
    )

    msg = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user_email],
    )
    msg.attach_alternative(html_body, 'text/html')
    msg.send()  # raises on failure — caller handles


# ---------------------------------------------------------------------------
# Cookie helpers
# ---------------------------------------------------------------------------

def set_auth_cookies(response, refresh):
    access_token = str(refresh.access_token)
    refresh_token = str(refresh)

    response.set_cookie(
        key=settings.SIMPLE_JWT.get('AUTH_COOKIE', 'access_token'),
        value=access_token,
        expires=settings.SIMPLE_JWT.get('ACCESS_TOKEN_LIFETIME'),
        secure=settings.SIMPLE_JWT.get('AUTH_COOKIE_SECURE', False),
        httponly=settings.SIMPLE_JWT.get('AUTH_COOKIE_HTTP_ONLY', True),
        samesite=settings.SIMPLE_JWT.get('AUTH_COOKIE_SAMESITE', 'Lax'),
        path='/',
    )
    response.set_cookie(
        key=settings.SIMPLE_JWT.get('AUTH_COOKIE_REFRESH', 'refresh_token'),
        value=refresh_token,
        expires=settings.SIMPLE_JWT.get('REFRESH_TOKEN_LIFETIME'),
        secure=settings.SIMPLE_JWT.get('AUTH_COOKIE_SECURE', False),
        httponly=settings.SIMPLE_JWT.get('AUTH_COOKIE_HTTP_ONLY', True),
        samesite=settings.SIMPLE_JWT.get('AUTH_COOKIE_SAMESITE', 'Lax'),
        path='/',
    )
    return response

# ---------------------------------------------------------------------------
# Auth views
# ---------------------------------------------------------------------------


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        if not self.user.is_email_verified:
            from rest_framework.exceptions import AuthenticationFailed
            raise AuthenticationFailed('Email hesabınızı təsdiqləyin.')
        data['user'] = UserSerializer(self.user).data
        return data


# Login-CSRF hardening: endpoints that SET auth cookies accept JSON bodies only.
# A cross-site HTML form can only send form-encoded/multipart bodies (-> 415),
# and a cross-site JSON fetch needs a CORS preflight, which the allow-list
# rejects. The SPA already sends JSON. See docs/security/B1_CSRF_SECURITY_REVIEW.md (F1).
COOKIE_SETTING_PARSERS = [JSONParser]


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer
    parser_classes = COOKIE_SETTING_PARSERS

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            refresh_token = response.data.get('refresh')
            if refresh_token:
                from rest_framework_simplejwt.tokens import RefreshToken
                refresh = RefreshToken(refresh_token)
                set_auth_cookies(response, refresh)
        return response


class LogoutView(APIView):
    permission_classes = (AllowAny,)
    authentication_classes = []

    def post(self, request):
        response = Response({'message': 'Çıxış edildi.'})
        samesite = settings.SIMPLE_JWT.get('AUTH_COOKIE_SAMESITE', 'Lax')
        response.delete_cookie(
            settings.SIMPLE_JWT.get('AUTH_COOKIE', 'access_token'),
            path='/',
            samesite=samesite,
        )
        response.delete_cookie(
            settings.SIMPLE_JWT.get('AUTH_COOKIE_REFRESH', 'refresh_token'),
            path='/',
            samesite=samesite,
        )
        return response


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = (AllowAny,)
    # Anonymous by design (never reads request.user): skip authentication so a
    # stale/valid access_token cookie cannot trigger the cookie-auth CSRF check.
    authentication_classes = []
    serializer_class = RegisterSerializer

    def create(self, request, *args, **kwargs):
        # Rate-limit check before creating anything.
        email = request.data.get('email', '')
        blocked, retry_after = _rate_limit_check(email, request)
        if blocked:
            resp = Response(
                {'error': f'Çox tez-tez cəhd edirsiniz. {retry_after} saniyə sonra yenidən cəhd edin.'},
                status=429,
            )
            resp['Retry-After'] = str(retry_after)
            return resp

        response = super().create(request, *args, **kwargs)
        user = User.objects.get(username=response.data['username'])

        otp = _make_otp()

        # Attempt send BEFORE writing EmailVerification.
        # On failure: delete the user so they can re-register cleanly; invitation is untouched.
        try:
            _send_otp_email(
                user_username=user.username,
                user_email=user.email,
                otp=otp,
                subject='AzCloth - E-poçt Təsdiqləmə Kodu',
            )
        except Exception as exc:
            logger.error('OTP email send failed for %s: %s', _mask_email(user.email), exc)
            user.delete()
            return Response(
                {'error': 'E-poçt göndərilmədi. Zəhmət olmasa bir az sonra yenidən cəhd edin.'},
                status=503,
            )

        # Send succeeded — persist verification record and record rate limit.
        from django.utils import timezone
        import datetime
        from django.contrib.auth.hashers import make_password
        from apps.accounts.models import EmailVerification

        EmailVerification.objects.create(
            user=user,
            email=user.email,
            otp_hash=make_password(otp),
            expires_at=timezone.now() + datetime.timedelta(minutes=10)
        )
        _rate_limit_record(user.email, request)

        return Response({
            'message': 'Qeydiyyat uğurla tamamlandı. Zəhmət olmasa emailinizə göndərilən kodu daxil edərək hesabınızı təsdiqləyin.',
            'email': user.email
        }, status=201)

from django.contrib.auth.hashers import check_password, make_password
from django.db import transaction
from apps.stores.applications import promote_verified_seller


class VerifyEmailView(APIView):
    permission_classes = (AllowAny,)
    # Anonymous by design (never reads request.user): skip authentication so a
    # stale/valid access_token cookie cannot trigger the cookie-auth CSRF check.
    authentication_classes = []
    parser_classes = COOKIE_SETTING_PARSERS  # sets auth cookies: JSON only (login-CSRF)

    def post(self, request):
        email = (request.data.get('email') or '').strip().lower()
        otp = str(request.data.get('otp') or '').strip()

        if not email or not otp:
            return Response({'error': 'Email və OTP tələb olunur.'}, status=400)

        blocked, retry_after = _verify_rate_limit_check(email, request, prefix='otp_ver')
        if blocked:
            resp = Response(
                {'error': f'Çox sayda yanlış cəhd. {retry_after} saniyə sonra yenidən cəhd edin.'},
                status=429,
            )
            resp['Retry-After'] = str(retry_after)
            return resp

        from apps.accounts.models import EmailVerification
        verification = EmailVerification.objects.filter(email__iexact=email).order_by('-created_at').first()

        if not verification or not verification.is_valid():
            _verify_rate_limit_record(email, request, prefix='otp_ver')
            return Response({'error': 'OTP kodu etibarsızdır və ya vaxtı bitib.'}, status=400)

        if not check_password(otp, verification.otp_hash):
            verification.attempts += 1
            verification.save(update_fields=['attempts'])
            _verify_rate_limit_record(email, request, prefix='otp_ver')
            return Response({'error': 'OTP kodu səhvdir.'}, status=400)

        user = verification.user
        if user:
            if not user.is_active:
                return Response({'error': 'Hesab aktiv deyil.'}, status=403)

            verification.is_verified = True
            verification.save(update_fields=['is_verified'])

            user.is_email_verified = True
            user.save(update_fields=['is_email_verified'])

            if user.role == User.ROLE_SELLER:
                # OTP never activates a store: it only submits the application
                # for admin review (conditional update keeps re-verification idempotent).
                promote_verified_seller(user)

            refresh = RefreshToken.for_user(user)
            response = Response({
                'message': 'Email təsdiqləndi.',
                'user': UserSerializer(user).data,
                'access': str(refresh.access_token),
                'refresh': str(refresh),
            })
            return set_auth_cookies(response, refresh)

        verification.is_verified = True
        verification.save(update_fields=['is_verified'])
        return Response({'message': 'Email təsdiqləndi, lakin istifadəçi tapılmadı.'})


class ResendOTPView(APIView):
    permission_classes = (AllowAny,)
    # Anonymous by design (never reads request.user): skip authentication so a
    # stale/valid access_token cookie cannot trigger the cookie-auth CSRF check.
    authentication_classes = []

    def post(self, request):
        email = (request.data.get('email') or '').strip().lower()
        if not email:
            return Response({'error': 'Email tələb olunur.'}, status=400)

        # Rate-limit check
        blocked, retry_after = _rate_limit_check(email, request)
        if blocked:
            resp = Response(
                {'error': f'Çox tez-tez cəhd edirsiniz. {retry_after} saniyə sonra yenidən cəhd edin.'},
                status=429,
            )
            resp['Retry-After'] = str(retry_after)
            return resp

        user = User.objects.filter(email__iexact=email).first()
        if not user:
            return Response({'error': 'İstifadəçi tapılmadı.'}, status=404)

        if user.is_email_verified:
            return Response({'error': 'Bu email artıq təsdiqlənib.'}, status=400)

        otp = _make_otp()

        # Attempt send BEFORE writing the new EmailVerification row.
        try:
            _send_otp_email(
                user_username=user.username,
                user_email=user.email,
                otp=otp,
                subject='AzCloth - Yeni E-poçt Təsdiqləmə Kodu',
            )
        except Exception as exc:
            logger.error('Resend OTP email failed for %s: %s', _mask_email(user.email), exc)
            return Response(
                {'error': 'E-poçt göndərilmədi. Zəhmət olmasa bir az sonra yenidən cəhd edin.'},
                status=503,
            )

        # Send succeeded — persist and record rate limit.
        from django.utils import timezone
        import datetime
        from apps.accounts.models import EmailVerification

        EmailVerification.objects.create(
            user=user,
            email=user.email,
            otp_hash=make_password(otp),
            expires_at=timezone.now() + datetime.timedelta(minutes=10)
        )
        _rate_limit_record(user.email, request)

        return Response({'message': 'Yeni OTP kodu emailinizə göndərildi.'})

from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from rest_framework.views import APIView


class GoogleLoginView(APIView):
    permission_classes = (AllowAny,)
    # Anonymous by design (never reads request.user): skip authentication so a
    # stale/valid access_token cookie cannot trigger the cookie-auth CSRF check.
    authentication_classes = []
    parser_classes = COOKIE_SETTING_PARSERS  # sets auth cookies: JSON only (login-CSRF)

    def post(self, request, *args, **kwargs):
        token = request.data.get('token')
        if not token:
            return Response({'error': 'Token is required'}, status=400)

        try:
            CLIENT_ID = settings.GOOGLE_CLIENT_ID
            idinfo = id_token.verify_oauth2_token(token, google_requests.Request(), audience=CLIENT_ID)
            if idinfo.get('email_verified') is not True:
                return Response({'error': 'Google hesabının emaili təsdiqlənməyib.'}, status=400)

            email = (idinfo.get('email') or '').strip().lower()
            if not email:
                return Response({'error': 'Google hesabından email alınmadı.'}, status=400)

            user = User.objects.filter(email__iexact=email).first()
            if user:
                if not user.is_active:
                    return Response({'error': 'Bu hesab deaktiv edilib.'}, status=403)
                if not user.is_email_verified:
                    # Pre-hijack protection: an unverified local account may have
                    # been registered by someone else with this email. Google has
                    # now proven ownership, so drop any password set before the
                    # owner verified the address.
                    user.set_unusable_password()
                    user.is_email_verified = True
                    user.save(update_fields=['password', 'is_email_verified'])
                if user.role == User.ROLE_SELLER:
                    # Google proved the email: submit a waiting store application.
                    promote_verified_seller(user)
            else:
                base_username = email.split('@')[0] or 'user'
                username = base_username
                counter = 1
                while User.objects.filter(username=username).exists():
                    username = f"{base_username}{counter}"
                    counter += 1

                user = User.objects.create_user(
                    username=username,
                    email=email,
                    role=User.ROLE_BUYER,
                    is_email_verified=True
                )

            refresh = RefreshToken.for_user(user)
            response = Response({
                'user': UserSerializer(user).data,
                'access': str(refresh.access_token),
                'refresh': str(refresh),
            })
            return set_auth_cookies(response, refresh)

        except ValueError:
            return Response({'error': 'Invalid token'}, status=400)


from apps.stores.models import Store


class StoreRegisterView(generics.CreateAPIView):
    """Public store application: creates the seller User and a PENDING_EMAIL Store."""

    permission_classes = (AllowAny,)
    # Anonymous by design (never reads request.user): skip authentication so a
    # stale/valid access_token cookie cannot trigger the cookie-auth CSRF check.
    authentication_classes = []
    serializer_class = StoreRegisterSerializer

    def create(self, request, *args, **kwargs):
        from collections.abc import Mapping
        from django.db import transaction
        from rest_framework.exceptions import ValidationError as DRFValidationError
        from apps.stores.applications import clean_application_fields, unique_store_slug

        if not isinstance(request.data, Mapping):
            return Response({'error': 'Sorğu məlumatları yanlış formatdadır.'}, status=400)

        # Rate-limit check
        email = request.data.get('email', '')
        if not isinstance(email, str):
            raise DRFValidationError({'email': ['Düzgün e-poçt ünvanı daxil edin.']})
        blocked, retry_after = _rate_limit_check(email, request)
        if blocked:
            resp = Response(
                {'error': f'Çox tez-tez cəhd edirsiniz. {retry_after} saniyə sonra yenidən cəhd edin.'},
                status=429,
            )
            resp['Retry-After'] = str(retry_after)
            return resp

        # Validate user and store fields together so the form can show every error at once.
        serializer = self.get_serializer(data=request.data)
        errors = {}
        if not serializer.is_valid():
            errors.update(serializer.errors)
        store_fields = {}
        try:
            store_fields = clean_application_fields(request.data)
        except DRFValidationError as exc:
            errors.update(exc.detail)
        if errors:
            raise DRFValidationError(errors)

        with transaction.atomic():
            user = serializer.save()

            from django.utils import timezone
            Store.objects.create(
                owner=user,
                slug=unique_store_slug(store_fields['name']),
                status=Store.STATUS_PENDING_EMAIL,
                terms_accepted_at=timezone.now(),
                **store_fields,
            )

            otp = _make_otp()

            # Attempt send BEFORE committing transaction; roll back cleanly on failure.
            try:
                _send_otp_email(
                    user_username=user.username,
                    user_email=user.email,
                    otp=otp,
                    subject='AzCloth - Mağaza E-poçt Təsdiqləmə Kodu',
                )
            except Exception as exc:
                logger.error('Store OTP email send failed for %s: %s', _mask_email(user.email), exc)
                transaction.set_rollback(True)
                return Response(
                    {'error': 'E-poçt göndərilmədi. Zəhmət olmasa bir az sonra yenidən cəhd edin.'},
                    status=503,
                )

            import datetime
            from apps.accounts.models import EmailVerification

            EmailVerification.objects.create(
                user=user,
                email=user.email,
                otp_hash=make_password(otp),
                expires_at=timezone.now() + datetime.timedelta(minutes=10)
            )
            _rate_limit_record(user.email, request)

        return Response({
            'message': 'Qeydiyyat uğurla tamamlandı. Zəhmət olmasa emailinizə göndərilən kodu daxil edərək hesabınızı təsdiqləyin.',
            'email': user.email
        }, status=201)

from rest_framework.permissions import IsAuthenticated

class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(ProfileSerializer(request.user).data)

    def patch(self, request):
        from django.core.validators import validate_email
        from django.core.exceptions import ValidationError as DjangoValidationError
        from django.contrib.auth.password_validation import validate_password
        from rest_framework.exceptions import ValidationError as DRFValidationError
        from .validators import AZ_CONTACT_PHONE_ERROR, validate_az_phone

        user = request.user
        data = request.data

        # Validate the support phone before touching the user, so an invalid
        # number saves nothing (not even other fields sent alongside it).
        support_phone = None
        if 'support_phone' in data:
            raw_phone = data['support_phone']
            if raw_phone is not None and not isinstance(raw_phone, str):
                return Response({'error': AZ_CONTACT_PHONE_ERROR}, status=400)
            try:
                support_phone = validate_az_phone(raw_phone, allow_blank=True, message=AZ_CONTACT_PHONE_ERROR)
            except DRFValidationError:
                return Response({'error': AZ_CONTACT_PHONE_ERROR}, status=400)

        # Update basic fields
        if 'first_name' in data:
            user.first_name = data['first_name']
        if 'last_name' in data:
            user.last_name = data['last_name']
        if 'email' in data:
            new_email = (data['email'] or '').strip().lower()
            try:
                validate_email(new_email)
            except DjangoValidationError:
                return Response({'error': 'Düzgün email ünvanı daxil edin.'}, status=400)
            if User.objects.filter(email__iexact=new_email).exclude(pk=user.pk).exists():
                return Response({'error': 'Bu email ünvanı artıq istifadə olunur.'}, status=400)
            user.email = new_email

        # Update password if provided
        new_password = (data.get('new_password') or '').strip()
        if new_password:
            old_password = data.get('old_password', '')
            if not user.check_password(old_password):
                return Response({'error': 'Köhnə şifrə yanlışdır.'}, status=400)
            try:
                validate_password(new_password, user=user)
            except DjangoValidationError as exc:
                return Response({'error': ' '.join(exc.messages)}, status=400)
            user.set_password(new_password)

        if support_phone is not None:
            user.support_phone = support_phone

        user.save()
        return Response(ProfileSerializer(user).data)


class PasswordResetRequestView(APIView):
    permission_classes = (AllowAny,)
    authentication_classes = []

    def post(self, request):
        from django.core.validators import validate_email
        from django.core.exceptions import ValidationError as DjangoValidationError
        from django.utils import timezone
        import datetime
        from apps.accounts.models import EmailVerification

        email = (request.data.get('email') or '').strip().lower()
        if not email:
            return Response({'error': 'Email tələb olunur.'}, status=400)

        try:
            validate_email(email)
        except DjangoValidationError:
            return Response({'error': 'Düzgün email ünvanı daxil edin.'}, status=400)

        blocked, retry_after = _rate_limit_check(email, request)
        if blocked:
            resp = Response(
                {'error': f'Çox tez-tez cəhd edirsiniz. {retry_after} saniyə sonra yenidən cəhd edin.'},
                status=429,
            )
            resp['Retry-After'] = str(retry_after)
            return resp

        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user:
            otp = _make_otp()
            try:
                _send_otp_email(
                    user_username=user.username,
                    user_email=user.email,
                    otp=otp,
                    subject='AzCloth - Şifrə Sıfırlama Kodu',
                    intro_line='Şifrənizi sıfırlamaq üçün təsdiqləmə kodunuz:',
                )
            except Exception as exc:
                logger.error('Password reset email failed for %s: %s', _mask_email(user.email), exc)
                return Response(
                    {'error': 'E-poçt göndərilmədi. Zəhmət olmasa bir az sonra yenidən cəhd edin.'},
                    status=503,
                )

            EmailVerification.objects.create(
                user=user,
                email=user.email,
                otp_hash=make_password(f"pwreset:{otp}"),
                expires_at=timezone.now() + datetime.timedelta(minutes=10),
            )
            _rate_limit_record(user.email, request)

        return Response({
            'message': 'Əgər bu email sistemdə mövcuddursa, şifrə sıfırlama kodu göndərildi.'
        })


class PasswordResetConfirmView(APIView):
    permission_classes = (AllowAny,)
    authentication_classes = []

    def post(self, request):
        from django.core.exceptions import ValidationError as DjangoValidationError
        from django.contrib.auth.password_validation import validate_password
        from apps.accounts.models import EmailVerification

        email = (request.data.get('email') or '').strip().lower()
        otp = str(request.data.get('otp') or '').strip()
        new_password = (request.data.get('new_password') or '').strip()

        if not email or not otp or not new_password:
            return Response({'error': 'Email, OTP kodu və yeni şifrə tələb olunur.'}, status=400)

        blocked, retry_after = _verify_rate_limit_check(email, request, prefix='pwreset_ver')
        if blocked:
            resp = Response(
                {'error': f'Çox sayda yanlış cəhd. {retry_after} saniyə sonra yenidən cəhd edin.'},
                status=429,
            )
            resp['Retry-After'] = str(retry_after)
            return resp

        verification = EmailVerification.objects.filter(email__iexact=email).order_by('-created_at').first()
        if not verification or not verification.is_valid() or not verification.user:
            _verify_rate_limit_record(email, request, prefix='pwreset_ver')
            return Response({'error': 'OTP kodu etibarsızdır və ya vaxtı bitib.'}, status=400)

        if not check_password(f"pwreset:{otp}", verification.otp_hash):
            verification.attempts += 1
            verification.save(update_fields=['attempts'])
            _verify_rate_limit_record(email, request, prefix='pwreset_ver')
            return Response({'error': 'OTP kodu səhvdir.'}, status=400)

        user = verification.user
        if not user or not user.is_active:
            return Response({'error': 'Hesab aktiv deyil.'}, status=403)

        try:
            validate_password(new_password, user=user)
        except DjangoValidationError as exc:
            return Response({'error': ' '.join(exc.messages)}, status=400)

        verification.is_verified = True
        verification.save(update_fields=['is_verified'])

        user.set_password(new_password)
        if not user.is_email_verified:
            user.is_email_verified = True
            user.save(update_fields=['password', 'is_email_verified'])
        else:
            user.save(update_fields=['password'])
        if user.role == User.ROLE_SELLER:
            # The reset OTP proved the email: submit a waiting store application.
            promote_verified_seller(user)

        return Response({'message': 'Şifrəniz uğurla yeniləndi.'})
