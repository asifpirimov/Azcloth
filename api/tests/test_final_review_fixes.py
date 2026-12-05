"""Final branch review fixes: every verification route submits the application,
approve fails closed, and scheme-less social links are accepted."""

from unittest.mock import patch

from django.core.cache import cache
from django.db.models.query import QuerySet
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.stores.applications import submit_application
from apps.stores.models import Store, StoreApplication

from .test_open_store_registration import URL as REGISTER_URL, payload
from .test_store_status_authorization import auth_client, make_user

RESET_REQUEST = '/api/auth/password-reset/request/'
RESET_CONFIRM = '/api/auth/password-reset/confirm/'
GOOGLE = '/api/auth/google/'
SELLER_STORE = '/api/seller/store/'
EMAIL = 'newseller@example.com'


class Base(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def tearDown(self):
        cache.clear()

    def register(self, **over):
        with patch('api.auth_views._send_otp_email'):
            res = self.client.post(REGISTER_URL, payload(**over), format='json')
        self.assertEqual(res.status_code, 201, res.content)
        cache.clear()
        return User.objects.get(email=EMAIL)

    def assert_promoted_once(self, user):
        store = Store.objects.get(owner=user)
        self.assertEqual(store.status, Store.STATUS_PENDING)
        apps = StoreApplication.objects.filter(store=store)
        self.assertEqual(apps.count(), 1)
        self.assertEqual(apps.get().decision, StoreApplication.DECISION_PENDING)
        return store


class PromoteVerifiedSellerTests(Base):
    def test_helper_is_idempotent(self):
        from apps.stores.applications import promote_verified_seller
        user = self.register()
        self.assertEqual(Store.objects.get(owner=user).status, Store.STATUS_PENDING_EMAIL)
        promote_verified_seller(user)
        promote_verified_seller(user)
        self.assert_promoted_once(user)

    def test_helper_ignores_other_statuses(self):
        from apps.stores.applications import promote_verified_seller
        user = self.register()
        for value in (Store.STATUS_INVITED, Store.STATUS_REJECTED, Store.STATUS_ACTIVE):
            with self.subTest(status=value):
                Store.objects.filter(owner=user).update(status=value)
                promote_verified_seller(user)
                self.assertEqual(Store.objects.get(owner=user).status, value)
                self.assertEqual(StoreApplication.objects.count(), 0)


class PasswordResetPromotesTests(Base):
    def reset(self):
        with patch('api.auth_views._send_otp_email') as mock_send:
            res = self.client.post(RESET_REQUEST, {'email': EMAIL}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        otp = mock_send.call_args.kwargs['otp']
        return self.client.post(RESET_CONFIRM, {
            'email': EMAIL, 'otp': otp, 'new_password': 'AnotherStrong123!',
        }, format='json')

    def test_password_reset_confirm_submits_application(self):
        user = self.register()
        res = self.reset()
        self.assertEqual(res.status_code, 200, res.content)
        user.refresh_from_db()
        self.assertTrue(user.is_email_verified)
        self.assert_promoted_once(user)

    def test_second_password_reset_does_not_duplicate(self):
        user = self.register()
        self.assertEqual(self.reset().status_code, 200)
        cache.clear()
        self.assertEqual(self.reset().status_code, 200)
        self.assert_promoted_once(user)


class GoogleLoginPromotesTests(Base):
    def google(self):
        with patch('api.auth_views.id_token.verify_oauth2_token',
                   return_value={'email': EMAIL, 'email_verified': True}):
            return self.client.post(GOOGLE, {'token': 'fake'}, format='json')

    def test_google_login_submits_application(self):
        user = self.register()
        res = self.google()
        self.assertEqual(res.status_code, 200, res.content)
        user.refresh_from_db()
        self.assertTrue(user.is_email_verified)
        self.assert_promoted_once(user)

    def test_second_google_login_does_not_duplicate(self):
        user = self.register()
        self.assertEqual(self.google().status_code, 200)
        self.assertEqual(self.google().status_code, 200)
        self.assert_promoted_once(user)


class SellerStoreSelfHealTests(Base):
    def test_get_heals_verified_pending_email_store(self):
        user = self.register()
        # Simulate a row stranded by an older verification path.
        User.objects.filter(pk=user.pk).update(is_email_verified=True)
        user.refresh_from_db()
        client = auth_client(user)
        res = client.get(SELLER_STORE)
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.json()['status'], Store.STATUS_PENDING)
        self.assertEqual(len(res.json()['application']), 1)
        self.assertEqual(client.get(SELLER_STORE).status_code, 200)
        self.assert_promoted_once(user)

    def test_get_does_not_heal_unverified_user(self):
        user = self.register()
        res = auth_client(user).get(SELLER_STORE)
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.json()['status'], Store.STATUS_PENDING_EMAIL)
        self.assertEqual(StoreApplication.objects.count(), 0)


