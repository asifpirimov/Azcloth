"""Open store registration: POST /api/auth/store-register/ without an invitation token."""

from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.hashers import make_password
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import EmailVerification, User
from apps.stores.models import Store, StoreApplication

URL = '/api/auth/store-register/'
TERMS_MSG = 'Satıcı qaydalarını qəbul etməlisiniz.'


def payload(**over):
    data = {
        'username': 'newseller',
        'email': 'newseller@example.com',
        'password': 'StrongPassword123!',
        'first_name': 'Aysel',
        'last_name': 'Məmmədova',
        'terms_accepted': True,
        'name': 'Aysel Moda',
        'whatsapp_number': '050 123 45 67',
        'store_type': 'ONLINE',
        'instagram_url': 'https://instagram.com/ayselmoda',
    }
    data.update(over)
    return data


class OpenStoreRegistrationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def tearDown(self):
        cache.clear()

    @patch('api.auth_views._send_otp_email')
    def test_register_online_store_creates_pending_email_store(self, mock_send):
        res = self.client.post(URL, payload(), format='json')
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(res.json()['email'], 'newseller@example.com')
        self.assertTrue(mock_send.called)
        user = User.objects.get(username='newseller')
        self.assertEqual(user.role, User.ROLE_SELLER)
        self.assertEqual((user.first_name, user.last_name), ('Aysel', 'Məmmədova'))
        store = Store.objects.get(owner=user)
        self.assertEqual(store.status, Store.STATUS_PENDING_EMAIL)
        self.assertEqual(store.name, 'Aysel Moda')
        self.assertEqual(store.slug, 'aysel-moda')
        self.assertEqual(store.store_type, Store.TYPE_ONLINE)
        self.assertEqual(store.whatsapp_number, '994501234567')
        self.assertIsNotNone(store.terms_accepted_at)
        self.assertEqual(StoreApplication.objects.count(), 0)
        self.assertEqual(EmailVerification.objects.filter(user=user).count(), 1)

    @patch('api.auth_views._send_otp_email')
    def test_register_physical_requires_address(self, _mock_send):
        res = self.client.post(URL, payload(store_type='PHYSICAL'), format='json')
        self.assertEqual(res.status_code, 400)
        body = res.json()
        for key in ('city', 'district', 'address'):
            self.assertIn(key, body)
        self.assertFalse(User.objects.filter(username='newseller').exists())
        self.assertEqual(Store.objects.count(), 0)

    @patch('api.auth_views._send_otp_email')
    def test_register_physical_with_address_ok(self, _mock_send):
        res = self.client.post(URL, payload(
            store_type='PHYSICAL', city='Bakı', district='Nəsimi', address='Fizuli 1',
        ), format='json')
        self.assertEqual(res.status_code, 201, res.content)
        store = Store.objects.get(name='Aysel Moda')
        self.assertEqual((store.city, store.district, store.address), ('Bakı', 'Nəsimi', 'Fizuli 1'))

    @patch('api.auth_views._send_otp_email')
    def test_terms_required(self, _mock_send):
        for value in (None, False, 'false', '0', ''):
            with self.subTest(value=value):
                cache.clear()
                data = payload()
                if value is None:
                    data.pop('terms_accepted')
                else:
                    data['terms_accepted'] = value
                res = self.client.post(URL, data, format='json')
                self.assertEqual(res.status_code, 400)
                self.assertEqual(res.json()['terms_accepted'], [TERMS_MSG])
        self.assertEqual(User.objects.count(), 0)

    @patch('api.auth_views._send_otp_email')
    def test_terms_accepted_string_true_from_forms(self, _mock_send):
        for i, value in enumerate(('true', '1', 'on')):
            with self.subTest(value=value):
                cache.clear()
                res = self.client.post(URL, payload(
                    username=f'formuser{i}', email=f'form{i}@example.com',
                    name=f'Form Shop {i}', terms_accepted=value,
                ), format='multipart')
                self.assertEqual(res.status_code, 201, res.content)

    @patch('api.auth_views._send_otp_email')
    def test_first_last_name_required(self, _mock_send):
        res = self.client.post(URL, payload(first_name='  ', last_name=''), format='json')
        self.assertEqual(res.status_code, 400)
        body = res.json()
        self.assertEqual(body['first_name'], ['Bu sahə tələb olunur.'])
        self.assertEqual(body['last_name'], ['Bu sahə tələb olunur.'])
        res = self.client.post(URL, payload(first_name='x' * 151), format='json')
        self.assertEqual(res.status_code, 400)
        self.assertIn('first_name', res.json())

    @patch('api.auth_views._send_otp_email')
    def test_user_and_store_errors_reported_together(self, _mock_send):
        res = self.client.post(URL, payload(first_name='', name='', terms_accepted=False), format='json')
        self.assertEqual(res.status_code, 400)
        body = res.json()
        for key in ('first_name', 'name', 'terms_accepted'):
            self.assertIn(key, body)

    @patch('api.auth_views._send_otp_email')
    def test_no_token_needed_and_token_ignored(self, _mock_send):
        res = self.client.post(URL, payload(token='garbage-token'), format='json')
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(Store.objects.count(), 1)

    @patch('api.auth_views._send_otp_email')
    def test_duplicate_email_case_insensitive_rejected(self, _mock_send):
        User.objects.create_user(username='existing', email='a@x.com', password='StrongPassword123!')
        res = self.client.post(URL, payload(email=' A@X.com '), format='json')
        self.assertEqual(res.status_code, 400)
        self.assertIn('email', res.json())
        self.assertEqual(Store.objects.count(), 0)

    @patch('api.auth_views._send_otp_email')
    def test_email_stored_lowercase_stripped(self, _mock_send):
        res = self.client.post(URL, payload(email=' Mixed@Example.COM '), format='json')
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(res.json()['email'], 'mixed@example.com')

    @patch('api.auth_views._send_otp_email', side_effect=Exception('smtp down'))
    def test_email_send_failure_rolls_back(self, _mock_send):
        res = self.client.post(URL, payload(), format='json')
        self.assertEqual(res.status_code, 503)
        self.assertEqual(User.objects.count(), 0)
        self.assertEqual(Store.objects.count(), 0)
        self.assertEqual(EmailVerification.objects.count(), 0)

    @patch('api.auth_views._send_otp_email')
    def test_slug_unique_suffix(self, _mock_send):
        Store.objects.create(name='Aysel Moda', slug='aysel-moda')
        res = self.client.post(URL, payload(), format='json')
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(Store.objects.get(owner__username='newseller').slug, 'aysel-moda-1')
        cache.clear()
        res = self.client.post(URL, payload(username='second', email='second@example.com'), format='json')
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(Store.objects.get(owner__username='second').slug, 'aysel-moda-2')

    @patch('api.auth_views._send_otp_email')
    def test_slug_fallback_for_non_latin_name(self, _mock_send):
        res = self.client.post(URL, payload(name='!!!'), format='json')
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(Store.objects.get(owner__username='newseller').slug, 'magaza')

    @patch('api.auth_views._send_otp_email')
    def test_invalid_url_rejected_without_side_effects(self, _mock_send):
        res = self.client.post(URL, payload(instagram_url='javascript:alert(1)'), format='json')
        self.assertEqual(res.status_code, 400)
        self.assertIn('instagram_url', res.json())
        self.assertEqual(User.objects.count(), 0)

    @patch('api.auth_views._send_otp_email')
    def test_over_length_fields_rejected_without_side_effects(self, _mock_send):
        cases = {
            'name': 'n' * 256,
            'city': 'c' * 101,
            'instagram_url': 'https://instagram.com/' + 'a' * 200,
        }
        for key, value in cases.items():
            with self.subTest(field=key):
                cache.clear()
                data = payload(store_type='PHYSICAL', district='Nəsimi', address='x')
                data.update({'city': 'Bakı', key: value})
                res = self.client.post(URL, data, format='json')
                self.assertEqual(res.status_code, 400, res.content)
                self.assertIn(key, res.json())
                self.assertEqual(User.objects.count(), 0)
                self.assertEqual(Store.objects.count(), 0)

    def test_store_token_verify_removed(self):
        res = self.client.get('/api/auth/store-token-verify/?token=x')
        self.assertEqual(res.status_code, 404)


