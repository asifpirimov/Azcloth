"""
Session-length guard (Week 1, item B2).

For this release the JWT session must match production main: a 7-day access
token, 14-day refresh token and no refresh-token rotation. The SPA has no
token-refresh logic, so a shorter access token would silently log users out
(MVP A2.1 must land before this is shortened).
"""

import datetime
from unittest.mock import patch

from django.conf import settings
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User


class SessionLifetimeSettingsTests(TestCase):
    def test_access_token_lifetime_is_seven_days(self):
        self.assertEqual(settings.SIMPLE_JWT['ACCESS_TOKEN_LIFETIME'], datetime.timedelta(days=7))
        self.assertEqual(api_settings.ACCESS_TOKEN_LIFETIME, datetime.timedelta(days=7))

    def test_refresh_token_lifetime_is_fourteen_days(self):
        self.assertEqual(settings.SIMPLE_JWT['REFRESH_TOKEN_LIFETIME'], datetime.timedelta(days=14))

    def test_refresh_rotation_disabled(self):
        self.assertFalse(settings.SIMPLE_JWT['ROTATE_REFRESH_TOKENS'])
        self.assertFalse(api_settings.ROTATE_REFRESH_TOKENS)
        self.assertFalse(api_settings.BLACKLIST_AFTER_ROTATION)


class IssuedTokenLifetimeTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            username='life_user', email='life_user@example.com', password='StrongPass123!',
            role=User.ROLE_BUYER, is_email_verified=True,
        )

    def _assert_seven_day_access(self, access):
        token = AccessToken(access)
        lifetime = datetime.timedelta(seconds=token['exp'] - token['iat'])
        self.assertEqual(lifetime, datetime.timedelta(days=7))

    def test_login_issues_seven_day_access_token(self):
        res = APIClient().post('/api/auth/login/', {
            'username': 'life_user', 'password': 'StrongPass123!',
        }, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self._assert_seven_day_access(res.json()['access'])
        # The access_token cookie is minted from the same refresh token and
        # must have the same 7-day lifetime.
        self._assert_seven_day_access(res.cookies['access_token'].value)

    @patch('api.auth_views.id_token.verify_oauth2_token')
    def test_google_login_issues_seven_day_access_token(self, mock_verify):
        mock_verify.return_value = {'email': 'life_user@example.com', 'email_verified': True}
        res = APIClient().post('/api/auth/google/', {'token': 'fake'}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self._assert_seven_day_access(res.json()['access'])

    def test_refresh_does_not_rotate_refresh_token(self):
        login = APIClient().post('/api/auth/login/', {
            'username': 'life_user', 'password': 'StrongPass123!',
        }, format='json')
        refresh = login.json()['refresh']
        res = APIClient().post('/api/auth/refresh/', {'refresh': refresh}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.assertNotIn('refresh', res.json())
        self._assert_seven_day_access(res.json()['access'])
