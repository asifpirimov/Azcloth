"""
Independent QA tests for the week 1 backend branch (docs/MVP_PLAN.md A1.1, A2.4,
A2.5, A2.6, A3.1, A3.2, A3.3). Written by qa-test-engineer, not the implementer.

Tests named ``test_defect_*`` reproduce confirmed defects and are expected to FAIL
until the implementation is fixed. Do not weaken them to make the suite green.
"""

from decimal import Decimal
from unittest.mock import patch

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from api.tests.test_security_and_api import BaseAzClothMixin, make_image_file, make_xlsx_file
from api.validators import normalize_az_phone
from apps.accounts.models import User
from apps.products.models import Category, Product, ProductReview, ProductVariant
from apps.stores.models import Store


def _contains_key(data, key):
    if isinstance(data, dict):
        return key in data or any(_contains_key(v, key) for v in data.values())
    if isinstance(data, list):
        return any(_contains_key(v, key) for v in data)
    return False


# ---------------------------------------------------------------------------
# A1.1 phone normalisation, adversarial inputs
# ---------------------------------------------------------------------------

class QAPhoneUnitTests(SimpleTestCase):
    def test_formats_with_separators_and_ints(self):
        self.assertEqual(normalize_az_phone('+994 (50) 123-45-67'), '994501234567')
        self.assertEqual(normalize_az_phone('994-50-123-45-67'), '994501234567')
        self.assertEqual(normalize_az_phone(501234567), '994501234567')
        self.assertEqual(normalize_az_phone(994501234567), '994501234567')

    def test_garbage_rejected(self):
        for raw in ['00994501234567', '0050', '050123456', '1' * 500, 0, True, 50.0,
                    '050.123.45.67', '٠٥٠١٢٣٤٥٦٧',
                    '０５０１２３４５６７']:
            self.assertIsNone(normalize_az_phone(raw), repr(raw))

    def test_defect_mixed_unicode_digits_must_be_rejected(self):
        # '9945012345' + ARABIC-INDIC SIX + ARABIC-INDIC SEVEN: str.isdigit() is True,
        # the prefix is ASCII '50', so the value is accepted and stored non-ASCII.
        raw = '9945012345٦٧'
        result = normalize_az_phone(raw)
        self.assertTrue(result is None or result.isascii(), repr(result))


