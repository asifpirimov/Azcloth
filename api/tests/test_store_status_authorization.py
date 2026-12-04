"""
Stage 0: Store.status authorization on PATCH /api/seller/store/.

Sellers may only HIDE their own ACTIVE store (ACTIVE -> INACTIVE). Activation
is an admin-only transition (admin activate, or the invite OTP verification
flow which the Founder accepted as prior admin approval).

All tests run against Django's isolated test database.
"""

import io
from unittest.mock import patch

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from PIL import Image
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import User
from apps.common.models import AuditLog
from apps.stores.models import Store

URL = '/api/seller/store/'
ADMIN_ACTIVATE_MSG = 'Mağazanı yalnız admin aktivləşdirə bilər.'


def make_image_file(name='logo.png'):
    buf = io.BytesIO()
    Image.new('RGB', (20, 20), color=(10, 20, 30)).save(buf, format='PNG')
    buf.seek(0)
    return SimpleUploadedFile(name, buf.read(), content_type='image/png')


def make_user(username, role, **extra):
    return User.objects.create_user(
        username=username,
        email=f'{username}@example.com',
        password='StrongPass123!',
        role=role,
        is_email_verified=True,
        is_active=True,
        **extra,
    )


def auth_client(user):
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {RefreshToken.for_user(user).access_token}')
    return client


class StoreStatusBase(TestCase):
    def setUp(self):
        cache.clear()
        self.seller = make_user('st_seller', User.ROLE_SELLER)
        self.store = Store.objects.create(
            owner=self.seller, name='Status Store', slug='status-store', status=Store.STATUS_ACTIVE,
        )
        self.client_s = auth_client(self.seller)

    def set_status(self, value):
        Store.objects.filter(pk=self.store.pk).update(status=value)
        self.store.refresh_from_db()

    def current_status(self):
        self.store.refresh_from_db()
        return self.store.status


class SellerCannotActivateTests(StoreStatusBase):
    def test_inactive_to_active_is_forbidden(self):
        self.set_status(Store.STATUS_INACTIVE)
        res = self.client_s.patch(URL, {'status': 'ACTIVE'}, format='json')
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json().get('error'), ADMIN_ACTIVATE_MSG)
        self.assertEqual(self.current_status(), Store.STATUS_INACTIVE)

    def test_active_to_active_is_forbidden(self):
        res = self.client_s.patch(URL, {'status': 'ACTIVE'}, format='json')
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json().get('error'), ADMIN_ACTIVATE_MSG)
        self.assertEqual(self.current_status(), Store.STATUS_ACTIVE)

    def test_active_case_and_whitespace_variants_forbidden(self):
        self.set_status(Store.STATUS_INACTIVE)
        for value in ['active', ' ACTIVE ', 'Active', '\tactive\n']:
            with self.subTest(value=value):
                res = self.client_s.patch(URL, {'status': value}, format='json')
                self.assertEqual(res.status_code, 403)
                self.assertEqual(self.current_status(), Store.STATUS_INACTIVE)

    def test_activate_blocked_for_json_form_and_multipart(self):
        self.set_status(Store.STATUS_INACTIVE)
        variants = [
            ('json', lambda: self.client_s.patch(URL, {'status': 'ACTIVE'}, format='json')),
            ('multipart', lambda: self.client_s.patch(URL, {'status': 'ACTIVE'}, format='multipart')),
            ('form', lambda: self.client_s.patch(
                URL, 'status=ACTIVE', content_type='application/x-www-form-urlencoded',
            )),
        ]
        for name, call in variants:
            with self.subTest(encoding=name):
                res = call()
                self.assertEqual(res.status_code, 403)
                self.assertEqual(self.current_status(), Store.STATUS_INACTIVE)

    def test_repeated_status_keys_in_form_cannot_smuggle_activate(self):
        self.set_status(Store.STATUS_INACTIVE)
        for body in ['status=INACTIVE&status=ACTIVE', 'status=ACTIVE&status=INACTIVE']:
            with self.subTest(body=body):
                res = self.client_s.patch(URL, body, content_type='application/x-www-form-urlencoded')
                self.assertIn(res.status_code, (400, 403))
                self.assertEqual(self.current_status(), Store.STATUS_INACTIVE)

    def test_name_plus_activate_rejects_whole_request(self):
        self.set_status(Store.STATUS_INACTIVE)
        res = self.client_s.patch(URL, {'name': 'Renamed', 'status': 'ACTIVE'}, format='json')
        self.assertEqual(res.status_code, 403)
        self.store.refresh_from_db()
        self.assertEqual(self.store.name, 'Status Store')
        self.assertEqual(self.store.status, Store.STATUS_INACTIVE)

    def test_multipart_logo_plus_activate_saves_nothing(self):
        self.set_status(Store.STATUS_INACTIVE)
        res = self.client_s.patch(URL, {
            'name': 'Renamed', 'status': 'ACTIVE', 'logo': make_image_file(),
        }, format='multipart')
        self.assertEqual(res.status_code, 403)
        self.store.refresh_from_db()
        self.assertEqual(self.store.name, 'Status Store')
        self.assertFalse(self.store.logo)
        self.assertEqual(self.store.status, Store.STATUS_INACTIVE)

    def test_name_plus_invalid_status_rejects_whole_request(self):
        res = self.client_s.patch(URL, {'name': 'Renamed', 'status': 'PENDING'}, format='json')
        self.assertEqual(res.status_code, 400)
        self.store.refresh_from_db()
        self.assertEqual(self.store.name, 'Status Store')
        self.assertEqual(self.store.status, Store.STATUS_ACTIVE)