class ApproveFailsClosedTests(TestCase):
    STALE_MSG = 'Müraciətin statusu dəyişib. Səhifəni yeniləyin.'

    def setUp(self):
        cache.clear()
        self.admin = make_user('fc_admin', User.ROLE_ADMIN)
        self.seller = make_user('fc_seller', User.ROLE_SELLER)
        self.store = Store.objects.create(
            owner=self.seller, name='FC Store', slug='fc-store', status=Store.STATUS_PENDING,
            store_type=Store.TYPE_ONLINE, whatsapp_number='994501234567',
        )

    def approve(self):
        return auth_client(self.admin).post(
            f'/api/admin/applications/{self.store.pk}/decision/', {'action': 'approve'}, format='json',
        )

    def test_approve_without_pending_application_is_409_and_rolled_back(self):
        res = self.approve()
        self.assertEqual(res.status_code, 409, res.content)
        self.assertEqual(res.json()['error'], self.STALE_MSG)
        self.assertEqual(Store.objects.get(pk=self.store.pk).status, Store.STATUS_PENDING)

    def test_approve_when_application_row_update_loses_race_is_409(self):
        submit_application(self.store, self.seller)
        original_update = QuerySet.update

        def lose_race(qs, **kwargs):
            if qs.model is StoreApplication:
                return 0
            return original_update(qs, **kwargs)

        with patch('django.db.models.query.QuerySet.update', lose_race):
            res = self.approve()
        self.assertEqual(res.status_code, 409, res.content)
        self.assertEqual(Store.objects.get(pk=self.store.pk).status, Store.STATUS_PENDING)
        self.assertEqual(
            StoreApplication.objects.get(store=self.store).decision, StoreApplication.DECISION_PENDING,
        )

    def test_approve_with_pending_application_still_works(self):
        submit_application(self.store, self.seller)
        res = self.approve()
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(Store.objects.get(pk=self.store.pk).status, Store.STATUS_ACTIVE)