class QAStorePatchTests(BaseAzClothMixin, TestCase):
    def setUp(self):
        cache.clear()
        self.seller = self.create_user('qa_st', 'qa_st@example.com', role=User.ROLE_SELLER)
        self.store = Store.objects.create(owner=self.seller, name='QA Store', slug='qa-store', status=Store.STATUS_ACTIVE)
        self.client_s = self.auth_client(self.seller)

    def tearDown(self):
        cache.clear()

    def test_null_and_list_phone_return_400_not_500(self):
        for value in [None, ['0501234567'], {'a': 1}]:
            res = self.client_s.patch('/api/seller/store/', {'whatsapp_number': value}, format='json')
            self.assertEqual(res.status_code, 400, (value, res.content))

    def test_int_phone_is_normalised(self):
        res = self.client_s.patch('/api/seller/store/', {'whatsapp_number': 501234567}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.store.refresh_from_db()
        self.assertEqual(self.store.whatsapp_number, '994501234567')

    def test_multipart_empty_and_long_name_rejected(self):
        for value in ['', '   ', 'N' * 256]:
            res = self.client_s.patch('/api/seller/store/', {'name': value}, format='multipart')
            self.assertEqual(res.status_code, 400, (len(value), res.content))
        self.store.refresh_from_db()
        self.assertEqual(self.store.name, 'QA Store')

    def test_invalid_field_does_not_partially_save_other_fields(self):
        res = self.client_s.patch('/api/seller/store/', {
            'description': 'changed', 'whatsapp_number': 'hello',
        }, format='multipart')
        self.assertEqual(res.status_code, 400)
        self.store.refresh_from_db()
        self.assertEqual(self.store.description, '')

    def test_suspended_and_invited_store_patch_forbidden(self):
        for st in [Store.STATUS_SUSPENDED, Store.STATUS_INVITED]:
            Store.objects.filter(pk=self.store.pk).update(status=st)
            res = self.client_s.patch('/api/seller/store/', {'name': 'X'}, format='json')
            self.assertEqual(res.status_code, 403, st)


# ---------------------------------------------------------------------------
# A2.6 publishing rules, other paths
# ---------------------------------------------------------------------------

class QAPublishingTests(BaseAzClothMixin, TestCase):
    def setUp(self):
        cache.clear()
        self.seller = self.create_user('qa_pub', 'qa_pub@example.com', role=User.ROLE_SELLER)
        self.store = Store.objects.create(owner=self.seller, name='QP', slug='qp', status=Store.STATUS_ACTIVE)
        Category.objects.create(name='Digər', slug='diger')
        self.client_s = self.auth_client(self.seller)

    def tearDown(self):
        cache.clear()

    def _product(self, status=Product.STATUS_DRAFT, price=Decimal('20.00'), image=True, slug='qp-p'):
        p = Product.objects.create(store=self.store, name='P', slug=slug, status=status,
                                   main_image=make_image_file('p.png') if image else '')
        if price is not None:
            ProductVariant.objects.create(product=p, size='M', price=price, stock=1)
        return p

    def test_defect_sub_cent_variant_price_publishes_zero_priced_product(self):
        # price '0.001' passes the "> 0" check but the column is decimal(10,2):
        # Postgres rounds it to 0.00 on write; SQLite keeps 0.001 but reads it back as 0.00.
        p = self._product(price=None)
        res = self.client_s.patch(f'/api/seller/products/{p.id}/', {
            'status': 'PUBLISHED', 'variants': '[{"size": "M", "price": "0.001", "stock": 1}]',
        }, format='multipart')
        if res.status_code == 200:
            # Re-read via the public API (the PATCH response serialises a stale prefetch).
            detail = APIClient().get(f'/api/products/{p.slug}/')
            self.assertEqual(detail.status_code, 200)
            prices = [Decimal(v['price']) for v in detail.json()['variants']]
            self.assertTrue(any(pr > 0 for pr in prices), f'published with variant prices {prices}')
        else:
            self.assertEqual(res.status_code, 400)

    def test_defect_bulk_import_sub_cent_price_creates_zero_variant(self):
        xlsx = make_xlsx_file([['Cheap', '', 'Digər', 'M', '', 1, 0.004]])
        res = self.client_s.post('/api/seller/products/bulk_import/', {'file': xlsx}, format='multipart')
        if res.status_code == 200:
            self.assertFalse(ProductVariant.objects.filter(product__store=self.store, price__lte=0).exists(),
                             'import stored a variant priced 0.00')
        else:
            self.assertEqual(res.status_code, 400)

    def test_variants_json_string_empty_list_cannot_keep_published(self):
        p = self._product(status=Product.STATUS_PUBLISHED, slug='qp-pub')
        res = self.client_s.patch(f'/api/seller/products/{p.id}/', {'variants': '[]'}, format='multipart')
        self.assertEqual(res.status_code, 400, res.content)
        self.assertTrue(p.variants.exists())

    def test_hidden_to_published_with_zero_variant_rejected(self):
        p = self._product(status=Product.STATUS_HIDDEN, price=Decimal('0.00'), slug='qp-hid')
        res = self.client_s.patch(f'/api/seller/products/{p.id}/', {'status': 'PUBLISHED'}, format='multipart')
        self.assertEqual(res.status_code, 400)
        p.refresh_from_db()
        self.assertEqual(p.status, Product.STATUS_HIDDEN)

    def test_create_published_with_sub_cent_price_rejected(self):
        res = self.client_s.post('/api/seller/products/', {
            'name': 'X', 'price': '0.001', 'stock': 1, 'status': 'PUBLISHED',
            'main_image': make_image_file('x.png'),
        }, format='multipart')
        self.assertEqual(res.status_code, 400)
        self.assertFalse(Product.objects.filter(store=self.store).exists())

    def test_bulk_import_never_publishes(self):
        xlsx = make_xlsx_file([['Imp', '', 'Digər', 'M', '', 1, 10]],
                              headers=['Name', 'Description', 'Category', 'Size', 'Color', 'Stock', 'Price'])
        res = self.client_s.post('/api/seller/products/bulk_import/', {'file': xlsx, 'status': 'PUBLISHED'}, format='multipart')
        self.assertEqual(res.status_code, 200, res.content)
        self.assertFalse(Product.objects.filter(store=self.store, status=Product.STATUS_PUBLISHED).exists())

    def test_defect_non_string_status_returns_400_not_500(self):
        p = self._product(slug='qp-list')
        res = self.client_s.patch(f'/api/seller/products/{p.id}/', {'status': ['PUBLISHED']}, format='json')
        self.assertEqual(res.status_code, 400)


# ---------------------------------------------------------------------------
# A3.3 suspended seller on every write path, slugs
# ---------------------------------------------------------------------------

class QASuspendedAndSlugTests(BaseAzClothMixin, TestCase):
    def setUp(self):
        cache.clear()
        self.seller = self.create_user('qa_sus', 'qa_sus@example.com', role=User.ROLE_SELLER)
        self.store = Store.objects.create(owner=self.seller, name='QS', slug='qs', status=Store.STATUS_ACTIVE)
        Category.objects.create(name='Digər', slug='diger')
        self.product = Product.objects.create(store=self.store, name='S', slug='qs-s', main_image=make_image_file('s.png'))
        ProductVariant.objects.create(product=self.product, size='M', price=Decimal('5'), stock=1)
        self.client_s = self.auth_client(self.seller)

    def tearDown(self):
        cache.clear()

    def test_suspended_seller_blocked_on_all_writes(self):
        Store.objects.filter(pk=self.store.pk).update(status=Store.STATUS_SUSPENDED)
        pid = self.product.id
        c = self.client_s
        self.assertEqual(c.post('/api/seller/products/', {'garbage': 1}, format='json').status_code, 403)
        self.assertEqual(c.patch(f'/api/seller/products/{pid}/', {'name': 'x'}, format='multipart').status_code, 403)
        self.assertEqual(c.put(f'/api/seller/products/{pid}/', {'name': 'x'}, format='json').status_code, 405)
        self.assertEqual(c.delete(f'/api/seller/products/{pid}/').status_code, 403)
        xlsx = make_xlsx_file([['A', '', 'Digər', 'M', '', 1, 10]])
        self.assertEqual(c.post('/api/seller/products/bulk_import/', {'file': xlsx}, format='multipart').status_code, 403)
        self.assertEqual(c.patch('/api/seller/store/', {'status': 'ACTIVE'}, format='json').status_code, 403)
        self.product.refresh_from_db()
        self.assertEqual(self.product.name, 'S')

    def test_azerbaijani_and_empty_slug_names_unique(self):
        names = ['Qırmızı Şərf', 'Qırmızı Şərf', 'Ə', 'ƏƏ', '你好']
        slugs = [Product.generate_unique_slug(n) for n in names]
        for n in names:
            Product.objects.create(store=self.store, name=n, slug=Product.generate_unique_slug(n))
        all_slugs = list(Product.objects.values_list('slug', flat=True))
        self.assertEqual(len(all_slugs), len(set(all_slugs)))
        self.assertTrue(all(s and s.isascii() for s in slugs))

    def test_bulk_import_names_with_same_slug_get_distinct_slugs(self):
        xlsx = make_xlsx_file([
            ['Ə', '', 'Digər', 'M', '', 1, 10],
            ['ƏƏ', '', 'Digər', 'M', '', 1, 10],
            ['Ə', '', 'Digər', 'L', '', 1, 12],
            ['X' * 300, '', 'Digər', 'M', '', 1, 10],
        ])
        res = self.client_s.post('/api/seller/products/bulk_import/', {'file': xlsx}, format='multipart')
        # A 300-char name exceeds Product.name max_length; whatever the outcome it must not 500.
        self.assertIn(res.status_code, (200, 400), res.content)
        slugs = list(Product.objects.values_list('slug', flat=True))
        self.assertEqual(len(slugs), len(set(slugs)))
        self.assertTrue(all(len(s) <= 255 for s in slugs))


# ---------------------------------------------------------------------------
# A3.1 Google login edge cases, A3.2 public email leaks, A2.4 empty stats
# ---------------------------------------------------------------------------

class QAGoogleLoginTests(BaseAzClothMixin, TestCase):
    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    @patch('api.auth_views.id_token.verify_oauth2_token')
    def test_inactive_unverified_user_refused_and_unchanged(self, mock_verify):
        user = self.create_user('qa_inact', 'qa_inact@example.com', verified=False, active=False)
        mock_verify.return_value = {'email': 'QA_Inact@Example.com', 'email_verified': True}
        res = APIClient().post('/api/auth/google/', {'token': 't'}, format='json')
        self.assertEqual(res.status_code, 403)
        user.refresh_from_db()
        self.assertFalse(user.is_email_verified)
        self.assertTrue(user.check_password('StrongPass123!'))

    @patch('api.auth_views.id_token.verify_oauth2_token')
    def test_unverified_mixed_case_email_password_dropped(self, mock_verify):
        user = self.create_user('qa_mc', 'qa_mc@example.com', verified=False)
        mock_verify.return_value = {'email': 'QA_MC@example.com', 'email_verified': True}
        res = APIClient().post('/api/auth/google/', {'token': 't'}, format='json')
        self.assertEqual(res.status_code, 200)
        user.refresh_from_db()
        self.assertFalse(user.has_usable_password())
        login = APIClient().post('/api/auth/login/', {'username': 'qa_mc', 'password': 'StrongPass123!'}, format='json')
        self.assertNotEqual(login.status_code, 200)

    @patch('api.auth_views.id_token.verify_oauth2_token')
    def test_google_email_not_verified_by_google_refused(self, mock_verify):
        user = self.create_user('qa_gnv', 'qa_gnv@example.com', verified=False)
        mock_verify.return_value = {'email': 'qa_gnv@example.com', 'email_verified': False}
        res = APIClient().post('/api/auth/google/', {'token': 't'}, format='json')
        self.assertEqual(res.status_code, 400)
        user.refresh_from_db()
        self.assertTrue(user.has_usable_password())


class QAPublicPrivacyTests(BaseAzClothMixin, TestCase):
    def setUp(self):
        cache.clear()
        seller = self.create_user('qa_pv_seller', 'qa_pv_seller@example.com', role=User.ROLE_SELLER)
        self.store = Store.objects.create(owner=seller, name='PV', slug='pv', status=Store.STATUS_ACTIVE)
        self.product = Product.objects.create(store=self.store, name='PV', slug='pv-p',
                                              main_image=make_image_file('pv.png'), status=Product.STATUS_PUBLISHED)
        ProductVariant.objects.create(product=self.product, size='M', price=Decimal('5'), stock=1)
        buyer = self.create_user('qa_pv_buyer', 'qa_pv_buyer@example.com')
        ProductReview.objects.create(product=self.product, user=buyer, rating=4, comment='ok')

    def tearDown(self):
        cache.clear()

    def test_no_email_in_public_endpoints(self):
        anon = APIClient()
        for url in ['/api/products/', f'/api/products/{self.product.slug}/', f'/api/products/{self.product.slug}/reviews/',
                    '/api/stores/', f'/api/stores/{self.store.slug}/']:
            res = anon.get(url)
            if res.status_code != 200:
                continue
            body = res.content.decode()
            self.assertNotIn('@example.com', body, url)
            self.assertFalse(_contains_key(res.json(), 'email'), url)

    @patch('api.auth_views.id_token.verify_oauth2_token')
    def test_defect_google_reviewer_username_exposes_email_local_part(self, mock_verify):
        # Google sign-up sets username = email local part and no first_name, so the
        # public reviewer block shows the email local part as username and display_name.
        mock_verify.return_value = {'email': 'aysel.mammadova1990@gmail.com', 'email_verified': True}
        self.assertEqual(APIClient().post('/api/auth/google/', {'token': 't'}, format='json').status_code, 200)
        g_user = User.objects.get(email='aysel.mammadova1990@gmail.com')
        ProductReview.objects.create(product=self.product, user=g_user, rating=5, comment='x')
        body = APIClient().get(f'/api/products/{self.product.slug}/reviews/').content.decode()
        self.assertNotIn('aysel.mammadova1990', body)


class QAStatsTests(BaseAzClothMixin, TestCase):
    def test_stats_with_zero_products(self):
        seller = self.create_user('qa_stat', 'qa_stat@example.com', role=User.ROLE_SELLER)
        Store.objects.create(owner=seller, name='ST', slug='st', status=Store.STATUS_ACTIVE)
        res = self.auth_client(seller).get('/api/seller/statistics/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {
            'total_products': 0, 'active_products': 0, 'total_views': 0,
            'total_whatsapp_clicks': 0, 'total_reviews': 0, 'avg_rating': 0,
        })

    def test_hidden_reviews_and_other_store_excluded(self):
        seller = self.create_user('qa_stat2', 'qa_stat2@example.com', role=User.ROLE_SELLER)
        store = Store.objects.create(owner=seller, name='ST2', slug='st2', status=Store.STATUS_ACTIVE)
        other = Store.objects.create(name='O', slug='o', status=Store.STATUS_ACTIVE)
        p = Product.objects.create(store=store, name='a', slug='st2-a', views_count=7, whatsapp_clicks=2)
        q = Product.objects.create(store=other, name='b', slug='o-b', views_count=99)
        u1 = self.create_user('r1', 'r1@example.com')
        u2 = self.create_user('r2', 'r2@example.com')
        ProductReview.objects.create(product=p, user=u1, rating=5)
        ProductReview.objects.create(product=p, user=u2, rating=1, status=ProductReview.STATUS_HIDDEN)
        ProductReview.objects.create(product=q, user=u1, rating=1)
        data = self.auth_client(seller).get('/api/seller/statistics/').json()
        self.assertEqual(data['total_views'], 7)
        self.assertEqual(data['total_whatsapp_clicks'], 2)
        self.assertEqual(data['total_reviews'], 1)
        self.assertEqual(data['avg_rating'], 5)


