"""Optional personal support phone: owner + authorised admins only, never public or store-facing."""

from unittest.mock import patch

from django.contrib.auth.models import Permission
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from api.serializers import ProductReportSerializer, StoreReportSerializer
from api.validators import AZ_CONTACT_PHONE_ERROR
from apps.accounts.models import User
from apps.products.models import Product, ProductReport, ProductReview
from apps.stores.applications import submit_application
from apps.stores.models import Store, StoreReport

from .test_store_status_authorization import make_image_file, make_user

PROFILE = '/api/auth/profile/'
LOGIN = '/api/auth/login/'
PASSWORD = 'StrongPass123!'
PHONE = '994709988776'
# Local part: catches the number in any format (994…, 0…, +994 …).
PHONE_DIGITS = '709988776'
PERM = 'accounts.view_support_phone'


def api_client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def grant_view_phone(user):
    user.user_permissions.add(Permission.objects.get(codename='view_support_phone', content_type__app_label='accounts'))
    return User.objects.get(pk=user.pk)  # drop the cached permission set


def detail(store_id):
    return f'/api/admin/applications/{store_id}/'


class ProfileTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = make_user('ph_buyer', User.ROLE_BUYER, first_name='Köhnə', support_phone=PHONE)
        self.client_u = api_client(self.user)

    def reload(self):
        return User.objects.get(pk=self.user.pk)

    def test_profile_get_includes_own_phone(self):
        res = self.client_u.get(PROFILE)
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.json()['support_phone'], PHONE)

        other = make_user('ph_nophone', User.ROLE_BUYER)
        res = api_client(other).get(PROFILE)
        self.assertEqual(res.json()['support_phone'], '')

    def test_set_phone_normalises(self):
        for raw, expected in (('050 123 45 67', '994501234567'), ('+994 55 765 43 21', '994557654321')):
            res = self.client_u.patch(PROFILE, {'support_phone': raw}, format='json')
            self.assertEqual(res.status_code, 200, res.content)
            self.assertEqual(res.json()['support_phone'], expected)
            self.assertEqual(self.reload().support_phone, expected)

    def test_invalid_phone_rejected_and_nothing_saved(self):
        res = self.client_u.patch(PROFILE, {'support_phone': '12345', 'first_name': 'Yeni'}, format='json')
        self.assertEqual(res.status_code, 400, res.content)
        self.assertEqual(res.json(), {'error': AZ_CONTACT_PHONE_ERROR})
        user = self.reload()
        self.assertEqual(user.support_phone, PHONE)
        self.assertEqual(user.first_name, 'Köhnə')

    def test_invalid_phone_types_rejected(self):
        for bad in (['994501234567'], {'a': 1}, 12345, True):
            res = self.client_u.patch(PROFILE, {'support_phone': bad}, format='json')
            self.assertEqual(res.status_code, 400, (bad, res.content))
        self.assertEqual(self.reload().support_phone, PHONE)

    def test_clear_phone_with_empty_and_null(self):
        for empty in ('', None):
            User.objects.filter(pk=self.user.pk).update(support_phone=PHONE)
            res = self.client_u.patch(PROFILE, {'support_phone': empty}, format='json')
            self.assertEqual(res.status_code, 200, res.content)
            self.assertEqual(res.json()['support_phone'], '')
            self.assertEqual(self.reload().support_phone, '')

    def test_patch_without_phone_keeps_it(self):
        res = self.client_u.patch(PROFILE, {'first_name': 'Yeni'}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(self.reload().support_phone, PHONE)


class AdminDetailTests(TestCase):
    def setUp(self):
        cache.clear()
        self.seller = make_user('ph_seller', User.ROLE_SELLER, support_phone=PHONE)
        self.store = Store.objects.create(
            owner=self.seller, name='Phone Store', slug='phone-store', status=Store.STATUS_PENDING,
            store_type=Store.TYPE_PHYSICAL, city='Bakı', district='Nəsimi', address='Nizami 1',
            whatsapp_number='994501234567',
        )
        submit_application(self.store, self.seller)

    def get_store(self, user):
        res = api_client(user).get(detail(self.store.id))
        self.assertEqual(res.status_code, 200, res.content)
        return res.json()['store'], res

    def test_admin_detail_shows_phone_for_superuser(self):
        su = User.objects.create_superuser('ph_su', 'su@example.com', PASSWORD)
        store, _ = self.get_store(su)
        self.assertEqual(store['owner_support_phone'], PHONE)

    def test_admin_detail_shows_phone_for_admin_with_perm(self):
        admin = grant_view_phone(make_user('ph_admin_p', User.ROLE_ADMIN))
        self.assertTrue(admin.has_perm(PERM))
        store, _ = self.get_store(admin)
        self.assertEqual(store['owner_support_phone'], PHONE)

    def test_admin_detail_hides_phone_without_perm(self):
        admin = make_user('ph_admin', User.ROLE_ADMIN, is_staff=True)
        store, res = self.get_store(admin)
        self.assertNotIn('owner_support_phone', store)
        self.assertNotIn(PHONE_DIGITS, res.content.decode())

    def test_admin_detail_forbidden_for_seller_and_buyer(self):
        buyer = grant_view_phone(make_user('ph_buyer2', User.ROLE_BUYER))
        for user in (self.seller, buyer):
            res = api_client(user).get(detail(self.store.id))
            self.assertEqual(res.status_code, 403, user.username)
            self.assertNotIn(PHONE_DIGITS, res.content.decode())

    def test_admin_list_never_includes_phone(self):
        su = User.objects.create_superuser('ph_su2', 'su2@example.com', PASSWORD)
        for status in ('PENDING', 'REJECTED', 'APPROVED'):
            res = api_client(su).get('/api/admin/applications/', {'status': status})
            self.assertEqual(res.status_code, 200, res.content)
            self.assertNotIn(PHONE_DIGITS, res.content.decode())
            self.assertNotIn('support_phone', res.content.decode())

    def test_application_snapshot_never_includes_phone(self):
        su = User.objects.create_superuser('ph_su3', 'su3@example.com', PASSWORD)
        _, res = self.get_store(su)
        for entry in res.json()['history']:
            self.assertNotIn(PHONE_DIGITS, str(entry['data']))


class NoLeakTests(TestCase):
    def setUp(self):
        cache.clear()
        self.owner = make_user('ph_owner', User.ROLE_SELLER, support_phone='994551112233')
        self.store = Store.objects.create(
            owner=self.owner, name='Leak Store', slug='leak-store', status=Store.STATUS_ACTIVE,
            whatsapp_number='994501234567',
        )
        self.product = Product.objects.create(
            store=self.store, name='Leak Item', slug='leak-item',
            main_image=make_image_file('leak.png'), status=Product.STATUS_PUBLISHED,
        )
        self.buyer = make_user('ph_buyer3', User.ROLE_BUYER, support_phone=PHONE)
        self.anon = APIClient()

    def assert_no_phone(self, res, label):
        self.assertLess(res.status_code, 300, (label, res.content))
        body = res.content.decode()
        self.assertNotIn(PHONE_DIGITS, body, label)
        self.assertNotIn('551112233', body, label)  # store owner's own phone
        self.assertNotIn('support_phone', body, label)

    def test_no_leak_public_endpoints(self):
        res = api_client(self.buyer).post(
            f'/api/products/{self.product.slug}/reviews/', {'rating': 5, 'comment': 'Əla'}, format='json',
        )
        self.assert_no_phone(res, 'review create')
        self.assertEqual(ProductReview.objects.filter(user=self.buyer).count(), 1)

        for url in (
            '/api/stores/', f'/api/stores/{self.store.slug}/',
            '/api/products/', f'/api/products/{self.product.slug}/',
            '/api/sitemap-data/', f'/api/products/{self.product.slug}/reviews/',
        ):
            self.assert_no_phone(self.anon.get(url), url)
            self.assert_no_phone(api_client(self.owner).get(url), f'owner {url}')

    def test_no_leak_auth_and_store_facing(self):
        res = APIClient().post(LOGIN, {'username': self.buyer.username, 'password': PASSWORD}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.assert_no_phone(res, 'login')
        self.assertNotIn('support_phone', res.json()['user'])

        self.assert_no_phone(api_client(self.owner).get('/api/seller/store/'), 'seller store')

        res = api_client(self.buyer).post(
            f'/api/stores/{self.store.pk}/report/', {'reason': 'Saxta', 'description': 'x'}, format='json',
        )
        self.assert_no_phone(res, 'store report create')
        res = api_client(self.buyer).post(
            f'/api/products/{self.product.slug}/report/', {'reason': 'Saxta', 'description': 'x'}, format='json',
        )
        self.assert_no_phone(res, 'product report create')

        # No store-facing report endpoint exists; reports are admin-only. Assert on the
        # serializers that would carry the reporter to any consumer.
        store_report = StoreReport.objects.get(user=self.buyer)
        product_report = ProductReport.objects.get(reporter=self.buyer)
        self.assertNotIn('support_phone', StoreReportSerializer(store_report).data['user'])
        self.assertNotIn('support_phone', ProductReportSerializer(product_report).data['reporter'])
        self.assertNotIn(PHONE_DIGITS, str(StoreReportSerializer(store_report).data))
        self.assertNotIn(PHONE_DIGITS, str(ProductReportSerializer(product_report).data))

        # Admin report lists (ADMIN role without the permission) also omit it.
        admin = make_user('ph_admin_r', User.ROLE_ADMIN)
        self.assert_no_phone(api_client(admin).get('/api/admin/reports/'), 'admin store reports')
        self.assert_no_phone(api_client(admin).get('/api/admin/product-reports/'), 'admin product reports')


class DjangoAdminTests(TestCase):
    def setUp(self):
        self.target = make_user('ph_target', User.ROLE_BUYER, support_phone=PHONE)
        self.change_url = f'/django-admin/accounts/user/{self.target.pk}/change/'
        self.list_url = '/django-admin/accounts/user/'

    def staff_without_perm(self):
        staff = make_user('ph_staff', User.ROLE_ADMIN, is_staff=True)
        staff.user_permissions.add(*Permission.objects.filter(
            content_type__app_label='accounts', codename__in=['view_user', 'change_user'],
        ))
        staff = User.objects.get(pk=staff.pk)
        self.assertFalse(staff.has_perm(PERM))
        self.client.force_login(staff)
        return staff

    def test_django_admin_shows_phone_with_perm(self):
        su = User.objects.create_superuser('ph_su4', 'su4@example.com', PASSWORD)
        self.client.force_login(su)
        for url in (self.change_url, self.list_url):
            res = self.client.get(url)
            self.assertEqual(res.status_code, 200, url)
            self.assertIn(PHONE_DIGITS, res.content.decode(), url)
        res = self.client.get(self.change_url)
        self.assertContains(res, 'name="role"')
        self.assertContains(res, 'name="is_email_verified"')
        self.assertContains(res, 'name="support_phone"')

    def test_django_admin_hides_phone_without_perm(self):
        self.staff_without_perm()
        for url in (self.change_url, self.list_url):
            res = self.client.get(url)
            self.assertEqual(res.status_code, 200, url)
            body = res.content.decode()
            self.assertNotIn(PHONE_DIGITS, body, url)
            self.assertNotIn('support_phone', body, url)
        res = self.client.get(self.change_url)
        self.assertContains(res, 'name="role"')

    def test_django_admin_save_without_perm_keeps_phone(self):
        self.staff_without_perm()
        data = {
            'username': self.target.username, 'email': self.target.email, 'first_name': 'Dəyişdi',
            'last_name': '', 'is_active': 'on', 'role': User.ROLE_BUYER,
            'date_joined_0': '2026-12-05', 'date_joined_1': '10:00:00',
            'support_phone': '994501111111',  # ignored: not a form field for this user
        }
        res = self.client.post(self.change_url, data)
        errors = res.context['adminform'].form.errors if res.context and 'adminform' in res.context else None
        self.assertEqual(res.status_code, 302, errors)
        target = User.objects.get(pk=self.target.pk)
        self.assertEqual(target.first_name, 'Dəyişdi')
        self.assertEqual(target.support_phone, PHONE)

    def admin_post_data(self, phone):
        return {
            'username': self.target.username, 'email': self.target.email, 'first_name': '',
            'last_name': '', 'is_active': 'on', 'role': User.ROLE_BUYER,
            'date_joined_0': '2026-12-05', 'date_joined_1': '10:00:00',
            'support_phone': phone,
        }

    def test_django_admin_save_normalises_phone(self):
        su = User.objects.create_superuser('ph_su5', 'su5@example.com', PASSWORD)
        self.client.force_login(su)
        res = self.client.post(self.change_url, self.admin_post_data('050 123 45 67'))
        errors = res.context['adminform'].form.errors if res.context and 'adminform' in res.context else None
        self.assertEqual(res.status_code, 302, errors)
        self.assertEqual(User.objects.get(pk=self.target.pk).support_phone, '994501234567')

    def test_django_admin_save_rejects_invalid_phone(self):
        su = User.objects.create_superuser('ph_su6', 'su6@example.com', PASSWORD)
        self.client.force_login(su)
        res = self.client.post(self.change_url, self.admin_post_data('12345'))
        self.assertEqual(res.status_code, 200)
        self.assertIn('support_phone', res.context['adminform'].form.errors)
        self.assertEqual(User.objects.get(pk=self.target.pk).support_phone, PHONE)

    def test_django_admin_add_page_renders(self):
        su = User.objects.create_superuser('ph_su7', 'su7@example.com', PASSWORD)
        self.client.force_login(su)
        self.assertEqual(self.client.get('/django-admin/accounts/user/add/').status_code, 200)

    def test_django_admin_lookup_by_phone_refused_without_perm(self):
        self.staff_without_perm()
        res = self.client.get(self.list_url, {'support_phone__startswith': '99470'})
        self.assertNotEqual(res.status_code, 200)
        self.assertNotIn(PHONE_DIGITS, res.content.decode())
        res = self.client.get(self.list_url, {'q': PHONE_DIGITS})
        self.assertEqual(res.status_code, 200)
        self.assertNotIn('ph_target', res.content.decode())


class AuthResponseNoLeakTests(TestCase):
    """verify-email and Google login return UserSerializer, which must not expose the phone."""

    def setUp(self):
        cache.clear()

    def assert_clean(self, res):
        self.assertEqual(res.status_code, 200, res.content)
        body = res.content.decode()
        self.assertNotIn(PHONE_DIGITS, body)
        self.assertNotIn('support_phone', body)

    @patch('api.auth_views._send_otp_email')
    def test_verify_email_response_has_no_phone(self, mock_send):
        client = APIClient()
        res = client.post('/api/auth/register/', {
            'username': 'ph_otp', 'email': 'ph_otp@example.com', 'password': PASSWORD,
            'password2': PASSWORD, 'role': User.ROLE_BUYER,
        }, format='json')
        self.assertIn(res.status_code, (200, 201), res.content)
        User.objects.filter(username='ph_otp').update(support_phone=PHONE)
        otp = mock_send.call_args.kwargs['otp']
        res = client.post('/api/auth/verify-email/', {'email': 'ph_otp@example.com', 'otp': otp}, format='json')
        self.assert_clean(res)

    @patch('api.auth_views.id_token.verify_oauth2_token')
    def test_google_login_response_has_no_phone(self, mock_verify):
        make_user('ph_google', User.ROLE_BUYER, support_phone=PHONE)
        mock_verify.return_value = {'email': 'ph_google@example.com', 'email_verified': True}
        res = APIClient().post('/api/auth/google/', {'token': 'valid-token'}, format='json')
        self.assert_clean(res)
