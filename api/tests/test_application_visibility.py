"""No-leak guarantees: unapproved stores and admin_note never reach public or seller responses."""

from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.products.models import Product
from apps.stores.models import Store

from .test_store_status_authorization import auth_client, make_image_file, make_user

SENTINEL = 'ADMIN-NOTE-SENTINEL-XYZ'
UNAPPROVED = [Store.STATUS_PENDING_EMAIL, Store.STATUS_PENDING, Store.STATUS_REJECTED]


class VisibilityBase(TestCase):
    def setUp(self):
        cache.clear()
        self.stores = {}
        self.products = {}
        for status in [Store.STATUS_ACTIVE] + UNAPPROVED:
            key = status.lower().replace('_', '-')
            owner = make_user(f'own_{key}', User.ROLE_SELLER)
            store = Store.objects.create(
                owner=owner, name=f'Shop {key}', slug=f'shop-{key}', status=status,
                admin_note=SENTINEL,
            )
            product = Product.objects.create(
                store=store, name=f'Item {key}', slug=f'item-{key}',
                main_image=make_image_file(f'{key}.png'), status=Product.STATUS_PUBLISHED,
            )
            self.stores[status] = store
            self.products[status] = product
        self.anon = APIClient()

    def results(self, res):
        data = res.json()
        return data['results'] if isinstance(data, dict) and 'results' in data else data


class PublicListingTests(VisibilityBase):
    def test_store_list_only_active(self):
        res = self.anon.get('/api/stores/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual([s['slug'] for s in self.results(res)], ['shop-active'])

    def test_store_detail_404_for_unapproved(self):
        self.assertEqual(self.anon.get('/api/stores/shop-active/').status_code, 200)
        for status in UNAPPROVED:
            slug = self.stores[status].slug
            self.assertEqual(self.anon.get(f'/api/stores/{slug}/').status_code, 404, slug)

    def test_product_list_only_active_store_products(self):
        res = self.anon.get('/api/products/')
        self.assertEqual([p['slug'] for p in self.results(res)], ['item-active'])

    def test_product_detail_404_for_unapproved(self):
        self.assertEqual(self.anon.get('/api/products/item-active/').status_code, 200)
        for status in UNAPPROVED:
            slug = self.products[status].slug
            self.assertEqual(self.anon.get(f'/api/products/{slug}/').status_code, 404, slug)

    def test_product_search_only_active(self):
        res = self.anon.get('/api/products/', {'search': 'Item'})
        self.assertEqual([p['slug'] for p in self.results(res)], ['item-active'])
        for status in UNAPPROVED:
            res = self.anon.get('/api/products/', {'search': self.products[status].name})
            self.assertEqual(self.results(res), [], status)

    def test_sitemap_data_only_active(self):
        data = self.anon.get('/api/sitemap-data/').json()
        self.assertEqual([s['slug'] for s in data['stores']], ['shop-active'])
        self.assertEqual([p['slug'] for p in data['products']], ['item-active'])

    def test_reports_only_for_active(self):
        reporter = auth_client(make_user('reporter', User.ROLE_BUYER))
        for status in UNAPPROVED:
            res = reporter.post(
                f'/api/stores/{self.stores[status].pk}/report/',
                {'reason': 'spam', 'description': 'x'}, format='json',
            )
            self.assertEqual(res.status_code, 404, status)
            res = reporter.post(
                f'/api/products/{self.products[status].slug}/report/',
                {'reason': 'spam', 'description': 'x'}, format='json',
            )
            self.assertEqual(res.status_code, 404, status)
        res = reporter.post(
            f'/api/stores/{self.stores[Store.STATUS_ACTIVE].pk}/report/',
            {'reason': 'spam', 'description': 'x'}, format='json',
        )
        self.assertEqual(res.status_code, 201)


class AdminNoteNeverLeaksTests(VisibilityBase):
    def assertNoSentinel(self, res, label):
        self.assertNotIn(SENTINEL, res.content.decode('utf-8'), label)
        self.assertNotIn('admin_note', res.content.decode('utf-8'), label)

    def test_public_endpoints(self):
        for path in [
            '/api/stores/', '/api/stores/shop-active/', '/api/products/',
            '/api/products/item-active/', '/api/sitemap-data/', '/api/categories/',
        ]:
            res = self.anon.get(path)
            self.assertEqual(res.status_code, 200, path)
            self.assertNoSentinel(res, path)

    def test_seller_endpoints(self):
        for status, store in self.stores.items():
            client = auth_client(store.owner)
            for path in ['/api/seller/store/', '/api/seller/products/', '/api/seller/statistics/', '/api/auth/profile/']:
                res = client.get(path)
                self.assertIn(res.status_code, (200, 403), f'{status} {path}')
                self.assertNoSentinel(res, f'{status} {path}')
            res = client.patch('/api/seller/store/', {'description': 'ok'}, format='json')
            self.assertNoSentinel(res, f'{status} PATCH seller/store')

    def test_store_report_response_has_no_admin_note(self):
        reporter = auth_client(make_user('reporter2', User.ROLE_BUYER))
        res = reporter.post(
            f'/api/stores/{self.stores[Store.STATUS_ACTIVE].pk}/report/',
            {'reason': 'spam', 'description': 'x'}, format='json',
        )
        self.assertEqual(res.status_code, 201)
        self.assertNoSentinel(res, 'store report')
