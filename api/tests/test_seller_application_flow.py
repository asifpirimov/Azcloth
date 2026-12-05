"""Seller side of open store registration: status view, corrections, resubmit, selling gate."""

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.products.models import Product
from apps.stores.applications import submit_application
from apps.stores.models import Store, StoreApplication

from .test_store_status_authorization import auth_client, make_image_file, make_user

URL = '/api/seller/store/'
RESUBMIT = '/api/seller/store/resubmit/'
PRODUCTS = '/api/seller/products/'
LOCKED_MSG = 'Müraciətiniz yoxlanılır. Bu müddətdə dəyişiklik etmək olmaz.'
GATE_MSG = 'Mağazanız təsdiqləndikdən sonra məhsul əlavə edə bilərsiniz.'
STALE_MSG = 'Mağazanın statusu dəyişib. Səhifəni yeniləyin.'
ONLY_REJECTED_MSG = 'Yalnız rədd edilmiş müraciət yenidən göndərilə bilər.'


class Base(TestCase):
    def setUp(self):
        cache.clear()
        self.seller = make_user('app_seller', User.ROLE_SELLER)
        self.store = Store.objects.create(
            owner=self.seller, name='App Store', slug='app-store',
            status=Store.STATUS_PENDING, store_type=Store.TYPE_PHYSICAL,
            city='Bakı', district='Nəsimi', address='Nizami 1',
            whatsapp_number='994501234567', admin_note='SECRET-NOTE',
        )
        self.client_s = auth_client(self.seller)

    def set_status(self, value):
        Store.objects.filter(pk=self.store.pk).update(status=value)
        self.store.refresh_from_db()

    def current_status(self):
        self.store.refresh_from_db()
        return self.store.status


class StatusViewTests(Base):
    def test_pending_owner_sees_status_and_history_without_admin_note(self):
        submit_application(self.store, self.seller)
        StoreApplication.objects.filter(store=self.store).update(
            decision='REJECTED', rejection_reason='Natamam',
        )
        submit_application(self.store, self.seller)
        other_owner = make_user('other_seller', User.ROLE_SELLER)
        other = Store.objects.create(owner=other_owner, name='Other', slug='other', status=Store.STATUS_PENDING)
        submit_application(other, other_owner)

        res = self.client_s.get(URL)
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body['status'], 'PENDING')
        self.assertEqual(body['store_type'], 'PHYSICAL')
        self.assertEqual(body['city'], 'Bakı')
        self.assertEqual(body['district'], 'Nəsimi')
        self.assertIn('other_url', body)
        self.assertNotIn('admin_note', body)
        self.assertNotIn('SECRET-NOTE', res.content.decode())
        apps = body['application']
        self.assertEqual(len(apps), 2)
        self.assertEqual(set(apps[0]), {'submitted_at', 'decision', 'decided_at', 'rejection_reason'})
        self.assertEqual(apps[0]['decision'], 'REJECTED')
        self.assertEqual(apps[0]['rejection_reason'], 'Natamam')
        self.assertEqual(apps[1]['decision'], 'PENDING')

    def test_online_store_address_hidden_publicly(self):
        Store.objects.filter(pk=self.store.pk).update(
            status=Store.STATUS_ACTIVE, store_type=Store.TYPE_ONLINE,
        )
        public = APIClient().get(f'/api/stores/{self.store.slug}/')
        self.assertEqual(public.status_code, 200, public.content)
        data = public.json()
        for key in ('address', 'city', 'district'):
            self.assertEqual(data[key], '')
        self.assertNotIn('admin_note', data)
        own = self.client_s.get(URL).json()
        self.assertEqual(own['address'], 'Nizami 1')
        self.assertEqual(own['city'], 'Bakı')


