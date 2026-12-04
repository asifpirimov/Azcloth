"""
Client-IP derivation behind trusted proxies (VULN-11, MVP A3.4).

Proxies APPEND to X-Forwarded-For, so behind NUM_PROXIES trusted proxies the
real client IP is the NUM_PROXIES-th entry from the RIGHT. Anything to the left
of that is client-controlled and must never be used for rate limiting or
view/click dedup.
"""

import datetime

from django.contrib.auth.hashers import make_password
from django.core.cache import cache
from django.test import RequestFactory, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import EmailVerification, User
from api.auth_views import _get_client_ip, _rate_limit_check, _rate_limit_record


def make_request(remote_addr='10.0.0.1', forwarded=None):
    req = RequestFactory().post('/fake/', {}, content_type='application/json')
    req.META['REMOTE_ADDR'] = remote_addr
    if forwarded is not None:
        req.META['HTTP_X_FORWARDED_FOR'] = forwarded
    return req


@override_settings(NUM_PROXIES=1)
class ClientIpOneProxyTests(TestCase):
    def test_single_hop_real_ip_picked(self):
        # Render's edge appended the real client IP; no client-supplied header.
        req = make_request(remote_addr='10.0.0.1', forwarded='203.0.113.5')
        self.assertEqual(_get_client_ip(req), '203.0.113.5')

    def test_spoofed_leftmost_value_is_ignored(self):
        # Client sent "X-Forwarded-For: 1.2.3.4"; the proxy appended the real IP.
        req = make_request(remote_addr='10.0.0.1', forwarded='1.2.3.4, 203.0.113.5')
        self.assertEqual(_get_client_ip(req), '203.0.113.5')

    def test_many_spoofed_values_are_ignored(self):
        req = make_request(forwarded='9.9.9.9, 8.8.8.8, 7.7.7.7, 203.0.113.5')
        self.assertEqual(_get_client_ip(req), '203.0.113.5')

    def test_whitespace_is_stripped(self):
        req = make_request(forwarded='  1.2.3.4 ,   203.0.113.5   ')
        self.assertEqual(_get_client_ip(req), '203.0.113.5')

    def test_no_header_falls_back_to_remote_addr(self):
        req = make_request(remote_addr='192.168.1.1')
        self.assertEqual(_get_client_ip(req), '192.168.1.1')

    def test_empty_header_falls_back_to_remote_addr(self):
        req = make_request(remote_addr='192.168.1.1', forwarded='')
        self.assertEqual(_get_client_ip(req), '192.168.1.1')

    def test_malformed_value_falls_back_to_remote_addr(self):
        req = make_request(remote_addr='10.0.0.1', forwarded='1.2.3.4, not-an-ip')
        self.assertEqual(_get_client_ip(req), '10.0.0.1')

    def test_empty_trusted_entry_falls_back_to_remote_addr(self):
        req = make_request(remote_addr='10.0.0.1', forwarded='1.2.3.4, ')
        self.assertEqual(_get_client_ip(req), '10.0.0.1')

    def test_ipv6_is_accepted(self):
        req = make_request(forwarded='1.2.3.4, 2001:db8::1')
        self.assertEqual(_get_client_ip(req), '2001:db8::1')


@override_settings(NUM_PROXIES=2)
class ClientIpTwoProxiesTests(TestCase):
    def test_second_from_right_picked(self):
        # client-spoof, real client (added by proxy 1), proxy 1 (added by proxy 2)
        req = make_request(forwarded='1.2.3.4, 203.0.113.5, 198.51.100.7')
        self.assertEqual(_get_client_ip(req), '203.0.113.5')

    def test_short_header_falls_back_to_remote_addr(self):
        req = make_request(remote_addr='10.0.0.1', forwarded='203.0.113.5')
        self.assertEqual(_get_client_ip(req), '10.0.0.1')


@override_settings(NUM_PROXIES=0)
class ClientIpNoProxyTests(TestCase):
    def test_header_ignored_when_no_trusted_proxies(self):
        req = make_request(remote_addr='192.0.2.10', forwarded='1.2.3.4, 203.0.113.5')
        self.assertEqual(_get_client_ip(req), '192.0.2.10')


@override_settings(NUM_PROXIES=1)
class SendRateLimitSpoofTests(TestCase):
    """Per-IP OTP send limit (20 / 10 min) must survive a rotating spoofed XFF."""

    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    def test_rotating_spoofed_xff_does_not_reset_ip_limit(self):
        real = '203.0.113.5'
        for i in range(20):
            _rate_limit_record(f'user{i}@test.com', make_request(forwarded=f'6.6.6.{i}, {real}'))
        blocked, retry_after = _rate_limit_check(
            'fresh@test.com', make_request(forwarded=f'6.6.6.250, {real}')
        )
        self.assertTrue(blocked)
        self.assertEqual(retry_after, 600)


@override_settings(NUM_PROXIES=1)
class VerifyEmailSpoofEndToEndTests(TestCase):
    """End to end: the OTP-verify limit (10 / 10 min per email+IP) cannot be
    bypassed by sending a different spoofed X-Forwarded-For on every attempt."""

    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            username='victim', email='victim@example.com', password='Str0ng-pass!x'
        )
        EmailVerification.objects.create(
            user=self.user,
            email=self.user.email,
            otp_hash=make_password('123456'),
            expires_at=timezone.now() + datetime.timedelta(minutes=10),
        )
        self.client = APIClient()

    def tearDown(self):
        cache.clear()

    def _attempt(self, spoofed_ip):
        return self.client.post(
            '/api/auth/verify-email/',
            {'email': 'victim@example.com', 'otp': '000000'},
            format='json',
            REMOTE_ADDR='10.0.0.1',
            HTTP_X_FORWARDED_FOR=f'{spoofed_ip}, 203.0.113.5',
        )

    def test_rotating_spoofed_xff_is_still_rate_limited(self):
        for i in range(10):
            resp = self._attempt(f'6.6.6.{i}')
            self.assertEqual(resp.status_code, 400, resp.content)
        resp = self._attempt('6.6.6.200')
        self.assertEqual(resp.status_code, 429, resp.content)
        self.assertIn('Retry-After', resp)
