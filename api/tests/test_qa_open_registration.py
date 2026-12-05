"""Independent qa-security tests for open store registration (feat/open-store-registration).

Written by the qa-security agent, independently of the engineering tests. These tests
never modify implementation code. A test that documents a confirmed defect is marked
``@unittest.expectedFailure`` with a comment naming the defect (see
docs/QA_OPEN_REGISTRATION_2026-12-05.md).
"""

import io
import json
import unittest
from unittest.mock import patch

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.common.models import AuditLog
from apps.products.models import Category, Product, ProductVariant
from apps.stores.models import Store, StoreApplication, StoreInvitation

from .test_store_status_authorization import auth_client, make_image_file, make_user

REGISTER = '/api/auth/store-register/'
VERIFY = '/api/auth/verify-email/'
RESEND = '/api/auth/resend-otp/'
LOGIN = '/api/auth/login/'
GOOGLE = '/api/auth/google/'
PROFILE = '/api/auth/profile/'
PW_REQ = '/api/auth/password-reset/request/'
PW_CONFIRM = '/api/auth/password-reset/confirm/'
SELLER_STORE = '/api/seller/store/'
RESUBMIT = '/api/seller/store/resubmit/'
SELLER_PRODUCTS = '/api/seller/products/'
APPS = '/api/admin/applications/'
DASHBOARD = '/api/admin/dashboard/'
PASSWORD = 'QaStrongPass#2026'
MARKER = 'QA-INTERNAL-NOTE-7f3c9a'


def reg_payload(**over):
    data = {
        'username': 'qa_applicant',
        'email': 'qa_applicant@example.com',
        'password': PASSWORD,
        'first_name': 'Leyla',
        'last_name': 'Əliyeva',
        'terms_accepted': True,
        'name': 'Leyla Butik',
        'whatsapp_number': '+994 55 765 43 21',
        'store_type': 'ONLINE',
    }
    data.update(over)
    return data


def physical(**over):
    base = dict(store_type='PHYSICAL', city='Bakı', district='Yasamal', address='Şərifzadə 10')
    base.update(over)
    return reg_payload(**base)


def results(res):
    data = res.json()
    return data['results'] if isinstance(data, dict) and 'results' in data else data


def make_xlsx():
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(['Name', 'Category', 'Size', 'Stock', 'Price'])
    ws.append(['QA Köynək', 'Geyim', 'M', 3, 25])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return SimpleUploadedFile(
        'qa.xlsx', buf.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )


class QABase(TestCase):
    def setUp(self):
        cache.clear()
        self.anon = APIClient()
        self.admin = make_user('qa_admin', User.ROLE_ADMIN)
        self.admin_c = auth_client(self.admin)

    def tearDown(self):
        cache.clear()

    # -- helpers -------------------------------------------------------------
    def register(self, client=None, **over):
        """Register through the public API; return (response, otp-or-None)."""
        client = client or self.anon
        with patch('api.auth_views._send_otp_email') as send:
            res = client.post(REGISTER, reg_payload(**over), format='json')
        otp = send.call_args.kwargs['otp'] if send.called else None
        return res, otp

    def register_and_verify(self, **over):
        res, otp = self.register(**over)
        self.assertEqual(res.status_code, 201, res.content)
        email = res.json()['email']
        cache.clear()
        res = self.anon.post(VERIFY, {'email': email, 'otp': otp}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        user = User.objects.get(email=email)
        return user, Store.objects.get(owner=user)

    def pending_store(self, username='qa_pending', **over):
        user, store = self.register_and_verify(
            username=username, email=f'{username}@example.com', **over,
        )
        return user, store, auth_client(user)

    def decide(self, store, **body):
        return self.admin_c.post(f'{APPS}{store.pk}/decision/', body, format='json')

    def status_of(self, store):
        return Store.objects.values_list('status', flat=True).get(pk=store.pk)


# ===========================================================================
# 1. Registration: functional + input validation + error handling
# ===========================================================================
class RegistrationQATests(QABase):
    def test_no_token_needed_and_privileged_fields_ignored(self):
        res, _ = self.register(
            token='anything', status='ACTIVE', role='ADMIN', is_staff=True, is_superuser=True,
            admin_note='self-note', owner=self.admin.pk, slug='hijack', is_email_verified=True,
            terms_accepted_at='2000-01-01T00:00:00Z',
        )
        self.assertEqual(res.status_code, 201, res.content)
        user = User.objects.get(username='qa_applicant')
        self.assertEqual(user.role, User.ROLE_SELLER)
        self.assertFalse(user.is_staff or user.is_superuser or user.is_email_verified)
        store = Store.objects.get(owner=user)
        self.assertEqual(store.status, Store.STATUS_PENDING_EMAIL)
        self.assertEqual(store.admin_note, '')
        self.assertEqual(store.slug, 'leyla-butik')
        self.assertNotEqual(store.terms_accepted_at.year, 2000)
        self.assertFalse(StoreApplication.objects.exists())

    def test_legacy_invitation_token_cannot_claim_invited_store(self):
        invited = Store.objects.create(name='Legacy Invite', slug='legacy-invite', status=Store.STATUS_INVITED)
        inv = StoreInvitation.objects.create(store=invited, token='legacy-token-qa')
        res, _ = self.register(token=inv.token)
        self.assertEqual(res.status_code, 201, res.content)
        invited.refresh_from_db()
        self.assertIsNone(invited.owner)
        self.assertEqual(invited.status, Store.STATUS_INVITED)
        self.assertEqual(Store.objects.filter(owner__username='qa_applicant').count(), 1)

    def test_terms_must_be_explicitly_true(self):
        for bad in (False, 'false', 0, '0', '', None, 'yes-please', [], {}):
            with self.subTest(terms=bad):
                cache.clear()
                res, _ = self.register(terms_accepted=bad)
                self.assertEqual(res.status_code, 400, res.content)
                self.assertIn('terms_accepted', res.json())
        body = reg_payload()
        body.pop('terms_accepted')
        with patch('api.auth_views._send_otp_email'):
            res = self.anon.post(REGISTER, body, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertFalse(User.objects.filter(username='qa_applicant').exists())

    def test_required_fields_missing_each(self):
        for key in ('username', 'email', 'password', 'first_name', 'last_name', 'name',
                    'whatsapp_number', 'store_type'):
            with self.subTest(missing=key):
                cache.clear()
                body = reg_payload()
                body.pop(key)
                with patch('api.auth_views._send_otp_email'):
                    res = self.anon.post(REGISTER, body, format='json')
                self.assertEqual(res.status_code, 400, res.content)
                self.assertIn(key, res.json())
        self.assertEqual(User.objects.filter(role=User.ROLE_SELLER).count(), 0)
        self.assertEqual(Store.objects.count(), 0)

    def test_whitespace_only_values_rejected(self):
        for key in ('name', 'whatsapp_number', 'first_name', 'last_name'):
            with self.subTest(field=key):
                cache.clear()
                res, _ = self.register(**{key: '   \t '})
                self.assertEqual(res.status_code, 400, res.content)
        for key in ('city', 'district', 'address'):
            with self.subTest(physical_field=key):
                cache.clear()
                with patch('api.auth_views._send_otp_email'):
                    res = self.anon.post(REGISTER, physical(**{key: '   '}), format='json')
                self.assertEqual(res.status_code, 400, res.content)
                self.assertIn(key, res.json())
        self.assertEqual(Store.objects.count(), 0)

    def test_online_store_address_is_discarded(self):
        res, _ = self.register(city='Bakı', district='Nəsimi', address='Gizli ünvan 5')
        self.assertEqual(res.status_code, 201, res.content)
        store = Store.objects.get(owner__username='qa_applicant')
        self.assertEqual((store.city, store.district, store.address), ('', '', ''))

    def test_store_type_strict_values(self):
        for bad in ('online', 'Physical', 'HYBRID', ' ', ['ONLINE'], {'t': 'ONLINE'}, 1):
            with self.subTest(store_type=bad):
                cache.clear()
                res, _ = self.register(store_type=bad)
                self.assertEqual(res.status_code, 400, res.content)
                self.assertIn('store_type', res.json())

    def test_length_limits(self):
        cases = {
            'name': 256, 'city': 101, 'district': 101,
        }
        for key, n in cases.items():
            with self.subTest(field=key):
                cache.clear()
                with patch('api.auth_views._send_otp_email'):
                    res = self.anon.post(REGISTER, physical(**{key: 'ə' * n}), format='json')
                self.assertEqual(res.status_code, 400, res.content)
                self.assertIn(key, res.json())
        cache.clear()
        with patch('api.auth_views._send_otp_email'):
            res = self.anon.post(REGISTER, physical(name='ə' * 255, city='ş' * 100, district='ç' * 100),
                                 format='json')
        self.assertEqual(res.status_code, 201, res.content)
        store = Store.objects.get(owner__username='qa_applicant')
        self.assertLessEqual(len(store.slug), 255)

    def test_unicode_and_emoji_names_get_valid_unique_slugs(self):
        res, _ = self.register(name='👗👠✨')
        self.assertEqual(res.status_code, 201, res.content)
        cache.clear()
        res, _ = self.register(username='qa_two', email='qa_two@example.com', name='👗👠✨')
        self.assertEqual(res.status_code, 201, res.content)
        slugs = sorted(Store.objects.values_list('slug', flat=True))
        self.assertEqual(len(set(slugs)), 2)
        for slug in slugs:
            self.assertRegex(slug, r'^[-a-zA-Z0-9_]+$')
        cache.clear()
        res, _ = self.register(username='qa_three', email='qa_three@example.com', name='Şəki Çəkmə Ğ')
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(Store.objects.get(owner__username='qa_three').name, 'Şəki Çəkmə Ğ')

    def test_dangerous_url_schemes_rejected(self):
        bad_values = [
            'javascript:alert(1)', 'JaVaScRiPt:alert(1)', '  javascript:alert(document.cookie)',
            'data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==', 'vbscript:msgbox(1)',
            'file:///etc/passwd', 'ftp://example.com/x', 'mailto:a@b.az', 'javascript://%0aalert(1)',
            'http://', 'https://', 'not a url at all', 'http://exa mple.com',
        ]
        for key in ('instagram_url', 'tiktok_url', 'other_url'):
            for value in bad_values:
                with self.subTest(field=key, value=value):
                    cache.clear()
                    res, _ = self.register(**{key: value})
                    self.assertEqual(res.status_code, 400, res.content)
                    self.assertIn(key, res.json())
        self.assertEqual(Store.objects.count(), 0)

    def test_scheme_less_urls_normalised_to_https(self):
        res, _ = self.register(
            instagram_url='instagram.com/leyla.butik', tiktok_url='//www.tiktok.com/@leyla',
            other_url='  leyla.az/shop  ',
        )
        self.assertEqual(res.status_code, 201, res.content)
        store = Store.objects.get(owner__username='qa_applicant')
        self.assertEqual(store.instagram_url, 'https://instagram.com/leyla.butik')
        self.assertEqual(store.tiktok_url, 'https://www.tiktok.com/@leyla')
        self.assertEqual(store.other_url, 'https://leyla.az/shop')

    def test_social_links_optional(self):
        res, _ = self.register(instagram_url='', tiktok_url=None, other_url='   ')
        self.assertEqual(res.status_code, 201, res.content)
        store = Store.objects.get(owner__username='qa_applicant')
        self.assertEqual((store.instagram_url, store.tiktok_url, store.other_url), ('', '', ''))

    def test_very_long_url_rejected_not_truncated(self):
        long_url = 'https://instagram.com/' + 'a' * 300
        res, _ = self.register(instagram_url=long_url)
        self.assertEqual(res.status_code, 400, res.content)
        # 200 raw chars without scheme become 208 with https:// and must not pass.
        cache.clear()
        res, _ = self.register(other_url='leyla.az/' + 'b' * 191)
        self.assertEqual(res.status_code, 400, res.content)
        self.assertEqual(Store.objects.count(), 0)

    def test_duplicate_email_case_insensitive_and_username(self):
        res, _ = self.register()
        self.assertEqual(res.status_code, 201)
        cache.clear()
        res, _ = self.register(username='qa_other', email='QA_Applicant@Example.COM')
        self.assertEqual(res.status_code, 400)
        self.assertIn('email', res.json())
        cache.clear()
        res, _ = self.register(email='fresh@example.com')  # same username
        self.assertEqual(res.status_code, 400)
        self.assertIn('username', res.json())
        self.assertEqual(Store.objects.count(), 1)
        self.assertEqual(User.objects.filter(role=User.ROLE_SELLER).count(), 1)

    def test_same_store_name_gets_distinct_slug(self):
        Store.objects.create(name='Leyla Butik', slug='leyla-butik', status=Store.STATUS_ACTIVE)
        res, _ = self.register()
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(Store.objects.get(owner__username='qa_applicant').slug, 'leyla-butik-1')

    def test_email_send_failure_rolls_back_everything(self):
        with patch('api.auth_views._send_otp_email', side_effect=RuntimeError('smtp down')):
            res = self.anon.post(REGISTER, reg_payload(), format='json')
        self.assertEqual(res.status_code, 503)
        self.assertFalse(User.objects.filter(username='qa_applicant').exists())
        self.assertEqual(Store.objects.count(), 0)
        # Not rate-limited by a failed send: a retry works.
        res, _ = self.register()
        self.assertEqual(res.status_code, 201, res.content)

    def test_malformed_json_returns_400(self):
        res = self.anon.post(REGISTER, data='{"username": "x", ', content_type='application/json')
        self.assertEqual(res.status_code, 400)

    def test_wrong_types_never_500(self):
        for over in ({'name': ['a', 'b']}, {'whatsapp_number': 994501234567}, {'first_name': {'x': 1}},
                     {'password': 12345678}, {'city': None, 'store_type': 'PHYSICAL'},
                     {'instagram_url': ['https://instagram.com/x']}):
            with self.subTest(over=over):
                cache.clear()
                res, _ = self.register(**over)
                self.assertLess(res.status_code, 500, res.content)

    # DEFECT D1: a non-string "email" reaches _rate_limit_check(email.strip()) before
    # validation -> AttributeError -> HTTP 500 on the now-public endpoint.
    @unittest.expectedFailure
    def test_non_string_email_is_400_not_500(self):
        for bad in (12345, ['a@b.az'], {'e': 1}, True):
            with self.subTest(email=bad):
                cache.clear()
                res, _ = self.register(email=bad)
                self.assertEqual(res.status_code, 400, res.content)

    # DEFECT D1 (same root cause): a JSON array body makes request.data a list ->
    # request.data.get raises AttributeError -> HTTP 500.
    @unittest.expectedFailure
    def test_json_array_body_is_400_not_500(self):
        res = self.anon.post(REGISTER, data=json.dumps([reg_payload()]), content_type='application/json')
        self.assertEqual(res.status_code, 400)

    def test_form_encoded_registration_works(self):
        body = reg_payload(terms_accepted='on')
        with patch('api.auth_views._send_otp_email'):
            res = self.anon.post(REGISTER, body)  # multipart
        self.assertEqual(res.status_code, 201, res.content)


# ===========================================================================
# 2. Rate limiting on the public register + OTP resend
# ===========================================================================
class RateLimitQATests(QABase):
    def test_per_email_cooldown_on_register(self):
        res, _ = self.register()
        self.assertEqual(res.status_code, 201)
        res, _ = self.register(username='qa_again')
        self.assertEqual(res.status_code, 429)
        self.assertIn('Retry-After', res)

    def test_per_ip_cap_on_register(self):
        for i in range(20):
            res, _ = self.register(username=f'qa_ip_{i}', email=f'qa_ip_{i}@example.com')
            self.assertEqual(res.status_code, 201, (i, res.content))
        res, _ = self.register(username='qa_ip_x', email='qa_ip_x@example.com')
        self.assertEqual(res.status_code, 429)
        self.assertFalse(User.objects.filter(username='qa_ip_x').exists())

    def test_resend_otp_cooldown_and_ip_cap(self):
        res, _ = self.register()
        self.assertEqual(res.status_code, 201)
        with patch('api.auth_views._send_otp_email') as send:
            res = self.anon.post(RESEND, {'email': 'qa_applicant@example.com'}, format='json')
        self.assertEqual(res.status_code, 429)  # still inside the 60 s cooldown of registration
        self.assertFalse(send.called)
        cache.clear()
        with patch('api.auth_views._send_otp_email') as send:
            res = self.anon.post(RESEND, {'email': 'qa_applicant@example.com'}, format='json')
            self.assertEqual(res.status_code, 200)
            res = self.anon.post(RESEND, {'email': 'QA_APPLICANT@example.com'}, format='json')
            self.assertEqual(res.status_code, 429)
        self.assertEqual(send.call_count, 1)

    def test_resend_for_unverified_seller_then_verify_reaches_pending(self):
        res, _ = self.register()
        cache.clear()
        with patch('api.auth_views._send_otp_email') as send:
            self.assertEqual(self.anon.post(RESEND, {'email': 'qa_applicant@example.com'},
                                            format='json').status_code, 200)
        otp = send.call_args.kwargs['otp']
        res = self.anon.post(VERIFY, {'email': 'qa_applicant@example.com', 'otp': otp}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        store = Store.objects.get(owner__username='qa_applicant')
        self.assertEqual(store.status, Store.STATUS_PENDING)
        self.assertEqual(store.applications.count(), 1)

    def test_otp_verify_bruteforce_limited(self):
        res, otp = self.register()
        wrong = '000000' if otp != '000000' else '111111'
        codes = []
        for _ in range(10):
            codes.append(self.anon.post(VERIFY, {'email': 'qa_applicant@example.com', 'otp': wrong},
                                        format='json').status_code)
        self.assertTrue(all(c == 400 for c in codes), codes)
        res = self.anon.post(VERIFY, {'email': 'qa_applicant@example.com', 'otp': otp}, format='json')
        self.assertEqual(res.status_code, 429)
        self.assertEqual(Store.objects.get(owner__username='qa_applicant').status, Store.STATUS_PENDING_EMAIL)


# ===========================================================================
# 3. Authentication paths: OTP, login, password reset, Google
# ===========================================================================
class AuthenticationQATests(QABase):
    def test_otp_moves_to_pending_once_and_never_activates(self):
        res, otp = self.register()
        cache.clear()
        first = self.anon.post(VERIFY, {'email': 'qa_applicant@example.com', 'otp': otp}, format='json')
        self.assertEqual(first.status_code, 200)
        self.assertIsNone(first.json()['user']['store_slug'])
        replay = self.anon.post(VERIFY, {'email': 'qa_applicant@example.com', 'otp': otp}, format='json')
        self.assertIn(replay.status_code, (200, 400))
        store = Store.objects.get(owner__username='qa_applicant')
        self.assertEqual(store.status, Store.STATUS_PENDING)
        self.assertEqual(store.applications.count(), 1)
        app = store.applications.get()
        self.assertEqual(app.decision, StoreApplication.DECISION_PENDING)
        self.assertNotIn('admin_note', app.data)
        self.assertEqual(app.data['owner_email'], 'qa_applicant@example.com')
        self.assertEqual(AuditLog.objects.filter(action='store_application_submitted').count(), 1)

    def test_wrong_otp_keeps_pending_email(self):
        res, otp = self.register()
        wrong = '123456' if otp != '123456' else '654321'
        res = self.anon.post(VERIFY, {'email': 'qa_applicant@example.com', 'otp': wrong}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(Store.objects.get(owner__username='qa_applicant').status, Store.STATUS_PENDING_EMAIL)
        self.assertFalse(StoreApplication.objects.exists())

    def test_unverified_seller_cannot_login_verified_pending_can(self):
        res, otp = self.register()
        res = self.anon.post(LOGIN, {'username': 'qa_applicant', 'password': PASSWORD}, format='json')
        self.assertEqual(res.status_code, 401)
        cache.clear()
        self.anon.post(VERIFY, {'email': 'qa_applicant@example.com', 'otp': otp}, format='json')
        res = APIClient().post(LOGIN, {'username': 'qa_applicant', 'password': PASSWORD}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.assertIsNone(res.json()['user']['store_slug'])
        self.assertNotIn(MARKER, res.content.decode())

    def test_password_reset_submits_application_not_activation(self):
        res, _ = self.register()
        cache.clear()
        with patch('api.auth_views._send_otp_email') as send:
            self.assertEqual(self.anon.post(PW_REQ, {'email': 'qa_applicant@example.com'},
                                            format='json').status_code, 200)
        otp = send.call_args.kwargs['otp']
        res = self.anon.post(PW_CONFIRM, {'email': 'qa_applicant@example.com', 'otp': otp,
                                          'new_password': 'AnotherStrong#2026'}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        store = Store.objects.get(owner__username='qa_applicant')
        self.assertEqual(store.status, Store.STATUS_PENDING)
        self.assertEqual(store.applications.count(), 1)

    def test_password_reset_does_not_touch_rejected_or_active(self):
        user, store, client = self.pending_store()
        self.assertEqual(self.decide(store, action='reject', reason='Şəkillər yoxdur').status_code, 200)
        cache.clear()
        with patch('api.auth_views._send_otp_email') as send:
            self.anon.post(PW_REQ, {'email': user.email}, format='json')
        otp = send.call_args.kwargs['otp']
        res = self.anon.post(PW_CONFIRM, {'email': user.email, 'otp': otp,
                                          'new_password': 'AnotherStrong#2026'}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.status_of(store), Store.STATUS_REJECTED)
        self.assertEqual(store.applications.count(), 1)

    @patch('api.auth_views.id_token.verify_oauth2_token')
    def test_google_login_for_unverified_seller_never_activates(self, mock_verify):
        self.register()
        mock_verify.return_value = {'email': 'qa_applicant@example.com', 'email_verified': True}
        res = self.anon.post(GOOGLE, {'token': 'x'}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        store = Store.objects.get(owner__username='qa_applicant')
        self.assertEqual(store.status, Store.STATUS_PENDING)
        self.assertEqual(store.applications.count(), 1)
        res = self.anon.post(GOOGLE, {'token': 'x'}, format='json')
        self.assertEqual(store.applications.count(), 1)
        self.assertEqual(self.status_of(store), Store.STATUS_PENDING)

    @patch('api.auth_views.id_token.verify_oauth2_token')
    def test_google_new_account_is_buyer_without_store(self, mock_verify):
        mock_verify.return_value = {'email': 'qa_google_new@example.com', 'email_verified': True}
        res = self.anon.post(GOOGLE, {'token': 'x'}, format='json')
        self.assertEqual(res.status_code, 200)
        user = User.objects.get(email='qa_google_new@example.com')
        self.assertEqual(user.role, User.ROLE_BUYER)
        self.assertFalse(Store.objects.filter(owner=user).exists())

    def test_profile_patch_cannot_escalate_role(self):
        user, store, client = self.pending_store()
        res = client.patch(PROFILE, {'role': 'ADMIN', 'is_staff': True, 'is_superuser': True}, format='json')
        self.assertEqual(res.status_code, 200)
        user.refresh_from_db()
        self.assertEqual(user.role, User.ROLE_SELLER)
        self.assertFalse(user.is_staff or user.is_superuser)
        self.assertEqual(client.get(APPS).status_code, 403)


# ===========================================================================
# 4. Authorization on every new admin endpoint
# ===========================================================================
class AdminAuthorizationQATests(QABase):
    def setUp(self):
        super().setUp()
        self.user, self.store, self.seller_c = self.pending_store()
        self.buyer_c = auth_client(make_user('qa_buyer', User.ROLE_BUYER))

    def endpoints(self):
        return [
            ('get', APPS, None),
            ('get', f'{APPS}?status=REJECTED', None),
            ('get', f'{APPS}{self.store.pk}/', None),
            ('post', f'{APPS}{self.store.pk}/decision/', {'action': 'approve'}),
            ('post', f'{APPS}{self.store.pk}/decision/', {'action': 'reject', 'reason': 'x'}),
            ('post', f'{APPS}{self.store.pk}/decision/', {'action': 'note', 'note': 'x'}),
            ('get', DASHBOARD, None),
            ('post', f'/api/admin/stores/{self.store.pk}/status/', {'action': 'activate'}),
        ]

    def test_anonymous_buyer_and_seller_denied(self):
        for name, client, codes in (('anon', APIClient(), (401, 403)), ('buyer', self.buyer_c, (403,)),
                                    ('seller-owner', self.seller_c, (403,))):
            for method, url, body in self.endpoints():
                with self.subTest(who=name, url=url, body=body):
                    res = getattr(client, method)(url, body, format='json') if body else client.get(url)
                    self.assertIn(res.status_code, codes, res.content)
                    self.assertNotIn(self.store.name, res.content.decode())
        self.assertEqual(self.status_of(self.store), Store.STATUS_PENDING)
        self.assertEqual(self.store.applications.get().decision, StoreApplication.DECISION_PENDING)
        self.assertFalse(AuditLog.objects.filter(action__in=('approve_store', 'reject_store',
                                                             'store_admin_note')).exists())

    def test_removed_invite_endpoints_404(self):
        for method, url in (('get', '/api/admin/invites/'), ('post', '/api/admin/invites/'),
                            ('get', '/api/auth/store-token-verify/'),
                            ('get', '/api/auth/store-token-verify/?token=abc')):
            with self.subTest(url=url):
                res = getattr(self.admin_c, method)(url, {'store_name': 'X'} if method == 'post' else None,
                                                    format='json')
                self.assertEqual(res.status_code, 404)
        self.assertFalse(Store.objects.filter(name='X').exists())

    def test_superuser_without_admin_role_is_admin(self):
        su = make_user('qa_su', User.ROLE_BUYER, is_superuser=True)
        self.assertEqual(auth_client(su).get(APPS).status_code, 200)


# ===========================================================================
# 5. Owner can never reach ACTIVE; IDOR / seller data isolation
# ===========================================================================
class OwnerCannotActivateQATests(QABase):
    def setUp(self):
        super().setUp()
        self.user, self.store, self.client_s = self.pending_store()

    def try_everything(self):
        attempts = [
            ('patch', SELLER_STORE, {'status': 'ACTIVE'}),
            ('patch', SELLER_STORE, {'status': 'active'}),
            ('patch', SELLER_STORE, {'status': ' ACTIVE '}),
            ('patch', SELLER_STORE, {'status': ['ACTIVE']}),
            ('patch', SELLER_STORE, {'status': 'APPROVED'}),
            ('patch', SELLER_STORE, {'name': 'X', 'status': 'ACTIVE'}),
            ('post', RESUBMIT, {'status': 'ACTIVE'}),
            ('post', f'/api/admin/stores/{self.store.pk}/status/', {'action': 'activate'}),
            ('post', f'{APPS}{self.store.pk}/decision/', {'action': 'approve'}),
        ]
        for method, url, body in attempts:
            res = getattr(self.client_s, method)(url, body, format='json')
            self.assertNotEqual(res.status_code, 200 if url != RESUBMIT else 999, (url, body, res.content))
            self.assertNotEqual(self.status_of(self.store), Store.STATUS_ACTIVE, (url, body))
        # multipart status list
        res = self.client_s.patch(SELLER_STORE, data={'status': ['INACTIVE', 'ACTIVE']}, format='multipart')
        self.assertNotEqual(self.status_of(self.store), Store.STATUS_ACTIVE)

    def test_pending_owner(self):
        self.try_everything()
        self.assertEqual(self.status_of(self.store), Store.STATUS_PENDING)

    def test_pending_email_owner(self):
        Store.objects.filter(pk=self.store.pk).update(status=Store.STATUS_PENDING_EMAIL)
        self.try_everything()

    def test_rejected_owner_and_resubmit_only_to_pending(self):
        self.decide(self.store, action='reject', reason='Mağaza məlumatları natamamdır')
        self.try_everything()
        self.assertIn(self.status_of(self.store), (Store.STATUS_REJECTED, Store.STATUS_PENDING))
        Store.objects.filter(pk=self.store.pk).update(status=Store.STATUS_REJECTED)
        res = self.client_s.post(RESUBMIT, {}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(self.status_of(self.store), Store.STATUS_PENDING)

    def test_admin_suspend_then_activate_cannot_bypass_review(self):
        for st in (Store.STATUS_PENDING, Store.STATUS_PENDING_EMAIL, Store.STATUS_REJECTED):
            with self.subTest(status=st):
                Store.objects.filter(pk=self.store.pk).update(status=st)
                res = self.admin_c.post(f'/api/admin/stores/{self.store.pk}/status/',
                                        {'action': 'suspend', 'reason': 'x'}, format='json')
                self.assertNotEqual(res.status_code, 200)
                self.assertEqual(self.status_of(self.store), st)
                res = self.admin_c.post(f'/api/admin/stores/{self.store.pk}/status/',
                                        {'action': 'activate'}, format='json')
                self.assertEqual(res.status_code, 409)
                self.assertEqual(self.status_of(self.store), st)

    def test_admin_activate_refuses_invited(self):
        invited = Store.objects.create(name='Inv', slug='inv-qa', status=Store.STATUS_INVITED)
        res = self.admin_c.post(f'/api/admin/stores/{invited.pk}/status/', {'action': 'activate'}, format='json')
        self.assertEqual(res.status_code, 409)
        invited.refresh_from_db()
        self.assertEqual(invited.status, Store.STATUS_INVITED)


class IDORQATests(QABase):
    def setUp(self):
        super().setUp()
        self.ua, self.sa, self.ca = self.pending_store('qa_alpha')
        cache.clear()
        self.ub, self.sb, self.cb = self.pending_store('qa_beta', name='Beta Butik')
        self.decide(self.sb, action='note', note=MARKER)
        self.decide(self.sb, action='reject', reason='Beta-rejection-reason-qa')

    def test_seller_get_ignores_foreign_ids(self):
        for q in (f'?store_id={self.sb.pk}', f'?id={self.sb.pk}', f'?pk={self.sb.pk}', f'?slug={self.sb.slug}'):
            res = self.ca.get(SELLER_STORE + q)
            self.assertEqual(res.status_code, 200)
            body = res.content.decode()
            self.assertEqual(res.json()['id'], self.sa.pk)
            self.assertNotIn('Beta-rejection-reason-qa', body)
            self.assertNotIn(MARKER, body)

    def test_seller_patch_and_resubmit_cannot_touch_foreign_store(self):
        Store.objects.filter(pk=self.sa.pk).update(status=Store.STATUS_REJECTED)
        res = self.ca.patch(SELLER_STORE, {'id': self.sb.pk, 'store_id': self.sb.pk, 'owner': self.ub.pk,
                                           'slug': self.sb.slug, 'name': 'Alpha Hacked'}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.sb.refresh_from_db()
        self.assertEqual(self.sb.name, 'Beta Butik')
        self.assertEqual(self.sb.owner, self.ub)
        self.sa.refresh_from_db()
        self.assertEqual(self.sa.name, 'Alpha Hacked')
        self.assertNotEqual(self.sa.slug, self.sb.slug)
        before = self.sb.applications.count()
        res = self.ca.post(RESUBMIT, {'store_id': self.sb.pk}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.sb.applications.count(), before)
        self.assertEqual(self.status_of(self.sb), Store.STATUS_REJECTED)

    def test_product_create_with_foreign_store_id_binds_to_own_store(self):
        Store.objects.filter(pk=self.sa.pk).update(status=Store.STATUS_ACTIVE)
        cat = Category.objects.create(name='Geyim', slug='geyim-qa')
        res = self.ca.post(SELLER_PRODUCTS, {
            'name': 'Alpha Köynək', 'store': self.sb.pk, 'store_id': self.sb.pk, 'category_id': cat.pk,
            'main_image': make_image_file('a.png'),
            'price': '20', 'stock': 2, 'size': 'M',
        }, format='multipart')
        self.assertEqual(res.status_code, 201, res.content)
        self.assertFalse(Product.objects.filter(store=self.sb).exists())
        self.assertTrue(Product.objects.filter(store=self.sa, name='Alpha Köynək').exists())

    def test_seller_cannot_read_foreign_products(self):
        Store.objects.filter(pk=self.sb.pk).update(status=Store.STATUS_ACTIVE)
        p = Product.objects.create(store=self.sb, name='B', slug='b-qa', main_image=make_image_file('b.png'))
        self.assertEqual(self.ca.get(f'{SELLER_PRODUCTS}{p.pk}/').status_code, 404)
        self.assertEqual(self.ca.patch(f'{SELLER_PRODUCTS}{p.pk}/', {'name': 'x'}, format='json').status_code,
                         404)
        self.assertEqual(self.ca.delete(f'{SELLER_PRODUCTS}{p.pk}/').status_code, 404)


# ===========================================================================
# 6. Data isolation: admin_note and non-ACTIVE stores never public
# ===========================================================================
class DataIsolationQATests(QABase):
    HIDDEN = [Store.STATUS_PENDING_EMAIL, Store.STATUS_PENDING, Store.STATUS_REJECTED, Store.STATUS_INVITED,
              Store.STATUS_INACTIVE, Store.STATUS_SUSPENDED]

    def setUp(self):
        super().setUp()
        self.cat = Category.objects.create(name='QA Kateqoriya', slug='qa-kat')
        self.hidden = {}
        for st in self.HIDDEN + [Store.STATUS_ACTIVE]:
            key = st.lower().replace('_', '')
            owner = make_user(f'qa_o_{key}', User.ROLE_SELLER)
            store = Store.objects.create(owner=owner, name=f'QAHiddenShop{key}', slug=f'qahidden-{key}',
                                         status=st, admin_note=MARKER)
            prod = Product.objects.create(store=store, name=f'QAHiddenItem{key}', slug=f'qahiddenitem-{key}',
                                          category=self.cat, main_image=make_image_file(f'{key}.png'),
                                          status=Product.STATUS_PUBLISHED)
            ProductVariant.objects.create(product=prod, size='M', color='Qara', price=10, stock=1)
            self.hidden[st] = (store, prod)

    def hidden_items(self):
        return [(s, p) for st, (s, p) in self.hidden.items() if st != Store.STATUS_ACTIVE]

    def test_public_lists_search_sitemap_exclude_non_active(self):
        urls = ['/api/stores/', '/api/products/', '/api/products/?search=QAHidden',
                '/api/products/?category=qa-kat', '/api/sitemap-data/', '/api/categories/']
        urls += [f'/api/products/?store={s.slug}' for s, _ in self.hidden_items()]
        urls += [f'/api/stores/?search={s.name}' for s, _ in self.hidden_items()]
        for url in urls:
            with self.subTest(url=url):
                res = self.anon.get(url)
                self.assertEqual(res.status_code, 200, url)
                body = res.content.decode()
                for s, p in self.hidden_items():
                    self.assertNotIn(s.slug + '"', body)
                    self.assertNotIn(p.slug + '"', body)
                    self.assertNotIn(s.name, body)
                self.assertNotIn(MARKER, body)
        # ACTIVE one does appear (sanity)
        self.assertIn('qahidden-active', self.anon.get('/api/stores/').content.decode())

    def test_public_details_and_side_endpoints_404(self):
        buyer_c = auth_client(make_user('qa_buyer2', User.ROLE_BUYER))
        for s, p in self.hidden_items():
            with self.subTest(store=s.status):
                self.assertEqual(self.anon.get(f'/api/stores/{s.slug}/').status_code, 404)
                self.assertEqual(self.anon.get(f'/api/products/{p.slug}/').status_code, 404)
                self.assertEqual(buyer_c.post(f'/api/products/{p.slug}/reviews/', {'rating': 5, 'comment': 'x'},
                                              format='json').status_code, 404)
                self.assertEqual(buyer_c.post(f'/api/stores/{s.pk}/report/', {'reason': 'x'},
                                              format='json').status_code, 404)
                self.assertEqual(buyer_c.post(f'/api/products/{p.slug}/report/',
                                              {'reason': 'Saxta məhsul', 'description': 'qa'},
                                              format='json').status_code, 404)
                self.assertEqual(self.anon.post(f'/api/products/{p.slug}/track_view/').status_code, 404)
                self.assertEqual(self.anon.post(f'/api/products/{p.slug}/track_whatsapp/').status_code, 404)

    def test_authenticated_non_admin_also_sees_nothing_hidden(self):
        seller_c = auth_client(self.hidden[Store.STATUS_PENDING][0].owner)
        for s, p in self.hidden_items():
            self.assertEqual(seller_c.get(f'/api/stores/{s.slug}/').status_code, 404)
            self.assertEqual(seller_c.get(f'/api/products/{p.slug}/').status_code, 404)

    def test_admin_note_never_in_seller_or_public_responses(self):
        for st in (Store.STATUS_PENDING, Store.STATUS_REJECTED, Store.STATUS_ACTIVE, Store.STATUS_INACTIVE,
                   Store.STATUS_SUSPENDED, Store.STATUS_PENDING_EMAIL):
            store, prod = self.hidden[st]
            c = auth_client(store.owner)
            with self.subTest(status=st):
                for res in (c.get(SELLER_STORE), c.patch(SELLER_STORE, {'description': 'd'}, format='json'),
                            c.post(RESUBMIT, {}, format='json'), c.get(PROFILE), c.get('/api/seller/statistics/'),
                            c.get(SELLER_PRODUCTS), c.get(f'/api/stores/{store.slug}/')):
                    self.assertNotIn(MARKER, res.content.decode())
                    self.assertNotIn('admin_note', res.content.decode())

    def test_admin_note_only_via_admin_detail(self):
        user, store, client = self.pending_store('qa_noted')
        self.assertEqual(self.decide(store, action='note', note=MARKER).status_code, 200)
        self.assertEqual(self.admin_c.get(f'{APPS}{store.pk}/').json()['store']['admin_note'], MARKER)
        for res in (client.get(SELLER_STORE), self.admin_c.get(APPS), self.admin_c.get(DASHBOARD)):
            self.assertNotIn(MARKER, res.content.decode())
        for app in StoreApplication.objects.filter(store=store):
            self.assertNotIn(MARKER, json.dumps(app.data, ensure_ascii=False))

    def test_online_store_address_never_public_after_approval(self):
        owner = make_user('qa_online', User.ROLE_SELLER)
        s = Store.objects.create(owner=owner, name='Online QA', slug='online-qa', status=Store.STATUS_ACTIVE,
                                 store_type=Store.TYPE_ONLINE, address='Secret 1', city='SecretCity',
                                 district='SecretDistrict')
        body = self.anon.get(f'/api/stores/{s.slug}/').content.decode()
        for secret in ('Secret 1', 'SecretCity', 'SecretDistrict'):
            self.assertNotIn(secret, body)


# ===========================================================================
# 7. Status machine, decisions, history, races
# ===========================================================================
class DecisionQATests(QABase):
    def setUp(self):
        super().setUp()
        self.user, self.store, self.client_s = self.pending_store()

    def test_reject_reason_validation(self):
        for bad in ({}, {'reason': ''}, {'reason': '   \n\t'}, {'reason': None}, {'reason': 123},
                    {'reason': ['x']}, {'reason': {'t': 'x'}}, {'reason': True}):
            with self.subTest(body=bad):
                res = self.decide(self.store, action='reject', **bad)
                self.assertEqual(res.status_code, 400, res.content)
        self.assertEqual(self.status_of(self.store), Store.STATUS_PENDING)
        self.assertEqual(self.store.applications.get().decision, StoreApplication.DECISION_PENDING)

    def test_reject_stores_stripped_reason_and_audits(self):
        res = self.decide(self.store, action='reject', reason='  Instagram tapılmadı  ')
        self.assertEqual(res.status_code, 200)
        app = self.store.applications.get()
        self.assertEqual((app.decision, app.rejection_reason, app.decided_by), (
            StoreApplication.DECISION_REJECTED, 'Instagram tapılmadı', self.admin))
        log = AuditLog.objects.get(action='reject_store')
        self.assertEqual((log.actor, log.target_id), (self.admin, str(self.store.pk)))
        own = self.client_s.get(SELLER_STORE).json()
        self.assertEqual(own['status'], Store.STATUS_REJECTED)
        self.assertEqual(own['application'][-1]['rejection_reason'], 'Instagram tapılmadı')

    def test_invalid_action_and_malformed_bodies(self):
        url = f'{APPS}{self.store.pk}/decision/'
        for body in ({}, {'action': 'activate'}, {'action': 'APPROVE'}, {'action': ['approve']},
                     {'action': None}):
            with self.subTest(body=body):
                self.assertEqual(self.admin_c.post(url, body, format='json').status_code, 400)
        res = self.admin_c.post(url, data='{"action": "approve"', content_type='application/json')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(self.status_of(self.store), Store.STATUS_PENDING)

    # DEFECT D1 (admin variant): a JSON array body makes request.data a list ->
    # AdminApplicationDecisionView calls request.data.get -> AttributeError -> HTTP 500.
    @unittest.expectedFailure
    def test_decision_json_array_body_is_400_not_500(self):
        url = f'{APPS}{self.store.pk}/decision/'
        res = self.admin_c.post(url, data='[1,2]', content_type='application/json')
        self.assertEqual(res.status_code, 400)

    def test_nonexistent_store_404_and_no_application_404(self):
        self.assertEqual(self.admin_c.get(f'{APPS}999999/').status_code, 404)
        self.assertEqual(self.decide(Store(pk=999999), action='approve').status_code, 404)
        legacy = Store.objects.create(name='Legacy', slug='legacy-qa', status=Store.STATUS_ACTIVE)
        self.assertEqual(self.admin_c.get(f'{APPS}{legacy.pk}/').status_code, 404)
        self.assertEqual(self.decide(legacy, action='approve').status_code, 409)
        self.assertEqual(self.decide(legacy, action='reject', reason='x').status_code, 409)
        legacy.refresh_from_db()
        self.assertEqual(legacy.status, Store.STATUS_ACTIVE)

    def test_double_approve_and_cross_decisions_409(self):
        self.assertEqual(self.decide(self.store, action='approve').status_code, 200)
        for body in ({'action': 'approve'}, {'action': 'reject', 'reason': 'late'}):
            with self.subTest(body=body):
                self.assertEqual(self.decide(self.store, **body).status_code, 409)
        self.assertEqual(self.status_of(self.store), Store.STATUS_ACTIVE)
        app = self.store.applications.get()
        self.assertEqual((app.decision, app.rejection_reason), (StoreApplication.DECISION_APPROVED, ''))
        self.assertEqual(AuditLog.objects.filter(action='approve_store').count(), 1)
        self.assertFalse(AuditLog.objects.filter(action='reject_store').exists())
        # approved store is now public with its seller able to sell
        self.assertEqual(self.anon.get(f'/api/stores/{self.store.slug}/').status_code, 200)

    def test_reject_then_approve_409(self):
        self.assertEqual(self.decide(self.store, action='reject', reason='r1').status_code, 200)
        self.assertEqual(self.decide(self.store, action='approve').status_code, 409)
        self.assertEqual(self.decide(self.store, action='reject', reason='r2').status_code, 409)
        app = self.store.applications.get()
        self.assertEqual(app.rejection_reason, 'r1')

    def test_decision_on_pending_email_409(self):
        Store.objects.filter(pk=self.store.pk).update(status=Store.STATUS_PENDING_EMAIL)
        self.assertEqual(self.decide(self.store, action='approve').status_code, 409)
        self.assertEqual(self.status_of(self.store), Store.STATUS_PENDING_EMAIL)

    def test_note_validation_and_no_status_change(self):
        for bad in ({}, {'note': None}, {'note': 5}, {'note': ['x']}, {'note': 'x' * 2001}):
            with self.subTest(body=bad):
                self.assertEqual(self.decide(self.store, action='note', **bad).status_code, 400)
        self.assertEqual(self.decide(self.store, action='note', note='ə' * 2000).status_code, 200)
        self.assertEqual(self.decide(self.store, action='note', note='').status_code, 200)
        self.assertEqual(self.status_of(self.store), Store.STATUS_PENDING)
        self.assertEqual(self.store.applications.get().decision, StoreApplication.DECISION_PENDING)
        self.assertEqual(AuditLog.objects.filter(action='store_admin_note').count(), 2)

    def test_full_cycle_history_immutable(self):
        self.decide(self.store, action='reject', reason='Birinci səbəb')
        first = self.store.applications.get()
        first_data = dict(first.data)
        res = self.client_s.patch(SELLER_STORE, {'name': 'Leyla Butik 2', 'instagram_url': 'instagram.com/leyla2'},
                                  format='json')
        self.assertEqual(res.status_code, 200, res.content)
        first.refresh_from_db()
        self.assertEqual(first.data, first_data)
        self.assertEqual(self.client_s.post(RESUBMIT, {}, format='json').status_code, 200)
        self.assertEqual(self.client_s.post(RESUBMIT, {}, format='json').status_code, 400)
        self.assertEqual(self.store.applications.count(), 2)
        self.decide(self.store, action='reject', reason='İkinci səbəb')
        self.client_s.post(RESUBMIT, {}, format='json')
        self.assertEqual(self.decide(self.store, action='approve').status_code, 200)
        apps = list(self.store.applications.order_by('id'))
        self.assertEqual([a.decision for a in apps], ['REJECTED', 'REJECTED', 'APPROVED'])
        self.assertEqual([a.rejection_reason for a in apps], ['Birinci səbəb', 'İkinci səbəb', ''])
        self.assertEqual(apps[0].data, first_data)
        self.assertEqual(apps[1].data['name'], 'Leyla Butik 2')
        self.assertEqual(apps[1].data['instagram_url'], 'https://instagram.com/leyla2')
        self.assertEqual(AuditLog.objects.filter(action='store_application_resubmitted').count(), 2)
        detail = self.admin_c.get(f'{APPS}{self.store.pk}/').json()
        self.assertEqual(len(detail['history']), 3)
        own = self.client_s.get(SELLER_STORE).json()['application']
        self.assertEqual(len(own), 3)
        for row in own:
            self.assertEqual(set(row), {'submitted_at', 'decision', 'decided_at', 'rejection_reason'})

    def test_resubmit_revalidates_required_fields(self):
        self.decide(self.store, action='reject', reason='r')
        self.assertEqual(self.client_s.patch(SELLER_STORE, {'whatsapp_number': ''}, format='json').status_code,
                         200)
        res = self.client_s.post(RESUBMIT, {}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertIn('whatsapp_number', res.json())
        self.assertEqual(self.status_of(self.store), Store.STATUS_REJECTED)
        self.client_s.patch(SELLER_STORE, {'whatsapp_number': '0557654321', 'store_type': 'PHYSICAL'},
                            format='json')
        res = self.client_s.post(RESUBMIT, {}, format='json')
        self.assertEqual(res.status_code, 400)  # PHYSICAL requires address fields
        for key in ('city', 'district', 'address'):
            self.assertIn(key, res.json())
        self.assertEqual(self.store.applications.count(), 1)

    def test_resubmit_race_with_concurrent_resubmit_is_409(self):
        self.decide(self.store, action='reject', reason='r')
        from apps.stores import applications as app_mod
        real = app_mod.clean_application_fields

        def racing(data, **kw):
            Store.objects.filter(pk=self.store.pk).update(status=Store.STATUS_PENDING)
            return real(data, **kw)

        with patch('api.seller_views.clean_application_fields', side_effect=racing):
            res = self.client_s.post(RESUBMIT, {}, format='json')
        self.assertEqual(res.status_code, 409)
        self.assertEqual(self.store.applications.count(), 1)

    def test_seller_patch_never_overwrites_concurrent_admin_suspend(self):
        self.decide(self.store, action='approve')
        from apps.stores import applications as app_mod
        real = app_mod.clean_application_fields

        def racing(data, **kw):
            Store.objects.filter(pk=self.store.pk).update(status=Store.STATUS_SUSPENDED, suspension_reason='qa')
            return real(data, **kw)

        with patch('api.seller_views.clean_application_fields', side_effect=racing):
            res = self.client_s.patch(SELLER_STORE, {'other_url': 'leyla.az', 'description': 'yeni'},
                                      format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()['status'], Store.STATUS_SUSPENDED)
        self.assertEqual(self.status_of(self.store), Store.STATUS_SUSPENDED)

    def test_approve_fails_closed_without_pending_application_row(self):
        StoreApplication.objects.filter(store=self.store).update(decision=StoreApplication.DECISION_REJECTED)
        res = self.decide(self.store, action='approve')
        self.assertEqual(res.status_code, 409)
        self.assertEqual(self.status_of(self.store), Store.STATUS_PENDING)
        self.assertFalse(AuditLog.objects.filter(action='approve_store').exists())

    def test_queue_filters_and_dashboard_count(self):
        cache.clear()
        u2, s2, c2 = self.pending_store('qa_second')
        cache.clear()
        u3, s3, c3 = self.pending_store('qa_third')
        self.register(username='qa_unverified', email='qa_unverified@example.com')
        self.decide(s2, action='reject', reason='x')
        self.decide(s3, action='approve')
        ids = lambda st: [i['store_id'] for i in self.admin_c.get(f'{APPS}?status={st}').json()['results']]
        self.assertEqual(ids('PENDING'), [self.store.pk])
        self.assertEqual(ids('REJECTED'), [s2.pk])
        self.assertEqual(ids('APPROVED'), [s3.pk])
        for bad in ('PENDING_EMAIL', 'ACTIVE', 'x', ''):
            self.assertEqual(self.admin_c.get(f'{APPS}?status={bad}').status_code, 400, bad)
        self.assertEqual(self.admin_c.get(DASHBOARD).json()['pending_applications'], 1)
        self.assertEqual(self.admin_c.get(f'{APPS}?page=999').status_code, 404)

    def test_admin_detail_shows_all_submitted_info(self):
        cache.clear()
        user, store, _ = self.pending_store(
            'qa_full', store_type='PHYSICAL', city='Gəncə', district='Kəpəz', address='Atatürk 3',
            instagram_url='instagram.com/full', tiktok_url='https://tiktok.com/@full', other_url='full.az',
            description='Qadın geyimləri', phone='050 222 33 44',
        )
        detail = self.admin_c.get(f'{APPS}{store.pk}/').json()
        snap = detail['history'][0]['data']
        for key, val in (('owner_first_name', 'Leyla'), ('owner_last_name', 'Əliyeva'),
                         ('owner_email', 'qa_full@example.com'), ('name', 'Leyla Butik'),
                         ('whatsapp_number', '994557654321'), ('store_type', 'PHYSICAL'), ('city', 'Gəncə'),
                         ('district', 'Kəpəz'), ('address', 'Atatürk 3'),
                         ('instagram_url', 'https://instagram.com/full'), ('other_url', 'https://full.az'),
                         ('description', 'Qadın geyimləri')):
            self.assertEqual(snap[key], val, key)
        self.assertTrue(snap['phone'])
        self.assertEqual(detail['store']['status'], Store.STATUS_PENDING)


# ===========================================================================
# 8. Product gates while not approved
# ===========================================================================
class ProductGateQATests(QABase):
    def setUp(self):
        super().setUp()
        self.user, self.store, self.client_s = self.pending_store()
        self.cat = Category.objects.create(name='Geyim', slug='geyim-gate')
        # A product that somehow exists (e.g. store moved back) must not be publishable.
        self.product = Product.objects.create(store=self.store, name='Draft', slug='draft-qa',
                                              main_image=make_image_file('d.png'))
        ProductVariant.objects.create(product=self.product, size='M', price=10, stock=1)

    def assert_all_blocked(self):
        res = self.client_s.post(SELLER_PRODUCTS, {
            'name': 'Yeni', 'category_id': self.cat.pk, 'main_image': make_image_file('n.png'),
            'price': '20', 'stock': 1, 'size': 'M',
        }, format='multipart')
        self.assertEqual(res.status_code, 403, res.content)
        res = self.client_s.patch(f'{SELLER_PRODUCTS}{self.product.pk}/', {'status': 'PUBLISHED'}, format='json')
        self.assertEqual(res.status_code, 403, res.content)
        res = self.client_s.post(f'{SELLER_PRODUCTS}bulk_import/', {'file': make_xlsx()}, format='multipart')
        self.assertEqual(res.status_code, 403, res.content)
        self.assertEqual(self.client_s.delete(f'{SELLER_PRODUCTS}{self.product.pk}/').status_code, 403)
        self.assertEqual(Product.objects.filter(store=self.store).count(), 1)
        self.product.refresh_from_db()
        self.assertEqual(self.product.status, Product.STATUS_DRAFT)

    def test_pending(self):
        self.assert_all_blocked()

    def test_pending_email(self):
        Store.objects.filter(pk=self.store.pk).update(status=Store.STATUS_PENDING_EMAIL)
        self.assert_all_blocked()

    def test_rejected(self):
        self.decide(self.store, action='reject', reason='r')
        self.assert_all_blocked()

    def test_after_approval_create_allowed(self):
        self.decide(self.store, action='approve')
        res = self.client_s.post(SELLER_PRODUCTS, {
            'name': 'Yeni', 'category_id': self.cat.pk, 'main_image': make_image_file('n.png'),
            'price': '20', 'stock': 1, 'size': 'M',
        }, format='multipart')
        self.assertEqual(res.status_code, 201, res.content)


# ===========================================================================
# 9. Seller PATCH validation for application fields
# ===========================================================================
class SellerPatchValidationQATests(QABase):
    def setUp(self):
        super().setUp()
        self.user, self.store, self.client_s = self.pending_store()
        self.decide(self.store, action='reject', reason='r')

    def test_patch_rejects_dangerous_urls(self):
        for key in ('instagram_url', 'tiktok_url', 'other_url'):
            for value in ('javascript:alert(1)', 'data:text/html,x', 'JAVASCRIPT:x', 'ftp://a.az'):
                with self.subTest(field=key, value=value):
                    res = self.client_s.patch(SELLER_STORE, {key: value}, format='json')
                    self.assertEqual(res.status_code, 400, res.content)
        self.store.refresh_from_db()
        self.assertEqual((self.store.instagram_url, self.store.tiktok_url, self.store.other_url), ('', '', ''))

    def test_patch_city_district_length(self):
        res = self.client_s.patch(SELLER_STORE, {'city': 'a' * 101}, format='json')
        self.assertEqual(res.status_code, 400)

    def test_patch_cannot_set_admin_note_or_terms(self):
        res = self.client_s.patch(SELLER_STORE, {'admin_note': 'mine', 'terms_accepted_at': None,
                                                 'slug': 'new-slug', 'owner': None, 'status_reason': 'x'},
                                  format='json')
        self.assertEqual(res.status_code, 200)
        self.store.refresh_from_db()
        self.assertEqual(self.store.admin_note, '')
        self.assertIsNotNone(self.store.terms_accepted_at)
        self.assertNotEqual(self.store.slug, 'new-slug')
        self.assertEqual(self.store.owner, self.user)

    # DEFECT D2: SellerStoreUpdateSerializer checks max_length=200 on the RAW instagram/tiktok
    # value, then validate_safe_url(assume_https=True) prepends "https://" (8 chars). A
    # 193-200-char scheme-less value is stored as 201-208 chars in a URLField(max_length=200):
    # SQLite accepts it silently; PostgreSQL raises DataError -> HTTP 500 in production.
    @unittest.expectedFailure
    def test_patch_scheme_less_url_over_200_after_normalisation_is_400(self):
        value = 'instagram.com/' + 'x' * 186  # exactly 200 raw chars
        self.assertEqual(len(value), 200)
        res = self.client_s.patch(SELLER_STORE, {'instagram_url': value}, format='json')
        self.store.refresh_from_db()
        self.assertLessEqual(len(self.store.instagram_url), 200)
        self.assertEqual(res.status_code, 400, res.content)