class QAPatchResponseTests(BaseAzClothMixin, TestCase):
    def test_defect_patch_response_returns_updated_variants(self):
        # Pre-existing (not introduced by this branch): get_queryset() prefetches
        # variants, so the PATCH response serialises the pre-update variants. The
        # seller edit form reloads its state from this response, so a second save
        # silently reverts the price.
        seller = self.create_user('qa_stale', 'qa_stale@example.com', role=User.ROLE_SELLER)
        store = Store.objects.create(owner=seller, name='SL', slug='sl', status=Store.STATUS_ACTIVE)
        p = Product.objects.create(store=store, name='p', slug='sl-p', main_image=make_image_file('a.png'))
        v = ProductVariant.objects.create(product=p, size='M', price=Decimal('40.00'), stock=1)
        res = self.auth_client(seller).patch(f'/api/seller/products/{p.id}/', {
            'variants': f'[{{"id": {v.id}, "size": "M", "price": "50.00", "stock": 1}}]',
        }, format='multipart')
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.json()['variants'][0]['price'], '50.00')


class QASlugRetryTests(BaseAzClothMixin, TestCase):
    """Re-verification of commit 5475846: save_with_unique_slug retry behaviour."""

    def setUp(self):
        self.store = Store.objects.create(name='RT', slug='rt', status=Store.STATUS_ACTIVE)

    def test_slug_collision_retries_with_random_suffix(self):
        Product.objects.create(store=self.store, name='Dress', slug='dress')
        p = Product(store=self.store, name='Dress', slug='dress')  # simulates a lost race
        p.save_with_unique_slug()
        self.assertTrue(p.pk)
        self.assertTrue(p.slug.startswith('dress-') and p.slug != 'dress')

    def test_non_slug_integrity_error_is_raised_once_not_retried(self):
        from django.db import IntegrityError
        calls = []

        def boom(self_, *a, **kw):
            calls.append(1)
            raise IntegrityError('NOT NULL constraint failed: products_product.store_id')

        p = Product(store=self.store, name='Unique Name QA')
        with patch.object(Product, 'save', boom):
            with self.assertRaises(IntegrityError):
                p.save_with_unique_slug()
        self.assertEqual(len(calls), 1)

    def test_persistent_slug_error_stops_after_attempts(self):
        from django.db import IntegrityError
        Product.objects.create(store=self.store, name='Loop', slug='loop')
        calls = []

        def boom(self_, *a, **kw):
            calls.append(self_.slug)
            raise IntegrityError('UNIQUE constraint failed')

        p = Product(store=self.store, name='Loop', slug='loop')
        with patch.object(Product, 'save', boom):
            with self.assertRaises(IntegrityError):
                p.save_with_unique_slug(attempts=3)
        # First try collides on an existing slug; the random retries have no clash,
        # so the second failure is treated as non-slug and re-raised: bounded either way.
        self.assertLessEqual(len(calls), 3)

    def test_uppercase_azerbaijani_letters_transliterated(self):
        self.assertEqual(Product.slugify_name('İSTANBUL İpək'), 'istanbul-ipek')
        self.assertEqual(Product.slugify_name('IĞDIR'), 'igdir')
        self.assertEqual(Product.slugify_name('ƏLİ ŞÜKÜR'), 'eli-sukur')