class SellerInvalidStatusValuesTests(StoreStatusBase):
    INVALID = ['PENDING', 'REJECTED', 'SUSPENDED', 'INVITED', 'CLAIMED', 'garbage', '', '   ', 123, None, True,
               ['INACTIVE'], {'v': 'INACTIVE'}]

    def _assert_unchanged_for(self, start_status):
        self.set_status(start_status)
        for value in self.INVALID + ['active', ' ACTIVE ', 'ACTIVE']:
            with self.subTest(start=start_status, value=value):
                res = self.client_s.patch(URL, {'status': value}, format='json')
                self.assertIn(res.status_code, (400, 403))
                self.assertEqual(self.current_status(), start_status)

    def test_invalid_values_rejected_from_active(self):
        self._assert_unchanged_for(Store.STATUS_ACTIVE)

    def test_invalid_values_rejected_from_inactive(self):
        self._assert_unchanged_for(Store.STATUS_INACTIVE)

    def test_non_activate_invalid_values_are_400(self):
        for value in self.INVALID:
            with self.subTest(value=value):
                res = self.client_s.patch(URL, {'status': value}, format='json')
                self.assertEqual(res.status_code, 400)
                self.assertEqual(self.current_status(), Store.STATUS_ACTIVE)

    def test_invalid_values_rejected_form_and_multipart(self):
        for value in ['PENDING', 'SUSPENDED', 'INVITED', 'garbage', '']:
            for fmt in ('multipart', 'form'):
                with self.subTest(value=value, fmt=fmt):
                    if fmt == 'form':
                        res = self.client_s.patch(
                            URL, f'status={value}', content_type='application/x-www-form-urlencoded',
                        )
                    else:
                        res = self.client_s.patch(URL, {'status': value}, format='multipart')
                    self.assertEqual(res.status_code, 400)
                    self.assertEqual(self.current_status(), Store.STATUS_ACTIVE)


class SellerHideStoreTests(StoreStatusBase):
    def test_active_to_inactive_allowed_and_audited(self):
        before = AuditLog.objects.count()
        res = self.client_s.patch(URL, {'status': 'INACTIVE'}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json().get('status'), Store.STATUS_INACTIVE)
        self.assertEqual(self.current_status(), Store.STATUS_INACTIVE)
        self.assertEqual(AuditLog.objects.count(), before + 1)
        log = AuditLog.objects.latest('id')
        self.assertEqual(log.action, 'seller_hide_store')
        self.assertEqual(log.actor, self.seller)
        self.assertEqual(log.target_type, 'Store')
        self.assertEqual(log.target_id, str(self.store.id))

    def test_hide_works_for_form_and_multipart(self):
        for fmt in ('multipart', 'form'):
            with self.subTest(fmt=fmt):
                self.set_status(Store.STATUS_ACTIVE)
                if fmt == 'form':
                    res = self.client_s.patch(URL, 'status=INACTIVE', content_type='application/x-www-form-urlencoded')
                else:
                    res = self.client_s.patch(URL, {'status': 'INACTIVE'}, format='multipart')
                self.assertEqual(res.status_code, 200)
                self.assertEqual(self.current_status(), Store.STATUS_INACTIVE)

    def test_inactive_to_inactive_is_idempotent_noop(self):
        self.set_status(Store.STATUS_INACTIVE)
        before = AuditLog.objects.count()
        res = self.client_s.patch(URL, {'status': 'INACTIVE'}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.current_status(), Store.STATUS_INACTIVE)
        self.assertEqual(AuditLog.objects.count(), before)

    def test_profile_edit_without_status_still_works_when_inactive(self):
        self.set_status(Store.STATUS_INACTIVE)
        res = self.client_s.patch(URL, {'description': 'New desc'}, format='json')
        self.assertEqual(res.status_code, 200)
        self.store.refresh_from_db()
        self.assertEqual(self.store.description, 'New desc')
        self.assertEqual(self.store.status, Store.STATUS_INACTIVE)


