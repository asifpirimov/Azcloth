"""
Regression tests for the cookie-auth CSRF defect (Week 1, item B1).

The SPA sends every fetch with ``credentials: 'include'`` and has no CSRF token.
When a logged-in user's ``access_token`` cookie travelled with a request to an
anonymous-by-design endpoint that the SPA calls without an Authorization header,
CookieJWTAuthentication enforced CSRF and the request failed with
403 "CSRF Failed: CSRF cookie not set".

These tests prove that:
  (a) the anonymous endpoints no longer return 403 when a valid cookie is present;
  (b) an identity-dependent state-changing endpoint is still CSRF-protected for
      cookie-only requests;
  (c) the same endpoint works with a Bearer header;
  (d) anonymous behaviour is unchanged;
  (e) tracking counters really increment for a cookie-carrying buyer.

All tests run against Django's isolated SQLite test database.
"""

import uuid
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import User
from apps.products.models import Product
from apps.stores.models import Store, StoreInvitation

from .test_security_and_api import BaseAzClothMixin, make_image_file


class CookieCsrfFixtureMixin(BaseAzClothMixin):
    def setUp(self):
        cache.clear()
        self.seller = self.create_user('cc_seller', 'cc_seller@example.com', role=User.ROLE_SELLER)
        self.store = Store.objects.create(
            owner=self.seller, name='Cookie Store', slug='cookie-store', status=Store.STATUS_ACTIVE,
        )
        self.product = Product.objects.create(
            store=self.store,
            name='Cookie Shirt',
            slug='cookie-shirt',
            main_image=make_image_file('cookie.png'),
            status=Product.STATUS_PUBLISHED,
        )
        self.buyer = self.create_user('cc_buyer', 'cc_buyer@example.com', role=User.ROLE_BUYER)
        self.buyer_token = str(RefreshToken.for_user(self.buyer).access_token)

    def tearDown(self):
        cache.clear()

    def cookie_client(self, token=None):
        """Browser-like client: valid access_token cookie, no header, no CSRF token."""
        client = APIClient(enforce_csrf_checks=True)
        client.cookies['access_token'] = token or self.buyer_token
        return client

    def anon_client(self):
        return APIClient(enforce_csrf_checks=True)


class AnonymousEndpointsWithAuthCookieTests(CookieCsrfFixtureMixin, TestCase):
    """(a) Each fixed endpoint no longer returns 403 when a valid cookie is present."""

    def test_track_view_with_cookie_not_403(self):
        res = self.cookie_client().post(f'/api/products/{self.product.slug}/track_view/')
        self.assertEqual(res.status_code, 200, res.content)

    def test_track_whatsapp_with_cookie_not_403(self):
        res = self.cookie_client().post(f'/api/products/{self.product.slug}/track_whatsapp/')
        self.assertEqual(res.status_code, 200, res.content)

    @patch('api.auth_views._send_otp_email')
    def test_register_with_cookie_not_403(self, mock_send):
        res = self.cookie_client().post('/api/auth/register/', {
            'username': 'cc_newbuyer',
            'email': 'cc_newbuyer@example.com',
            'password': 'SecurePass123!',
        }, format='json')
        self.assertEqual(res.status_code, 201, res.content)
        self.assertTrue(mock_send.called)

    @patch('api.auth_views._send_otp_email')
    def test_verify_email_with_cookie_not_403(self, mock_send):
        client = self.cookie_client()
        reg = client.post('/api/auth/register/', {
            'username': 'cc_verify',
            'email': 'cc_verify@example.com',
            'password': 'SecurePass123!',
        }, format='json')
        self.assertEqual(reg.status_code, 201, reg.content)
        otp = mock_send.call_args.kwargs['otp']

        wrong = client.post('/api/auth/verify-email/', {
            'email': 'cc_verify@example.com', 'otp': '000000' if otp != '000000' else '111111',
        }, format='json')
        self.assertEqual(wrong.status_code, 400, wrong.content)

        ok = client.post('/api/auth/verify-email/', {
            'email': 'cc_verify@example.com', 'otp': otp,
        }, format='json')
        self.assertEqual(ok.status_code, 200, ok.content)
        self.assertTrue(User.objects.get(email='cc_verify@example.com').is_email_verified)

    @patch('api.auth_views._send_otp_email')
    def test_resend_otp_with_cookie_not_403(self, mock_send):
        self.create_user('cc_unverified', 'cc_unverified@example.com', verified=False)
        res = self.cookie_client().post(
            '/api/auth/resend-otp/', {'email': 'cc_unverified@example.com'}, format='json',
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.assertTrue(mock_send.called)

    @patch('api.auth_views.id_token.verify_oauth2_token')
    def test_google_login_with_cookie_not_403(self, mock_verify):
        mock_verify.return_value = {'email': 'cc_google@example.com', 'email_verified': True}
        res = self.cookie_client().post('/api/auth/google/', {'token': 'fake'}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.assertIn('access', res.json())

    @patch('api.auth_views._send_otp_email')
    def test_store_register_with_cookie_not_403(self, mock_send):
        store = Store.objects.create(name='Invited Shop', slug='cc-invited-shop', status=Store.STATUS_INVITED)
        inv = StoreInvitation.objects.create(store=store, token=str(uuid.uuid4()), is_revoked=False)
        res = self.cookie_client().post('/api/auth/store-register/', {
            'token': inv.token,
            'username': 'cc_shopowner',
            'email': 'cc_shopowner@example.com',
            'password': 'StrongPassword123!',
        }, format='json')
        self.assertEqual(res.status_code, 201, res.content)
        store.refresh_from_db()
        self.assertEqual(store.owner.email, 'cc_shopowner@example.com')

    @patch('api.auth_views._send_otp_email')
    def test_password_reset_request_and_confirm_with_cookie_not_403(self, mock_send):
        client = self.cookie_client()
        req = client.post('/api/auth/password-reset/request/', {'email': self.buyer.email}, format='json')
        self.assertEqual(req.status_code, 200, req.content)
        otp = mock_send.call_args.kwargs['otp']
        conf = client.post('/api/auth/password-reset/confirm/', {
            'email': self.buyer.email, 'otp': otp, 'new_password': 'BrandNewPass123!',
        }, format='json')
        self.assertEqual(conf.status_code, 200, conf.content)

    def test_logout_with_cookie_not_403_and_clears_cookies(self):
        res = self.cookie_client().post('/api/auth/logout/')
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.cookies['access_token'].value, '')
        self.assertEqual(res.cookies['refresh_token'].value, '')

    def test_login_with_cookie_not_403(self):
        res = self.cookie_client().post('/api/auth/login/', {
            'username': self.buyer.username, 'password': 'StrongPass123!',
        }, format='json')
        self.assertEqual(res.status_code, 200, res.content)


class ProtectedEndpointStillCsrfProtectedTests(CookieCsrfFixtureMixin, TestCase):
    """(b)/(c) Identity-dependent writes keep CSRF protection for cookie-only auth."""

    def review_url(self):
        return f'/api/products/{self.product.slug}/reviews/'

    def test_review_create_cookie_only_without_csrf_rejected(self):
        res = self.cookie_client().post(self.review_url(), {'rating': 5, 'comment': 'csrf?'}, format='json')
        self.assertEqual(res.status_code, 403)
        self.assertIn('CSRF', res.json().get('detail', ''))
        self.assertFalse(self.product.reviews.exists())

    def test_profile_patch_cookie_only_without_csrf_rejected(self):
        res = self.cookie_client().patch('/api/auth/profile/', {'first_name': 'Hacked'}, format='json')
        self.assertEqual(res.status_code, 403)
        self.buyer.refresh_from_db()
        self.assertNotEqual(self.buyer.first_name, 'Hacked')

    def test_seller_store_patch_cookie_only_without_csrf_rejected(self):
        seller_token = str(RefreshToken.for_user(self.seller).access_token)
        res = self.cookie_client(seller_token).patch('/api/seller/store/', {'description': 'x'}, format='json')
        self.assertEqual(res.status_code, 403)

    def test_review_create_with_bearer_header_succeeds(self):
        client = APIClient(enforce_csrf_checks=True)
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.buyer_token}')
        res = client.post(self.review_url(), {'rating': 5, 'comment': 'Great shirt'}, format='json')
        self.assertEqual(res.status_code, 201, res.content)
        self.assertTrue(self.product.reviews.filter(user=self.buyer).exists())