VERIFY_URL = '/api/auth/verify-email/'


class OtpSubmitsApplicationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def tearDown(self):
        cache.clear()

    def _register(self):
        with patch('api.auth_views._send_otp_email') as mock_send:
            res = self.client.post(URL, payload(), format='json')
        self.assertEqual(res.status_code, 201, res.content)
        return mock_send.call_args.kwargs['otp']

    def _verify(self, otp):
        return self.client.post(
            VERIFY_URL, {'email': 'newseller@example.com', 'otp': otp}, format='json',
        )

    def test_otp_moves_to_pending_and_creates_one_application(self):
        otp = self._register()
        res = self._verify(otp)
        self.assertEqual(res.status_code, 200, res.content)
        store = Store.objects.get(owner__username='newseller')
        self.assertEqual(store.status, Store.STATUS_PENDING)
        apps = StoreApplication.objects.filter(store=store)
        self.assertEqual(apps.count(), 1)
        self.assertEqual(apps.first().data['name'], 'Aysel Moda')

    def test_otp_never_activates_store(self):
        otp = self._register()
        self._verify(otp)
        store = Store.objects.get(owner__username='newseller')
        self.assertEqual(store.status, Store.STATUS_PENDING)
        res = APIClient().get('/api/stores/')
        data = res.json()
        items = data['results'] if isinstance(data, dict) and 'results' in data else data
        self.assertNotIn(store.slug, {i['slug'] for i in items})
        self.assertEqual(APIClient().get(f'/api/stores/{store.slug}/').status_code, 404)

    def test_second_otp_verify_does_not_duplicate_application(self):
        otp = self._register()
        self.assertEqual(self._verify(otp).status_code, 200)
        # Resend is refused once verified, so issue a fresh code directly to
        # simulate a second valid OTP arriving for the same user.
        user = User.objects.get(username='newseller')
        EmailVerification.objects.create(
            user=user, email=user.email, otp_hash=make_password('654321'),
            expires_at=timezone.now() + timedelta(minutes=10),
        )
        otp2 = '654321'
        self.assertEqual(self._verify(otp2).status_code, 200)
        self.assertEqual(StoreApplication.objects.count(), 1)
        store = Store.objects.get(owner__username='newseller')
        self.assertEqual(store.status, Store.STATUS_PENDING)

    def test_legacy_invited_store_not_activated_by_otp(self):
        otp = self._register()
        Store.objects.filter(owner__username='newseller').update(status=Store.STATUS_INVITED)
        self.assertEqual(self._verify(otp).status_code, 200)
        store = Store.objects.get(owner__username='newseller')
        self.assertEqual(store.status, Store.STATUS_INVITED)
        self.assertEqual(StoreApplication.objects.count(), 0)