class LockedStoreAndRoleTests(StoreStatusBase):
    def test_invited_or_suspended_store_any_patch_forbidden(self):
        for locked in (Store.STATUS_INVITED, Store.STATUS_SUSPENDED):
            for payload in ({'status': 'ACTIVE'}, {'status': 'INACTIVE'}, {'name': 'X'}, {'description': 'y'}):
                with self.subTest(status=locked, payload=payload):
                    self.set_status(locked)
                    res = self.client_s.patch(URL, payload, format='json')
                    self.assertEqual(res.status_code, 403)
                    self.store.refresh_from_db()
                    self.assertEqual(self.store.status, locked)
                    self.assertEqual(self.store.name, 'Status Store')

    def test_anonymous_gets_401(self):
        self.set_status(Store.STATUS_INACTIVE)
        res = APIClient().patch(URL, {'status': 'ACTIVE'}, format='json')
        self.assertEqual(res.status_code, 401)
        self.assertEqual(self.current_status(), Store.STATUS_INACTIVE)

    def test_buyer_gets_403(self):
        buyer = make_user('st_buyer', User.ROLE_BUYER)
        self.set_status(Store.STATUS_INACTIVE)
        res = auth_client(buyer).patch(URL, {'status': 'ACTIVE'}, format='json')
        self.assertEqual(res.status_code, 403)
        self.assertEqual(self.current_status(), Store.STATUS_INACTIVE)

    def test_seller_b_only_affects_own_store(self):
        seller_b = make_user('st_seller_b', User.ROLE_SELLER)
        store_b = Store.objects.create(owner=seller_b, name='Store B', slug='store-b', status=Store.STATUS_ACTIVE)
        self.set_status(Store.STATUS_INACTIVE)
        client_b = auth_client(seller_b)

        # Attempted activation by B never touches A (and is refused for B's own store too).
        res = client_b.patch(URL, {'status': 'ACTIVE', 'name': 'Pwned'}, format='json')
        self.assertEqual(res.status_code, 403)
        # B hiding acts on B's own store only.
        res = client_b.patch(URL, {'status': 'INACTIVE'}, format='json')
        self.assertEqual(res.status_code, 200)

        self.store.refresh_from_db()
        store_b.refresh_from_db()
        self.assertEqual(self.store.status, Store.STATUS_INACTIVE)
        self.assertEqual(self.store.name, 'Status Store')
        self.assertEqual(store_b.status, Store.STATUS_INACTIVE)
        self.assertEqual(store_b.name, 'Store B')


class AdminAndInviteFlowPreservedTests(StoreStatusBase):
    def setUp(self):
        super().setUp()
        self.admin = make_user('st_admin', User.ROLE_ADMIN)
        self.client_a = auth_client(self.admin)

    def test_admin_activate_from_inactive_and_suspended(self):
        for start in (Store.STATUS_INACTIVE, Store.STATUS_SUSPENDED):
            with self.subTest(start=start):
                self.set_status(start)
                res = self.client_a.post(f'/api/admin/stores/{self.store.id}/status/', {'action': 'activate'}, format='json')
                self.assertEqual(res.status_code, 200)
                self.assertEqual(self.current_status(), Store.STATUS_ACTIVE)

    def test_admin_suspend_still_works(self):
        res = self.client_a.post(
            f'/api/admin/stores/{self.store.id}/status/', {'action': 'suspend', 'reason': 'Policy'}, format='json',
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.current_status(), Store.STATUS_SUSPENDED)

    @patch('api.auth_views._send_otp_email')
    def test_invite_register_verify_activates_store(self, mock_send):
        anon = APIClient()
        reg = anon.post('/api/auth/store-register/', {
            'username': 'invite_flow_seller',
            'email': 'invite_flow_seller@example.com',
            'password': 'StrongPassword123!',
            'first_name': 'Invite', 'last_name': 'Seller', 'terms_accepted': True,
            'name': 'Invite Flow Shop', 'whatsapp_number': '050 123 45 67', 'store_type': 'ONLINE',
        }, format='json')
        self.assertEqual(reg.status_code, 201)
        store = Store.objects.get(name='Invite Flow Shop')
        self.assertEqual(store.status, Store.STATUS_PENDING_EMAIL)
        # Fixture: VerifyEmailView still activates INVITED stores (changes in Task 4).
        Store.objects.filter(pk=store.pk).update(status=Store.STATUS_INVITED)

        otp = mock_send.call_args.kwargs['otp']
        ver = anon.post('/api/auth/verify-email/', {
            'email': 'invite_flow_seller@example.com', 'otp': otp,
        }, format='json')
        self.assertEqual(ver.status_code, 200)
        store.refresh_from_db()
        self.assertEqual(store.status, Store.STATUS_ACTIVE)