class SchemeLessSocialLinkTests(Base):
    def test_registration_accepts_scheme_less_links(self):
        user = self.register(
            instagram_url='instagram.com/ayselmoda',
            tiktok_url='www.tiktok.com/@ayselmoda',
            other_url='ayselmoda.az',
        )
        store = Store.objects.get(owner=user)
        self.assertEqual(store.instagram_url, 'https://instagram.com/ayselmoda')
        self.assertEqual(store.tiktok_url, 'https://www.tiktok.com/@ayselmoda')
        self.assertEqual(store.other_url, 'https://ayselmoda.az')

    def test_registration_keeps_http_scheme(self):
        user = self.register(instagram_url='http://instagram.com/x')
        self.assertEqual(Store.objects.get(owner=user).instagram_url, 'http://instagram.com/x')

    def test_unsafe_schemes_still_rejected_with_azerbaijani_label(self):
        labels = {'instagram_url': 'Instagram linki', 'tiktok_url': 'TikTok linki', 'other_url': 'Digər link'}
        for key, label in labels.items():
            for bad in ('javascript:alert(1)', 'data:text/html,x'):
                with self.subTest(field=key, value=bad):
                    cache.clear()
                    with patch('api.auth_views._send_otp_email'):
                        res = self.client.post(REGISTER_URL, payload(**{key: bad}), format='json')
                    self.assertEqual(res.status_code, 400, res.content)
                    message = res.json()[key][0]
                    self.assertTrue(message.startswith(label), message)
                    self.assertNotIn(key, message)
        self.assertEqual(User.objects.count(), 0)

    def test_seller_update_accepts_scheme_less_links(self):
        seller = make_user('link_seller', User.ROLE_SELLER)
        store = Store.objects.create(
            owner=seller, name='Link Store', slug='link-store', status=Store.STATUS_ACTIVE,
            store_type=Store.TYPE_ONLINE, whatsapp_number='994501234567',
        )
        res = auth_client(seller).patch(SELLER_STORE, {
            'instagram_url': 'instagram.com/shop',
            'tiktok_url': 'tiktok.com/@shop',
            'other_url': 'shop.az',
        }, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        store.refresh_from_db()
        self.assertEqual(store.instagram_url, 'https://instagram.com/shop')
        self.assertEqual(store.tiktok_url, 'https://tiktok.com/@shop')
        self.assertEqual(store.other_url, 'https://shop.az')

    def test_seller_update_rejects_javascript_with_azerbaijani_label(self):
        seller = make_user('link_seller2', User.ROLE_SELLER)
        Store.objects.create(
            owner=seller, name='Link Store 2', slug='link-store-2', status=Store.STATUS_ACTIVE,
            store_type=Store.TYPE_ONLINE, whatsapp_number='994501234567',
        )
        client = auth_client(seller)
        for key, label in (('instagram_url', 'Instagram linki'), ('tiktok_url', 'TikTok linki'),
                           ('other_url', 'Digər link')):
            with self.subTest(field=key):
                res = client.patch(SELLER_STORE, {key: 'javascript:alert(1)'}, format='json')
                self.assertEqual(res.status_code, 400, res.content)
                self.assertIn(label, res.content.decode())


class MalformedBodyTests(Base):
    """Non-object bodies and non-string emails are 400, never 500."""

    def test_register_array_body_is_400(self):
        res = self.client.post(REGISTER_URL, data='[1, 2]', content_type='application/json')
        self.assertEqual(res.status_code, 400, res.content)
        self.assertIn('error', res.json())

    def test_register_non_string_email_is_400(self):
        for bad in (12345, ['a@b.az'], {'e': 1}, True):
            with self.subTest(email=bad):
                cache.clear()
                res = self.client.post(REGISTER_URL, payload(email=bad), format='json')
                self.assertEqual(res.status_code, 400, res.content)
                self.assertIn('email', res.json())

    def test_decision_array_body_is_400(self):
        from .test_qa_open_registration import QABase

        class _Probe(QABase):
            def runTest(self):
                pass

        probe = _Probe()
        probe.setUp()
        _, store, _ = probe.pending_store()
        res = probe.admin_c.post(
            f'/api/admin/applications/{store.pk}/decision/', data='[1,2]',
            content_type='application/json',
        )
        self.assertEqual(res.status_code, 400, res.content)
        self.assertIn('error', res.json())


class LinkLengthAfterPrefixTests(Base):
    def setUp(self):
        super().setUp()
        self.user = make_user('lenseller', User.ROLE_SELLER)
        self.store = Store.objects.create(
            owner=self.user, name='Len', slug='len', status=Store.STATUS_ACTIVE,
            whatsapp_number='994501234567',
        )
        self.api = auth_client(self.user)

    def test_200_char_scheme_less_link_is_400_with_length_message(self):
        for key in ('instagram_url', 'tiktok_url'):
            with self.subTest(field=key):
                res = self.api.patch(SELLER_STORE, {key: 'a.az/' + 'x' * 195}, format='json')
                self.assertEqual(res.status_code, 400, res.content)
                self.assertIn('Maksimum 200 simvol ola bilər.', str(res.json()[key]))

    def test_192_char_scheme_less_link_is_accepted_with_https(self):
        raw = 'a.az/' + 'x' * 187
        self.assertEqual(len(raw), 192)
        res = self.api.patch(SELLER_STORE, {'instagram_url': raw}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.store.refresh_from_db()
        self.assertEqual(self.store.instagram_url, 'https://' + raw)
        self.assertLessEqual(len(self.store.instagram_url), 200)

    def test_registration_over_length_after_prefix_is_400(self):
        res = self.client.post(
            REGISTER_URL, payload(instagram_url='a.az/' + 'x' * 195), format='json')
        self.assertEqual(res.status_code, 400, res.content)
        self.assertIn('instagram_url', res.json())
