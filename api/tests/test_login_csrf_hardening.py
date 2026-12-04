"""Login-CSRF hardening (security review F1, docs/security/B1_CSRF_SECURITY_REVIEW.md).

The endpoints that SET auth cookies (password login, Google login, email
verification) must only accept JSON bodies. A cross-site HTML form can only
send form-encoded or multipart bodies, so it must get 415 and no cookie; a
cross-site fetch with Content-Type: application/json needs a CORS preflight,
which the CORS allow-list rejects. The SPA already sends JSON to all three.
"""
import datetime
import uuid
from unittest.mock import patch

from django.contrib.auth.hashers import make_password
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import EmailVerification, User

EVIL = {'HTTP_ORIGIN': 'https://evil.example', 'HTTP_REFERER': 'https://evil.example/x'}
PASSWORD = 'StrongPass123!'


class LoginEndpointsRejectFormBodiesTests(TestCase):
    def setUp(self):
        cache.clear()
        sfx = uuid.uuid4().hex[:6]
        self.user = User.objects.create_user(
            username=f'u_{sfx}', email=f'u_{sfx}@example.com', password=PASSWORD,
            role=User.ROLE_BUYER, is_email_verified=True)
        self.unverified = User.objects.create_user(
            username=f'n_{sfx}', email=f'n_{sfx}@example.com', password=PASSWORD,
            role=User.ROLE_BUYER, is_email_verified=False)
        EmailVerification.objects.create(
            user=self.unverified, email=self.unverified.email, otp_hash=make_password('123456'),
            expires_at=timezone.now() + datetime.timedelta(minutes=10))
        self.client = APIClient(enforce_csrf_checks=True)

    def assert_rejected_without_cookie(self, res):
        self.assertEqual(res.status_code, 415)
        self.assertFalse(res.cookies.get('access_token') and res.cookies['access_token'].value)

    def google_ok(self):
        return patch('api.auth_views.id_token.verify_oauth2_token',
                     return_value={'email': self.user.email, 'email_verified': True})

    # --- cross-site form bodies are refused, no session cookie is set ---
    def test_password_login_rejects_form_encoded_body(self):
        res = self.client.post('/api/auth/login/', {'username': self.user.username, 'password': PASSWORD},
                               format='multipart', **EVIL)
        self.assert_rejected_without_cookie(res)

    def test_password_login_rejects_urlencoded_body(self):
        body = f'username={self.user.username}&password={PASSWORD}'
        res = self.client.post('/api/auth/login/', body, content_type='application/x-www-form-urlencoded', **EVIL)
        self.assert_rejected_without_cookie(res)

    def test_verify_email_rejects_form_encoded_body(self):
        res = self.client.post('/api/auth/verify-email/', {'email': self.unverified.email, 'otp': '123456'},
                               format='multipart', **EVIL)
        self.assert_rejected_without_cookie(res)
        self.unverified.refresh_from_db()
        self.assertFalse(self.unverified.is_email_verified)

    def test_google_login_rejects_form_encoded_body(self):
        with self.google_ok():
            res = self.client.post('/api/auth/google/', {'token': 'x'}, format='multipart', **EVIL)
        self.assert_rejected_without_cookie(res)

    # --- the SPA's JSON requests keep working and still set the cookie ---
    def test_password_login_accepts_json(self):
        res = self.client.post('/api/auth/login/', {'username': self.user.username, 'password': PASSWORD},
                               format='json')
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.cookies['access_token'].value)

    def test_verify_email_accepts_json(self):
        res = self.client.post('/api/auth/verify-email/', {'email': self.unverified.email, 'otp': '123456'},
                               format='json')
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.cookies['access_token'].value)

    def test_google_login_accepts_json(self):
        with self.google_ok():
            res = self.client.post('/api/auth/google/', {'token': 'x'}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.cookies['access_token'].value)