class PatchTests(Base):
    def test_patch_blocked_while_pending(self):
        res = self.client_s.patch(URL, {'description': 'x'}, format='json')
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json()['error'], LOCKED_MSG)

    def test_patch_blocked_while_pending_email(self):
        self.set_status(Store.STATUS_PENDING_EMAIL)
        res = self.client_s.patch(URL, {'description': 'x'}, format='json')
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json()['error'], LOCKED_MSG)
        res = self.client_s.patch(URL, {'status': 'INACTIVE'}, format='json')
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json()['error'], LOCKED_MSG)

    def test_rejected_owner_can_correct_fields(self):
        self.set_status(Store.STATUS_REJECTED)
        res = self.client_s.patch(URL, {
            'name': 'Yeni Ad', 'city': 'Gəncə', 'district': 'Mərkəz',
            'other_url': 'https://example.com/shop',
        }, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.store.refresh_from_db()
        self.assertEqual(self.store.name, 'Yeni Ad')
        self.assertEqual(self.store.city, 'Gəncə')
        self.assertEqual(self.store.other_url, 'https://example.com/shop')
        self.assertEqual(self.store.status, Store.STATUS_REJECTED)

        res = self.client_s.patch(URL, {'store_type': 'ONLINE'}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.store.refresh_from_db()
        self.assertEqual((self.store.city, self.store.district, self.store.address), ('', '', ''))

        res = self.client_s.patch(URL, {'store_type': 'BOGUS'}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertIn('store_type', res.json())

    def test_rejected_owner_status_requests(self):
        self.set_status(Store.STATUS_REJECTED)
        res = self.client_s.patch(URL, {'status': 'ACTIVE'}, format='json')
        self.assertEqual(res.status_code, 403)
        res = self.client_s.patch(URL, {'status': 'INACTIVE'}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(self.current_status(), Store.STATUS_REJECTED)

    def test_active_owner_can_edit_application_fields(self):
        self.set_status(Store.STATUS_ACTIVE)
        res = self.client_s.patch(URL, {'city': 'Sumqayıt'}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.store.refresh_from_db()
        self.assertEqual(self.store.city, 'Sumqayıt')


class ResubmitTests(Base):
    def setUp(self):
        super().setUp()
        submit_application(self.store, self.seller)
        StoreApplication.objects.filter(store=self.store).update(
            decision='REJECTED', rejection_reason='Natamam',
        )
        self.set_status(Store.STATUS_REJECTED)

    def test_resubmit_from_rejected_creates_new_snapshot_and_keeps_old(self):
        self.client_s.patch(URL, {'name': 'Düzəldilmiş'}, format='json')
        res = self.client_s.post(RESUBMIT, {}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.json(), {'status': 'PENDING'})
        self.assertEqual(self.current_status(), Store.STATUS_PENDING)
        rows = list(self.store.applications.order_by('submitted_at', 'id'))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0].decision, 'REJECTED')
        self.assertEqual(rows[0].data['name'], 'App Store')
        self.assertEqual(rows[1].decision, 'PENDING')
        self.assertEqual(rows[1].data['name'], 'Düzəldilmiş')

    def test_resubmit_rejects_when_physical_address_cleared(self):
        self.client_s.patch(URL, {'address': ''}, format='json')
        res = self.client_s.post(RESUBMIT, {}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertIn('address', res.json())
        self.assertEqual(self.current_status(), Store.STATUS_REJECTED)
        self.assertEqual(self.store.applications.count(), 1)

    def test_resubmit_only_from_rejected(self):
        for st in (Store.STATUS_PENDING, Store.STATUS_PENDING_EMAIL, Store.STATUS_ACTIVE,
                   Store.STATUS_INACTIVE, Store.STATUS_SUSPENDED, Store.STATUS_INVITED):
            self.set_status(st)
            res = self.client_s.post(RESUBMIT, {}, format='json')
            self.assertEqual(res.status_code, 400, st)
            self.assertEqual(res.json()['error'], ONLY_REJECTED_MSG)
            self.assertEqual(self.current_status(), st)
        self.assertEqual(self.store.applications.count(), 1)

    def test_resubmit_stale_status_returns_409(self):
        from unittest.mock import patch
        real = Store.objects.filter

        def racing_filter(*args, **kwargs):
            if kwargs.get('status') == Store.STATUS_REJECTED:
                Store.objects.all().update(status=Store.STATUS_SUSPENDED)
            return real(*args, **kwargs)

        with patch.object(Store.objects, 'filter', side_effect=racing_filter):
            res = self.client_s.post(RESUBMIT, {}, format='json')
        self.assertEqual(res.status_code, 409, res.content)
        self.assertEqual(res.json()['error'], STALE_MSG)
        self.assertEqual(self.store.applications.count(), 1)

    def test_owner_cannot_self_activate_any_route(self):
        self.set_status(Store.STATUS_PENDING)
        res = self.client_s.patch(URL, {'status': 'ACTIVE'}, format='json')
        self.assertEqual(res.status_code, 403)
        res = self.client_s.post(RESUBMIT, {}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(self.current_status(), Store.STATUS_PENDING)


class SellingGateTests(Base):
    def product_payload(self, **over):
        data = {
            'name': 'Köynək', 'price': '10.00', 'stock': 3, 'status': 'PUBLISHED',
            'main_image': make_image_file('p.png'),
        }
        data.update(over)
        return data

    def test_product_create_blocked_for_pending(self):
        for st in (Store.STATUS_PENDING, Store.STATUS_PENDING_EMAIL, Store.STATUS_REJECTED, Store.STATUS_INVITED):
            self.set_status(st)
            res = self.client_s.post(PRODUCTS, self.product_payload(), format='multipart')
            self.assertEqual(res.status_code, 403, st)
            self.assertIn(GATE_MSG, str(res.json()))
        self.assertEqual(Product.objects.count(), 0)

    def test_bulk_import_blocked_for_pending(self):
        f = SimpleUploadedFile('p.xlsx', b'not really xlsx')
        res = self.client_s.post(PRODUCTS + 'bulk_import/', {'file': f}, format='multipart')
        self.assertEqual(res.status_code, 403, res.content)

    def test_product_publish_blocked_for_rejected(self):
        self.set_status(Store.STATUS_ACTIVE)
        product = Product.objects.create(
            store=self.store, name='P', slug='p-draft', status=Product.STATUS_DRAFT,
            main_image=make_image_file('d.png'),
        )
        self.set_status(Store.STATUS_REJECTED)
        res = self.client_s.patch(f'{PRODUCTS}{product.pk}/', {'status': 'PUBLISHED'}, format='json')
        self.assertEqual(res.status_code, 403, res.content)
        product.refresh_from_db()
        self.assertEqual(product.status, Product.STATUS_DRAFT)
        res = self.client_s.delete(f'{PRODUCTS}{product.pk}/')
        self.assertEqual(res.status_code, 403)

    def test_active_and_inactive_can_still_sell(self):
        for st in (Store.STATUS_ACTIVE, Store.STATUS_INACTIVE):
            self.set_status(st)
            res = self.client_s.post(PRODUCTS, self.product_payload(name=f'P-{st}'), format='multipart')
            self.assertEqual(res.status_code, 201, res.content)

    def test_suspended_keeps_its_message(self):
        self.set_status(Store.STATUS_SUSPENDED)
        res = self.client_s.post(PRODUCTS, self.product_payload(), format='multipart')
        self.assertEqual(res.status_code, 403)
        self.assertIn('dayandırıldığı', str(res.json()))


class PatchDoesNotClobberStatusTests(Base):
    """Profile PATCH must write only the edited fields, never a stale status."""

    def _patch_with_stale(self, body):
        from unittest.mock import patch
        from django.db.models.query import QuerySet

        stale = Store.objects.get(pk=self.store.pk)
        real_first = QuerySet.first

        def first_returning_stale(qs):
            if qs.model is Store:
                return stale
            return real_first(qs)

        return stale, first_returning_stale, patch, QuerySet

    def test_active_patch_does_not_undo_concurrent_suspend(self):
        self.set_status(Store.STATUS_ACTIVE)
        stale, fake, patch, QuerySet = self._patch_with_stale({})
        Store.objects.filter(pk=self.store.pk).update(
            status=Store.STATUS_SUSPENDED, suspension_reason='admin',
        )
        with patch.object(QuerySet, 'first', fake):
            self.client_s.patch(URL, {'description': 'yeni'}, format='json')
        self.store.refresh_from_db()
        self.assertEqual(self.store.status, Store.STATUS_SUSPENDED)
        self.assertEqual(self.store.suspension_reason, 'admin')

    def test_rejected_patch_does_not_undo_concurrent_resubmit(self):
        self.set_status(Store.STATUS_REJECTED)
        stale, fake, patch, QuerySet = self._patch_with_stale({})
        Store.objects.filter(pk=self.store.pk).update(status=Store.STATUS_PENDING)
        with patch.object(QuerySet, 'first', fake):
            self.client_s.patch(URL, {'description': 'yeni'}, format='json')
        self.store.refresh_from_db()
        self.assertEqual(self.store.status, Store.STATUS_PENDING)
        self.assertEqual(self.store.admin_note, 'SECRET-NOTE')