class PublicVisibilityTests(StoreStatusBase):
    def _public_slugs(self):
        res = APIClient().get('/api/stores/')
        self.assertEqual(res.status_code, 200)
        data = res.json()
        items = data['results'] if isinstance(data, dict) and 'results' in data else data
        return {item['slug'] for item in items}

    def test_active_listed_inactive_hidden(self):
        self.assertIn('status-store', self._public_slugs())
        self.client_s.patch(URL, {'status': 'INACTIVE'}, format='json')
        self.assertNotIn('status-store', self._public_slugs())
        self.assertEqual(APIClient().get('/api/stores/status-store/').status_code, 404)


class HideRaceWithAdminSuspendTests(StoreStatusBase):
    """QA finding: a hide racing an admin suspend must not undo the suspension."""

    def test_hide_does_not_overwrite_concurrent_admin_suspend(self):
        from django.db.models.query import QuerySet

        stale = Store.objects.get(pk=self.store.pk)  # what the view read: ACTIVE
        self.assertEqual(stale.status, Store.STATUS_ACTIVE)
        # Admin suspends between the seller's read and the seller's write.
        Store.objects.filter(pk=self.store.pk).update(
            status=Store.STATUS_SUSPENDED, suspension_reason='admin',
        )
        real_first = QuerySet.first

        def first_returning_stale(qs):
            if qs.model is Store:
                return stale
            return real_first(qs)

        before = AuditLog.objects.filter(action='seller_hide_store').count()
        with patch.object(QuerySet, 'first', first_returning_stale):
            res = self.client_s.patch(URL, {'status': 'INACTIVE'}, format='json')
        self.assertIn(res.status_code, (403, 409), res.content)
        self.assertEqual(self.current_status(), Store.STATUS_SUSPENDED)
        self.assertEqual(AuditLog.objects.filter(action='seller_hide_store').count(), before)