class AnonymousBehaviourUnchangedTests(CookieCsrfFixtureMixin, TestCase):
    """(d) Requests without any cookie behave as before."""

    def test_anonymous_tracking_succeeds(self):
        client = self.anon_client()
        self.assertEqual(client.post(f'/api/products/{self.product.slug}/track_view/').status_code, 200)
        self.assertEqual(client.post(f'/api/products/{self.product.slug}/track_whatsapp/').status_code, 200)

    def test_anonymous_tracking_unknown_product_404(self):
        res = self.anon_client().post('/api/products/does-not-exist/track_view/')
        self.assertEqual(res.status_code, 404)

    def test_anonymous_review_create_rejected_unauthenticated(self):
        res = self.anon_client().post(f'/api/products/{self.product.slug}/reviews/', {'rating': 5}, format='json')
        self.assertIn(res.status_code, (401, 403))
        self.assertNotIn('CSRF', str(res.content))
        self.assertFalse(self.product.reviews.exists())

    def test_anonymous_profile_rejected(self):
        res = self.anon_client().patch('/api/auth/profile/', {'first_name': 'x'}, format='json')
        self.assertIn(res.status_code, (401, 403))

    def test_anonymous_register_validation_error_is_400(self):
        res = self.anon_client().post('/api/auth/register/', {'username': ''}, format='json')
        self.assertEqual(res.status_code, 400)

    def test_anonymous_verify_email_missing_fields_400(self):
        res = self.anon_client().post('/api/auth/verify-email/', {}, format='json')
        self.assertEqual(res.status_code, 400)


class TrackingCountersWithCookieTests(CookieCsrfFixtureMixin, TestCase):
    """(e) Counters actually increment for a cookie-carrying logged-in buyer."""

    def test_view_counter_increments_for_cookie_buyer(self):
        before = Product.objects.get(pk=self.product.pk).views_count
        res = self.cookie_client().post(f'/api/products/{self.product.slug}/track_view/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(Product.objects.get(pk=self.product.pk).views_count, before + 1)

    def test_whatsapp_counter_increments_for_cookie_buyer(self):
        before = Product.objects.get(pk=self.product.pk).whatsapp_clicks
        res = self.cookie_client().post(f'/api/products/{self.product.slug}/track_whatsapp/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(Product.objects.get(pk=self.product.pk).whatsapp_clicks, before + 1)

    def test_stale_cookie_does_not_block_tracking(self):
        client = self.cookie_client('expired.or.invalid.jwt')
        before = Product.objects.get(pk=self.product.pk).views_count
        res = client.post(f'/api/products/{self.product.slug}/track_view/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(Product.objects.get(pk=self.product.pk).views_count, before + 1)