class AdminActivateGuardTests(StoreStatusBase):
    """Admin reactivation: only INACTIVE/SUSPENDED -> ACTIVE; never overwrites other fields."""

    STATUS_URL = '/api/admin/stores/{}/status/'

    def setUp(self):
        super().setUp()
        self.admin = make_user('guard_admin', User.ROLE_ADMIN)
        self.client_a = auth_client(self.admin)

    def _activate(self, client=None):
        return (client or self.client_a).post(self.STATUS_URL.format(self.store.id), {'action': 'activate'}, format='json')

    def test_inactive_store_reactivated_and_audited(self):
        self.set_status(Store.STATUS_INACTIVE)
        before = AuditLog.objects.filter(action='activate_store').count()
        res = self._activate()
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.json()['status'], Store.STATUS_ACTIVE)
        self.assertEqual(self.current_status(), Store.STATUS_ACTIVE)
        self.assertEqual(AuditLog.objects.filter(action='activate_store').count(), before + 1)
        log = AuditLog.objects.filter(action='activate_store').latest('id')
        self.assertEqual(log.actor, self.admin)
        self.assertEqual(log.target_id, str(self.store.id))

    def test_suspended_store_reactivated_and_reason_cleared(self):
        Store.objects.filter(pk=self.store.pk).update(status=Store.STATUS_SUSPENDED, suspension_reason='Policy')
        res = self._activate()
        self.assertEqual(res.status_code, 200, res.content)
        self.store.refresh_from_db()
        self.assertEqual(self.store.status, Store.STATUS_ACTIVE)
        self.assertEqual(self.store.suspension_reason, '')

    def test_invited_store_cannot_be_activated_by_admin(self):
        """Invited stores become ACTIVE only through the invite OTP flow (Founder decision K2)."""
        self.set_status(Store.STATUS_INVITED)
        before = AuditLog.objects.filter(action='activate_store').count()
        res = self._activate()
        self.assertEqual(res.status_code, 409, res.content)
        self.assertEqual(self.current_status(), Store.STATUS_INVITED)
        self.assertEqual(AuditLog.objects.filter(action='activate_store').count(), before)

    def test_already_active_store_returns_409_without_audit(self):
        before = AuditLog.objects.filter(action='activate_store').count()
        res = self._activate()
        self.assertEqual(res.status_code, 409, res.content)
        self.assertEqual(self.current_status(), Store.STATUS_ACTIVE)
        self.assertEqual(AuditLog.objects.filter(action='activate_store').count(), before)

    def test_seller_and_buyer_cannot_use_admin_activate(self):
        self.set_status(Store.STATUS_INACTIVE)
        buyer = make_user('guard_buyer', User.ROLE_BUYER)
        for client in (self.client_s, auth_client(buyer)):
            with self.subTest(client=client):
                self.assertEqual(self._activate(client).status_code, 403)
        self.assertEqual(self.current_status(), Store.STATUS_INACTIVE)

    def _with_stale_admin_read(self, new_status, call):
        """The admin view read the store, then the seller renamed it before the admin's write."""
        from django.db.models.query import QuerySet
        Store.objects.filter(pk=self.store.pk).update(status=new_status)
        stale = Store.objects.get(pk=self.store.pk)
        Store.objects.filter(pk=self.store.pk).update(name='Seller Renamed')
        real_first = QuerySet.first

        def first_returning_stale(qs):
            return stale if qs.model is Store else real_first(qs)

        with patch.object(QuerySet, 'first', first_returning_stale):
            return call()

    def test_activate_does_not_overwrite_concurrent_seller_edit(self):
        res = self._with_stale_admin_read(Store.STATUS_INACTIVE, self._activate)
        self.assertEqual(res.status_code, 200, res.content)
        self.store.refresh_from_db()
        self.assertEqual(self.store.status, Store.STATUS_ACTIVE)
        self.assertEqual(self.store.name, 'Seller Renamed')

    def test_suspend_does_not_overwrite_concurrent_seller_edit(self):
        res = self._with_stale_admin_read(
            Store.STATUS_ACTIVE,
            lambda: self.client_a.post(self.STATUS_URL.format(self.store.id),
                                       {'action': 'suspend', 'reason': 'Policy'}, format='json'),
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.store.refresh_from_db()
        self.assertEqual(self.store.status, Store.STATUS_SUSPENDED)
        self.assertEqual(self.store.name, 'Seller Renamed')


class AdminSuspendGuardTests(StoreStatusBase):
    """QA findings: suspend must not open a path from INVITED to ACTIVE; bad reasons are 400."""

    STATUS_URL = '/api/admin/stores/{}/status/'

    def setUp(self):
        super().setUp()
        self.admin = make_user('susp_admin', User.ROLE_ADMIN)
        self.client_a = auth_client(self.admin)

    def _post(self, body):
        return self.client_a.post(self.STATUS_URL.format(self.store.id), body, format='json')

    def test_invited_store_cannot_reach_active_via_suspend_then_activate(self):
        self.set_status(Store.STATUS_INVITED)
        self.assertEqual(self._post({'action': 'activate'}).status_code, 409)
        res = self._post({'action': 'suspend', 'reason': 'x'})
        self.assertEqual(res.status_code, 409, res.content)
        self.assertEqual(self.current_status(), Store.STATUS_INVITED)
        self.assertEqual(self._post({'action': 'activate'}).status_code, 409)
        self.assertEqual(self.current_status(), Store.STATUS_INVITED)
        self.assertFalse(AuditLog.objects.filter(action__in=['suspend_store', 'activate_store']).exists())

    def test_suspend_allowed_from_active_and_inactive(self):
        for start in (Store.STATUS_ACTIVE, Store.STATUS_INACTIVE):
            with self.subTest(start=start):
                self.set_status(start)
                res = self._post({'action': 'suspend', 'reason': 'Policy'})
                self.assertEqual(res.status_code, 200, res.content)
                self.assertEqual(self.current_status(), Store.STATUS_SUSPENDED)

    def test_non_string_reason_is_400_not_500(self):
        for reason in (123, None, ['x'], {'a': 1}):
            with self.subTest(reason=reason):
                res = self._post({'action': 'suspend', 'reason': reason})
                self.assertEqual(res.status_code, 400, res.content)
                self.assertEqual(self.current_status(), Store.STATUS_ACTIVE)
