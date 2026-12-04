"""
Comprehensive security, authorization, upload, and API regression tests for AzCloth.

All tests run strictly against Django's isolated SQLite test database.
"""

import datetime
import io
import uuid
from decimal import Decimal
from unittest.mock import patch

import openpyxl
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import EmailVerification, User
from apps.common.models import AuditLog
from apps.products.models import Category, Product, ProductImage, ProductReport, ProductReview, ProductVariant
from apps.stores.models import Store, StoreInvitation, StoreReport


def make_image_file(name='test.png', fmt='PNG', size=(20, 20), content_type='image/png'):
    buf = io.BytesIO()
    img = Image.new('RGB', size, color=(200, 100, 50))
    img.save(buf, format=fmt)
    buf.seek(0)
    return SimpleUploadedFile(name, buf.read(), content_type=content_type)


def make_xlsx_file(rows, headers=None, filename='products.xlsx'):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(headers or ['Name', 'Description', 'Category', 'Size', 'Color', 'Stock', 'Price'])
    for r_idx, row in enumerate(rows, start=2):
        for c_idx, val in enumerate(row, start=1):
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            if isinstance(val, str) and val.startswith('='):
                cell.data_type = 's'
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return SimpleUploadedFile(
        filename,
        buf.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )


class BaseAzClothMixin:
    def create_user(self, username, email, password='StrongPass123!', role=User.ROLE_BUYER, verified=True, active=True):
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            role=role,
            is_email_verified=verified,
            is_active=active,
        )
        return user

    def auth_client(self, user):
        client = APIClient()
        refresh = RefreshToken.for_user(user)
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
        return client


class HealthAndLegacyRouteTests(TestCase):
    def test_health_endpoint_returns_200(self):
        client = APIClient()
        res = client.get('/api/health/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {'status': 'ok', 'database': 'ok'})

    def test_api_root_returns_json(self):
        client = APIClient()
        res = client.get('/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()['status'], 'ok')

    def test_legacy_html_routes_unmounted(self):
        client = APIClient()
        for path in ['/accounts/register/', '/accounts/login/', '/seller/dashboard/', '/cart/', '/reviews/product/1/comment/']:
            res = client.get(path)
            self.assertEqual(res.status_code, 404, f'Legacy route {path} must return 404')


class CookieJWTCSRFTests(BaseAzClothMixin, TestCase):
    def setUp(self):
        self.seller = self.create_user('csrf_seller', 'csrf_seller@example.com', role=User.ROLE_SELLER)
        self.store = Store.objects.create(
            owner=self.seller,
            name='CSRF Store',
            slug='csrf-store',
            status=Store.STATUS_ACTIVE,
        )
        self.token = str(RefreshToken.for_user(self.seller).access_token)

    def test_cookie_auth_unsafe_request_without_csrf_rejected(self):
        client = APIClient(enforce_csrf_checks=True)
        client.cookies['access_token'] = self.token
        res = client.patch('/api/seller/store/', {'description': 'hacked'}, format='json')
        self.assertEqual(res.status_code, 403)

    def test_cookie_auth_unsafe_request_with_valid_csrf_succeeds(self):
        from django.middleware.csrf import _get_new_csrf_string
        csrf_token = _get_new_csrf_string()
        client = APIClient(enforce_csrf_checks=True)
        client.cookies['access_token'] = self.token
        client.cookies['csrftoken'] = csrf_token
        res = client.patch(
            '/api/seller/store/',
            {'description': 'Updated via CSRF'},
            format='json',
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(res.status_code, 200)
        self.store.refresh_from_db()
        self.assertEqual(self.store.description, 'Updated via CSRF')

    def test_bearer_header_auth_is_stateless_without_csrf(self):
        client = APIClient(enforce_csrf_checks=True)
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')
        res = client.patch('/api/seller/store/', {'description': 'Updated via Bearer'}, format='json')
        self.assertEqual(res.status_code, 200)
        self.store.refresh_from_db()
        self.assertEqual(self.store.description, 'Updated via Bearer')


class AuthSecurityAndPasswordResetTests(BaseAzClothMixin, TestCase):
    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    def test_weak_password_rejected_on_register(self):
        client = APIClient()
        res = client.post('/api/auth/register/', {
            'username': 'weakuser',
            'email': 'weak@example.com',
            'password': '123',
        }, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertFalse(User.objects.filter(username='weakuser').exists())

    def test_profile_duplicate_email_returns_400_not_500(self):
        self.create_user('u1', 'u1@example.com')
        u2 = self.create_user('u2', 'u2@example.com')
        client = self.auth_client(u2)
        res = client.patch('/api/auth/profile/', {'email': 'U1@EXAMPLE.COM'}, format='json')
        self.assertEqual(res.status_code, 400)

    def test_profile_weak_password_rejected(self):
        user = self.create_user('pwuser', 'pwuser@example.com', password='ValidPassword123!')
        client = self.auth_client(user)
        res = client.patch('/api/auth/profile/', {
            'old_password': 'ValidPassword123!',
            'new_password': '123',
        }, format='json')
        self.assertEqual(res.status_code, 400)
        user.refresh_from_db()
        self.assertTrue(user.check_password('ValidPassword123!'))

    @patch('api.auth_views.id_token.verify_oauth2_token')
    def test_google_login_rejects_unverified_email_and_inactive_user(self, mock_verify):
        admin = self.create_user('g_admin', 'g_admin@example.com', role=User.ROLE_ADMIN)
        client = APIClient()

        mock_verify.return_value = {'email': 'g_admin@example.com', 'email_verified': False}
        res = client.post('/api/auth/google/', {'token': 'fake-token'}, format='json')
        self.assertEqual(res.status_code, 400)

        disabled = self.create_user('g_disabled', 'g_disabled@example.com', active=False)
        mock_verify.return_value = {'email': disabled.email, 'email_verified': True}
        res2 = client.post('/api/auth/google/', {'token': 'fake-token'}, format='json')
        self.assertEqual(res2.status_code, 403)

    @patch('api.auth_views.id_token.verify_oauth2_token')
    def test_google_login_verified_succeeds(self, mock_verify):
        mock_verify.return_value = {'email': 'newgoogle@example.com', 'email_verified': True}
        client = APIClient()
        res = client.post('/api/auth/google/', {'token': 'valid-token'}, format='json')
        self.assertEqual(res.status_code, 200)
        user = User.objects.get(email='newgoogle@example.com')
        self.assertTrue(user.is_email_verified)
        self.assertIn('access', res.json())

    @patch('api.auth_views._send_otp_email')
    def test_password_reset_flow_end_to_end(self, mock_send):
        user = self.create_user('resetuser', 'reset@example.com', password='OldPassword123!')
        client = APIClient()

        req_res = client.post('/api/auth/password-reset/request/', {'email': 'reset@example.com'}, format='json')
        self.assertEqual(req_res.status_code, 200)
        self.assertTrue(mock_send.called)
        otp = mock_send.call_args.kwargs['otp']

        # Weak password rejected
        weak_res = client.post('/api/auth/password-reset/confirm/', {
            'email': 'reset@example.com',
            'otp': otp,
            'new_password': '123',
        }, format='json')
        self.assertEqual(weak_res.status_code, 400)

        # Replay on verify-email fails because pwreset OTP is domain-separated
        replay_res = client.post('/api/auth/verify-email/', {
            'email': 'reset@example.com',
            'otp': otp,
        }, format='json')
        self.assertEqual(replay_res.status_code, 400)

        # Valid confirm succeeds
        ok_res = client.post('/api/auth/password-reset/confirm/', {
            'email': 'reset@example.com',
            'otp': otp,
            'new_password': 'NewStrongPassword123!',
        }, format='json')
        self.assertEqual(ok_res.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.check_password('NewStrongPassword123!'))

    @patch('api.auth_views._send_otp_email')
    def test_store_register_rejects_javascript_url_and_prevents_reuse(self, mock_send):
        store = Store.objects.create(name='Invite Shop', slug='invite-shop', status=Store.STATUS_INVITED)
        inv = StoreInvitation.objects.create(store=store, token=str(uuid.uuid4()), is_revoked=False)
        client = APIClient()

        bad_res = client.post('/api/auth/store-register/', {
            'token': inv.token,
            'username': 'shopowner1',
            'email': 'shop1@example.com',
            'password': 'StrongPassword123!',
            'instagram_url': 'javascript:alert(1)',
        }, format='json')
        self.assertEqual(bad_res.status_code, 400)
        inv.refresh_from_db()
        self.assertFalse(inv.is_revoked)

        ok_res = client.post('/api/auth/store-register/', {
            'token': inv.token,
            'username': 'shopowner1',
            'email': 'shop1@example.com',
            'password': 'StrongPassword123!',
            'instagram_url': 'https://instagram.com/inviteshop',
        }, format='json')
        self.assertEqual(ok_res.status_code, 201)
        self.assertTrue(mock_send.called)
        store.refresh_from_db()
        self.assertEqual(store.status, Store.STATUS_INVITED)

        # Verify OTP activates the store
        otp = mock_send.call_args.kwargs['otp']
        ver_res = client.post('/api/auth/verify-email/', {'email': 'shop1@example.com', 'otp': otp}, format='json')
        self.assertEqual(ver_res.status_code, 200)
        store.refresh_from_db()
        self.assertEqual(store.status, Store.STATUS_ACTIVE)

        # Second claim with same token fails
        cache.clear()
        reuse_res = client.post('/api/auth/store-register/', {
            'token': inv.token,
            'username': 'shopowner2',
            'email': 'shop2@example.com',
            'password': 'StrongPassword123!',
        }, format='json')
        self.assertEqual(reuse_res.status_code, 400)


class SellerIsolationAndStoreSecurityTests(BaseAzClothMixin, TestCase):
    def setUp(self):
        self.seller_a = self.create_user('seller_a', 'sa@example.com', role=User.ROLE_SELLER)
        self.store_a = Store.objects.create(owner=self.seller_a, name='Store A', slug='store-a', status=Store.STATUS_ACTIVE)
        self.prod_a = Product.objects.create(
            store=self.store_a,
            name='Dress A',
            slug='dress-a',
            main_image=make_image_file('a.png'),
            status=Product.STATUS_PUBLISHED,
        )
        ProductVariant.objects.create(product=self.prod_a, size='M', color='Qara', price=Decimal('50.00'), stock=5)

        self.seller_b = self.create_user('seller_b', 'sb@example.com', role=User.ROLE_SELLER)
        self.store_b = Store.objects.create(owner=self.seller_b, name='Store B', slug='store-b', status=Store.STATUS_ACTIVE)
        self.buyer = self.create_user('buyer1', 'buyer1@example.com', role=User.ROLE_BUYER)

    def test_suspended_seller_cannot_self_reactivate(self):
        self.store_a.status = Store.STATUS_SUSPENDED
        self.store_a.suspension_reason = 'Policy violation'
        self.store_a.save()

        client = self.auth_client(self.seller_a)
        res = client.patch('/api/seller/store/', {'status': 'ACTIVE'}, format='json')
        self.assertEqual(res.status_code, 403)
        self.store_a.refresh_from_db()
        self.assertEqual(self.store_a.status, Store.STATUS_SUSPENDED)

    def test_active_seller_can_hide_but_not_reactivate(self):
        # Sellers may hide (ACTIVE -> INACTIVE); only an admin can activate.
        client = self.auth_client(self.seller_a)
        res1 = client.patch('/api/seller/store/', {'status': 'INACTIVE'}, format='json')
        self.assertEqual(res1.status_code, 200)
        self.store_a.refresh_from_db()
        self.assertEqual(self.store_a.status, Store.STATUS_INACTIVE)

        res2 = client.patch('/api/seller/store/', {'status': 'ACTIVE'}, format='json')
        self.assertEqual(res2.status_code, 403)
        self.store_a.refresh_from_db()
        self.assertEqual(self.store_a.status, Store.STATUS_INACTIVE)

    def test_seller_store_rejects_unsafe_urls(self):
        client = self.auth_client(self.seller_a)
        for bad_url in ['javascript:alert(1)', 'data:text/html,<script>', 'ftp://example.com']:
            res = client.patch('/api/seller/store/', {'instagram_url': bad_url}, format='json')
            self.assertEqual(res.status_code, 400, f'Expected 400 for {bad_url}')

    def test_seller_idor_isolation(self):
        client_b = self.auth_client(self.seller_b)
        self.assertEqual(client_b.get(f'/api/seller/products/{self.prod_a.id}/').status_code, 404)
        self.assertEqual(client_b.patch(f'/api/seller/products/{self.prod_a.id}/', {'name': 'Hacked'}, format='json').status_code, 404)
        self.assertEqual(client_b.delete(f'/api/seller/products/{self.prod_a.id}/').status_code, 404)
        self.prod_a.refresh_from_db()
        self.assertEqual(self.prod_a.name, 'Dress A')

        # Non-integer category_id returns 400 instead of 500
        client_a = self.auth_client(self.seller_a)
        bad_cat = client_a.patch(f'/api/seller/products/{self.prod_a.id}/', {'category_id': 'invalid'}, format='json')
        self.assertEqual(bad_cat.status_code, 400)

    def test_buyer_cannot_access_seller_or_admin_endpoints(self):
        buyer_client = self.auth_client(self.buyer)
        self.assertEqual(buyer_client.get('/api/seller/products/').status_code, 403)
        self.assertEqual(buyer_client.get('/api/seller/store/').status_code, 403)
        self.assertEqual(buyer_client.get('/api/admin/dashboard/').status_code, 403)
        self.assertEqual(buyer_client.get('/api/admin/invites/').status_code, 403)


class UploadAndExcelSecurityTests(BaseAzClothMixin, TestCase):
    def setUp(self):
        self.seller = self.create_user('upl_seller', 'upl_s@example.com', role=User.ROLE_SELLER)
        self.store = Store.objects.create(owner=self.seller, name='Upload Store', slug='upload-store', status=Store.STATUS_ACTIVE)
        self.category = Category.objects.create(name='Köynəklər', slug='koynekler')
        self.product = Product.objects.create(
            store=self.store,
            name='Shirt',
            slug='shirt-upl',
            category=self.category,
            main_image=make_image_file('shirt.png'),
            status=Product.STATUS_PUBLISHED,
        )
        self.buyer = self.create_user('upl_buyer', 'upl_b@example.com', role=User.ROLE_BUYER)

    def test_non_image_and_oversized_rejected_across_all_upload_endpoints(self):
        seller_client = self.auth_client(self.seller)
        buyer_client = self.auth_client(self.buyer)

        html_file = SimpleUploadedFile('xss.html', b'<script>alert(1)</script>', content_type='text/html')
        fake_jpg = SimpleUploadedFile('fake.jpg', b'not-an-image', content_type='image/jpeg')

        # Seller product create
        res = seller_client.post('/api/seller/products/', {
            'name': 'Bad Img Prod',
            'price': '20.00',
            'stock': '5',
            'main_image': fake_jpg,
        }, format='multipart')
        self.assertEqual(res.status_code, 400)

        # Seller product patch
        fake_jpg2 = SimpleUploadedFile('fake2.jpg', b'not-an-image', content_type='image/jpeg')
        res = seller_client.patch(f'/api/seller/products/{self.product.id}/', {'main_image': fake_jpg2}, format='multipart')
        self.assertEqual(res.status_code, 400)

        # Seller store logo
        res = seller_client.patch('/api/seller/store/', {'logo': html_file}, format='multipart')
        self.assertEqual(res.status_code, 400)

        # Review image upload
        html_file2 = SimpleUploadedFile('xss.html', b'<script>alert(1)</script>', content_type='text/html')
        res = buyer_client.post(f'/api/products/{self.product.slug}/reviews/', {
            'rating': 5,
            'comment': 'Nice',
            'images': [html_file2],
        }, format='multipart')
        self.assertEqual(res.status_code, 400)

        # Store report image upload
        html_file3 = SimpleUploadedFile('xss.html', b'<script>alert(1)</script>', content_type='text/html')
        res = buyer_client.post(f'/api/stores/{self.store.id}/report/', {
            'reason': 'scam',
            'description': 'Test',
            'images': [html_file3],
        }, format='multipart')
        self.assertEqual(res.status_code, 400)

        # Product report image upload
        html_file4 = SimpleUploadedFile('xss.html', b'<script>alert(1)</script>', content_type='text/html')
        res = buyer_client.post(f'/api/products/{self.product.slug}/report/', {
            'reason': 'spam',
            'description': 'Test',
            'images': [html_file4],
        }, format='multipart')
        self.assertEqual(res.status_code, 400)

        # Oversized (>5MB) image on seller store
        big_file = SimpleUploadedFile('big.jpg', b'x' * (5 * 1024 * 1024 + 10), content_type='image/jpeg')
        res = seller_client.patch('/api/seller/store/', {'cover_image': big_file}, format='multipart')
        self.assertEqual(res.status_code, 400)

    def test_bulk_import_security_and_numeric_sizes(self):
        seller_client = self.auth_client(self.seller)

        # Negative price rejected atomically
        bad_xlsx = make_xlsx_file([
            ['Bad Item', 'Desc', 'Köynəklər', 'M', 'Qara', 5, -10.0],
        ])
        res = seller_client.post('/api/seller/products/bulk_import/', {'file': bad_xlsx}, format='multipart')
        self.assertEqual(res.status_code, 400)
        self.assertFalse(Product.objects.filter(name='Bad Item').exists())

        # Corrupt xlsx returns generic 400 without raw exception leakage
        corrupt_xlsx = SimpleUploadedFile('corrupt.xlsx', b'not-a-zip-file', content_type='application/octet-stream')
        res = seller_client.post('/api/seller/products/bulk_import/', {'file': corrupt_xlsx}, format='multipart')
        self.assertEqual(res.status_code, 400)
        self.assertNotIn('BadZipFile', res.json()['error'])

        # Valid xlsx with numeric EU size 38 and formula prefix neutralization
        good_xlsx = make_xlsx_file([
            ['=CMD("calc")', '=SUM(1,1)', 'Köynəklər', 38, 'Ağ', 10, 49.90],
        ])
        res = seller_client.post('/api/seller/products/bulk_import/', {'file': good_xlsx}, format='multipart')
        self.assertEqual(res.status_code, 200, res.content)
        imported = Product.objects.get(store=self.store, variants__size='38')
        self.assertTrue(imported.name.startswith("'="))
        self.assertTrue(imported.description.startswith("'="))
        self.assertEqual(imported.status, Product.STATUS_DRAFT)

        # Out-of-range numeric size (e.g. 99) rejected
        bad_size_xlsx = make_xlsx_file([
            ['Sneaker', 'Desc', 'Köynəklər', 99, 'Ağ', 5, 50.0],
        ])
        res = seller_client.post('/api/seller/products/bulk_import/', {'file': bad_size_xlsx}, format='multipart')
        self.assertEqual(res.status_code, 400)


class PublicCatalogRatingsAndModerationTests(BaseAzClothMixin, TestCase):
    def setUp(self):
        cache.clear()
        self.admin = self.create_user('adm', 'adm@example.com', role=User.ROLE_ADMIN)
        self.s1 = self.create_user('s1', 's1@example.com', role=User.ROLE_SELLER)
        self.s2 = self.create_user('s2', 's2@example.com', role=User.ROLE_SELLER)
        self.b1 = self.create_user('b1', 'b1@example.com', role=User.ROLE_BUYER)
        self.b2 = self.create_user('b2', 'b2@example.com', role=User.ROLE_BUYER)

        self.store1 = Store.objects.create(
            owner=self.s1, name='Baku', slug='baku', status=Store.STATUS_ACTIVE, suspension_reason='internal note'
        )
        self.store2 = Store.objects.create(owner=self.s2, name='Baku Style', slug='baku-style', status=Store.STATUS_ACTIVE)
        self.store_inv = Store.objects.create(name='Hidden Shop', slug='hidden-shop', status=Store.STATUS_INVITED)

        self.p1 = Product.objects.create(
            store=self.store1, name='Baku Jacket', slug='baku-jacket', main_image=make_image_file('p1.png'), status=Product.STATUS_PUBLISHED
        )
        self.p1_draft = Product.objects.create(
            store=self.store1, name='Draft Jacket', slug='draft-jacket', main_image=make_image_file('p1d.png'), status=Product.STATUS_DRAFT
        )
        self.p2 = Product.objects.create(
            store=self.store2, name='Baku Silk Scarf', slug='baku-silk-scarf', main_image=make_image_file('p2.png'), status=Product.STATUS_PUBLISHED
        )

    def tearDown(self):
        cache.clear()

    def test_store_filter_does_not_leak_other_stores(self):
        client = APIClient()
        res = client.get('/api/products/?store=baku')
        self.assertEqual(res.status_code, 200)
        slugs = [p['slug'] for p in res.json()]
        self.assertEqual(slugs, ['baku-jacket'])

    def test_hidden_reviews_excluded_from_ratings_and_counts(self):
        ProductReview.objects.create(product=self.p1, user=self.b1, rating=5, comment='Great', status=ProductReview.STATUS_VISIBLE)
        ProductReview.objects.create(product=self.p1, user=self.b2, rating=1, comment='Spam', status=ProductReview.STATUS_HIDDEN)

        client = APIClient()
        prod_res = client.get(f'/api/products/{self.p1.slug}/')
        self.assertEqual(prod_res.status_code, 200)
        self.assertEqual(prod_res.json()['avg_rating'], 5.0)
        self.assertEqual(prod_res.json()['review_count'], 1)

        store_res = client.get(f'/api/stores/{self.store1.slug}/')
        self.assertEqual(store_res.status_code, 200)
        self.assertEqual(store_res.json()['avg_rating'], 5.0)
        self.assertIsNone(store_res.json()['suspension_reason'])

    def test_duplicate_review_and_missing_store_report_return_400_404_not_500(self):
        buyer_client = self.auth_client(self.b1)
        res1 = buyer_client.post(f'/api/products/{self.p1.slug}/reviews/', {'rating': 5, 'comment': 'First'}, format='json')
        self.assertEqual(res1.status_code, 201)
        res2 = buyer_client.post(f'/api/products/{self.p1.slug}/reviews/', {'rating': 4, 'comment': 'Second'}, format='json')
        self.assertEqual(res2.status_code, 400)

        missing_store_report = buyer_client.post('/api/stores/999999/report/', {'reason': 'scam', 'description': 'x'}, format='json')
        self.assertEqual(missing_store_report.status_code, 404)

    def test_admin_store_report_action_and_sitemap_data(self):
        report = StoreReport.objects.create(store=self.store1, user=self.b1, reason='scam', description='desc')
        admin_client = self.auth_client(self.admin)

        r1 = admin_client.post(f'/api/admin/reports/{report.id}/action/', {'action': 'review'}, format='json')
        self.assertEqual(r1.status_code, 200)
        report.refresh_from_db()
        self.assertEqual(report.status, StoreReport.STATUS_UNDER_REVIEW)

        r2 = admin_client.post(f'/api/admin/reports/{report.id}/action/', {'action': 'resolve'}, format='json')
        self.assertEqual(r2.status_code, 200)
        report.refresh_from_db()
        self.assertEqual(report.status, StoreReport.STATUS_RESOLVED)
        self.assertEqual(report.resolved_by, self.admin)
        self.assertTrue(AuditLog.objects.filter(action='resolve_store_report', target_id=str(report.id)).exists())

        # Sitemap data excludes DRAFT products, INVITED stores, and thin categories (<4 published)
        thin_cat = Category.objects.create(name='Thin Cat', slug='thin-cat')
        rich_cat = Category.objects.create(name='Rich Cat', slug='rich-cat')
        self.p1.category = thin_cat
        self.p1.save(update_fields=['category'])
        for idx in range(4):
            Product.objects.create(
                store=self.store1,
                category=rich_cat,
                name=f'Rich {idx}',
                slug=f'rich-{idx}',
                main_image=make_image_file(f'r{idx}.png'),
                status=Product.STATUS_PUBLISHED,
            )

        pub_client = APIClient()
        sm = pub_client.get('/api/sitemap-data/')
        self.assertEqual(sm.status_code, 200)
        data = sm.json()
        self.assertNotIn('hidden-shop', [s['slug'] for s in data['stores']])
        self.assertNotIn('draft-jacket', [p['slug'] for p in data['products']])
        self.assertIn('baku-jacket', [p['slug'] for p in data['products']])
        cat_slugs = [c['slug'] for c in data['categories']]
        self.assertNotIn('thin-cat', cat_slugs)
        self.assertIn('rich-cat', cat_slugs)

    def test_track_view_and_whatsapp_increment(self):
        client = APIClient()
        res1 = client.post(f'/api/products/{self.p1.slug}/track_view/')
        res2 = client.post(f'/api/products/{self.p1.slug}/track_whatsapp/')
        self.assertEqual(res1.status_code, 200)
        self.assertEqual(res2.status_code, 200)
        self.p1.refresh_from_db()
        self.assertEqual(self.p1.views_count, 1)
        self.assertEqual(self.p1.whatsapp_clicks, 1)



class Wave3AdversarialAndLifecycleTests(BaseAzClothMixin, TestCase):
    def setUp(self):
        cache.clear()
        self.admin = self.create_user('w3_admin', 'w3_admin@example.com', role=User.ROLE_ADMIN)
        self.seller = self.create_user('w3_seller', 'w3_seller@example.com', role=User.ROLE_SELLER)
        self.store = Store.objects.create(
            owner=self.seller,
            name='W3 Boutique',
            slug='w3-boutique',
            whatsapp_number='+994501112233',
            status=Store.STATUS_ACTIVE,
        )
        self.category = Category.objects.create(name='Donlar', slug='donlar')
        self.product = Product.objects.create(
            store=self.store,
            category=self.category,
            name='W3 Dress',
            slug='w3-dress',
            main_image=make_image_file('w3.png'),
            status=Product.STATUS_PUBLISHED,
        )
        self.variant = ProductVariant.objects.create(
            product=self.product,
            size='M',
            color='Qara',
            price=Decimal('75.00'),
            stock=10,
        )
        self.buyer = self.create_user('w3_buyer', 'w3_buyer@example.com', role=User.ROLE_BUYER)

    def tearDown(self):
        cache.clear()

    def test_stale_invalid_cookie_does_not_break_allowany_views(self):
        client = APIClient()
        client.cookies['access_token'] = 'expired.or.invalid.jwt.cookie'

        self.assertEqual(client.get('/api/products/').status_code, 200)
        self.assertEqual(client.get('/api/stores/').status_code, 200)
        self.assertEqual(client.get('/api/categories/').status_code, 200)
        self.assertEqual(client.get(f'/api/products/{self.product.slug}/reviews/').status_code, 200)
        # Login should return 400/401 for bad creds, not blocked by stale cookie on valid creds
        login_ok = client.post('/api/auth/login/', {
            'username': 'w3_buyer',
            'password': 'StrongPass123!',
        }, format='json')
        self.assertEqual(login_ok.status_code, 200)

        # Protected endpoints still reject stale cookie
        client_only_bad_cookie = APIClient()
        client_only_bad_cookie.cookies['access_token'] = 'expired.or.invalid.jwt.cookie'
        self.assertEqual(client_only_bad_cookie.get('/api/auth/profile/').status_code, 401)
        self.assertEqual(client_only_bad_cookie.get('/api/seller/products/').status_code, 401)

        # Explicit invalid Bearer header still returns 401 even on AllowAny endpoints
        bearer_client = APIClient()
        bearer_client.credentials(HTTP_AUTHORIZATION='Bearer invalid.jwt.token')
        self.assertEqual(bearer_client.get('/api/products/').status_code, 401)

    def test_validate_image_upload_rejects_spoofed_gif_and_pixel_bomb(self):
        seller_client = self.auth_client(self.seller)

        # GIF renamed to .jpg must be rejected by img.format check
        gif_buf = io.BytesIO()
        Image.new('RGB', (10, 10), color=(10, 20, 30)).save(gif_buf, format='GIF')
        gif_buf.seek(0)
        spoofed_gif = SimpleUploadedFile('spoof.jpg', gif_buf.read(), content_type='image/jpeg')
        res_gif = seller_client.patch('/api/seller/store/', {'logo': spoofed_gif}, format='multipart')
        self.assertEqual(res_gif.status_code, 400)

        # >25MP PNG image (5001x5001 = 25,010,001 px) must be rejected
        bomb_buf = io.BytesIO()
        Image.new('L', (5001, 5001), color=0).save(bomb_buf, format='PNG')
        bomb_buf.seek(0)
        huge_png = SimpleUploadedFile('huge.png', bomb_buf.read(), content_type='image/png')
        res_bomb = seller_client.patch('/api/seller/store/', {'cover_image': huge_png}, format='multipart')
        self.assertEqual(res_bomb.status_code, 400)

    def test_inactive_user_rejected_on_verify_email_and_password_reset_confirm(self):
        inactive_user = self.create_user('w3_inact', 'w3_inact@example.com', verified=False, active=False)
        EmailVerification.objects.create(
            user=inactive_user,
            email=inactive_user.email,
            otp_hash=make_password('123456') if False else __import__('django.contrib.auth.hashers', fromlist=['make_password']).make_password('123456'),
            expires_at=timezone.now() + datetime.timedelta(minutes=10),
        )
        client = APIClient()
        res_ver = client.post('/api/auth/verify-email/', {'email': inactive_user.email, 'otp': '123456'}, format='json')
        self.assertEqual(res_ver.status_code, 403)

        EmailVerification.objects.create(
            user=inactive_user,
            email=inactive_user.email,
            otp_hash=__import__('django.contrib.auth.hashers', fromlist=['make_password']).make_password('pwreset:654321'),
            expires_at=timezone.now() + datetime.timedelta(minutes=10),
        )
        res_pw = client.post('/api/auth/password-reset/confirm/', {
            'email': inactive_user.email,
            'otp': '654321',
            'new_password': 'AnotherStrongPassword123!',
        }, format='json')
        self.assertEqual(res_pw.status_code, 403)

    def test_suspended_seller_blocked_from_all_product_mutations_and_null_overlength_400(self):
        seller_client = self.auth_client(self.seller)

        # Active seller partial_update handles null/overlength without 500
        res_null_name = seller_client.patch(f'/api/seller/products/{self.product.id}/', {'name': None}, format='json')
        self.assertEqual(res_null_name.status_code, 400)

        res_long_name = seller_client.patch(f'/api/seller/products/{self.product.id}/', {'name': 'X' * 256}, format='json')
        self.assertEqual(res_long_name.status_code, 400)

        res_null_var = seller_client.patch(f'/api/seller/products/{self.product.id}/', {
            'variants': [{'id': self.variant.id, 'size': None, 'color': None, 'price': '50.00', 'stock': 2}],
        }, format='json')
        self.assertEqual(res_null_var.status_code, 200)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.size, '')
        self.assertEqual(self.variant.color, '')

        res_long_size = seller_client.patch(f'/api/seller/products/{self.product.id}/', {
            'variants': [{'id': self.variant.id, 'size': 'S' * 51, 'color': 'Red', 'price': '50.00', 'stock': 2}],
        }, format='json')
        self.assertEqual(res_long_size.status_code, 400)

        # Suspend store and confirm all SellerProductViewSet write methods return 403
        self.store.status = Store.STATUS_SUSPENDED
        self.store.suspension_reason = 'Suspended for test'
        self.store.save()

        self.assertEqual(seller_client.post('/api/seller/products/', {
            'name': 'Blocked', 'price': '10.00', 'stock': 1,
        }, format='json').status_code, 403)
        self.assertEqual(seller_client.patch(f'/api/seller/products/{self.product.id}/', {
            'name': 'Blocked Edit',
        }, format='json').status_code, 403)
        self.assertEqual(seller_client.delete(f'/api/seller/products/{self.product.id}/').status_code, 403)
        xlsx = make_xlsx_file([['Blocked Bulk', 'Desc', 'Donlar', 'M', 'Qara', 5, 25.0]])
        self.assertEqual(seller_client.post('/api/seller/products/bulk_import/', {'file': xlsx}, format='multipart').status_code, 403)

    def test_review_and_report_visibility_and_self_review_rules(self):
        seller_client = self.auth_client(self.seller)
        buyer_client = self.auth_client(self.buyer)

        # Store owner cannot review their own product
        self_rev = seller_client.post(f'/api/products/{self.product.slug}/reviews/', {
            'rating': 5, 'comment': 'Self review',
        }, format='json')
        self.assertEqual(self_rev.status_code, 400)

        # Reporting DRAFT/HIDDEN product or INVITED/SUSPENDED store returns 404
        draft_prod = Product.objects.create(
            store=self.store, name='Draft P', slug='draft-p', main_image=make_image_file('dp.png'), status=Product.STATUS_DRAFT
        )
        inv_store = Store.objects.create(name='Inv S', slug='inv-s', status=Store.STATUS_INVITED)

        self.assertEqual(buyer_client.post(f'/api/products/{draft_prod.slug}/report/', {
            'reason': 'spam', 'description': 'x',
        }, format='json').status_code, 404)
        self.assertEqual(buyer_client.post(f'/api/stores/{inv_store.id}/report/', {
            'reason': 'scam', 'description': 'x',
        }, format='json').status_code, 404)

    @patch('api.auth_views._send_otp_email')
    def test_full_buyer_seller_admin_e2e_api_lifecycles(self, mock_send):
        anon = APIClient()
        admin_client = self.auth_client(self.admin)

        # 1. Admin creates invite -> Seller verifies token, registers (remains INVITED), verifies OTP (becomes ACTIVE)
        inv_res = admin_client.post('/api/admin/invites/', {'store_name': 'E2E Boutique'}, format='json')
        self.assertEqual(inv_res.status_code, 201)
        token = inv_res.json()['token']

        verify_tok = anon.get(f'/api/auth/store-token-verify/?token={token}')
        self.assertEqual(verify_tok.status_code, 200)
        self.assertTrue(verify_tok.json()['valid'])

        s_reg = anon.post('/api/auth/store-register/', {
            'token': token,
            'username': 'e2e_seller',
            'email': 'e2e_seller@example.com',
            'password': 'StrongPassword123!',
            'whatsapp_number': '+994501234567',
            'instagram_url': 'https://instagram.com/e2eboutique',
            'theme': 'boutique',
        }, format='json')
        self.assertEqual(s_reg.status_code, 201)
        e2e_store = Store.objects.get(name='E2E Boutique')
        self.assertEqual(e2e_store.status, Store.STATUS_INVITED)
        self.assertEqual(anon.get(f'/api/stores/{e2e_store.slug}/').status_code, 404)

        seller_otp = mock_send.call_args.kwargs['otp']
        s_ver = anon.post('/api/auth/verify-email/', {'email': 'e2e_seller@example.com', 'otp': seller_otp}, format='json')
        self.assertEqual(s_ver.status_code, 200)
        e2e_store.refresh_from_db()
        self.assertEqual(e2e_store.status, Store.STATUS_ACTIVE)
        seller_access = s_ver.json()['access']

        seller_client = APIClient()
        seller_client.credentials(HTTP_AUTHORIZATION=f'Bearer {seller_access}')

        # 2. Seller creates PUBLISHED product + edits variants -> visible on public storefront & catalog
        p_create = seller_client.post('/api/seller/products/', {
            'name': 'Ketan Pencək',
            'description': 'Təbii ketan',
            'category_id': self.category.id,
            'price': '120.00',
            'stock': 8,
            'size': 'L',
            'color': 'Bej',
            'status': 'PUBLISHED',
            'main_image': make_image_file('ketan.png'),
            'additional_images': [make_image_file('ketan2.png')],
        }, format='multipart')
        self.assertEqual(p_create.status_code, 201)
        created_id = p_create.json()['id']

        p_detail_list = anon.get(f'/api/products/?store={e2e_store.slug}')
        self.assertEqual(p_detail_list.status_code, 200)
        self.assertEqual(len(p_detail_list.json()), 1)
        created_slug = p_detail_list.json()[0]['slug']

        # 3. Buyer registers -> verifies OTP -> logs in -> views/tracks -> reviews -> reports -> logs out
        b_reg = anon.post('/api/auth/register/', {
            'username': 'e2e_buyer',
            'email': 'e2e_buyer@example.com',
            'password': 'StrongPassword123!',
        }, format='json')
        self.assertEqual(b_reg.status_code, 201)
        buyer_otp = mock_send.call_args.kwargs['otp']
        b_ver = anon.post('/api/auth/verify-email/', {'email': 'e2e_buyer@example.com', 'otp': buyer_otp}, format='json')
        self.assertEqual(b_ver.status_code, 200)

        buyer_client = APIClient()
        buyer_client.credentials(HTTP_AUTHORIZATION=f"Bearer {b_ver.json()['access']}")

        self.assertEqual(anon.post(f'/api/products/{created_slug}/track_view/').status_code, 200)
        self.assertEqual(anon.post(f'/api/products/{created_slug}/track_whatsapp/').status_code, 200)

        rev = buyer_client.post(f'/api/products/{created_slug}/reviews/', {
            'rating': 5, 'comment': 'Əla keyfiyyət',
        }, format='json')
        self.assertEqual(rev.status_code, 201)
        rev_id = rev.json()['id']

        rep = buyer_client.post(f'/api/products/{created_slug}/report/', {
            'reason': 'wrong_price', 'description': 'Test report',
        }, format='json')
        self.assertEqual(rep.status_code, 201)
        rep_id = rep.json()['id']

        # Seller statistics reflect views, whatsapp clicks, and visible review
        stats = seller_client.get('/api/seller/statistics/')
        self.assertEqual(stats.status_code, 200)
        self.assertEqual(stats.json()['total_views'], 1)
        self.assertEqual(stats.json()['total_whatsapp_clicks'], 1)
        self.assertEqual(stats.json()['total_reviews'], 1)

        # 4. Admin moderates review & product report, suspends store -> hidden publicly -> reactivates
        self.assertEqual(admin_client.post(f'/api/admin/reviews/{rev_id}/action/', {'action': 'hide'}, format='json').status_code, 200)
        self.assertEqual(admin_client.post(f'/api/admin/product-reports/{rep_id}/action/', {'action': 'resolve'}, format='json').status_code, 200)
        self.assertEqual(admin_client.post(f'/api/admin/stores/{e2e_store.id}/status/', {
            'action': 'suspend', 'reason': 'Audit check',
        }, format='json').status_code, 200)

        self.assertEqual(anon.get(f'/api/products/{created_slug}/').status_code, 404)
        self.assertEqual(anon.get(f'/api/stores/{e2e_store.slug}/').status_code, 404)
        self.assertEqual(seller_client.patch(f'/api/seller/products/{created_id}/', {'name': 'Blocked'}, format='json').status_code, 403)

        self.assertEqual(admin_client.post(f'/api/admin/stores/{e2e_store.id}/status/', {'action': 'activate'}, format='json').status_code, 200)
        self.assertEqual(anon.get(f'/api/products/{created_slug}/').status_code, 200)
        self.assertEqual(anon.get(f'/api/products/{created_slug}/').json()['review_count'], 0)
        self.assertTrue(AuditLog.objects.filter(action='suspend_store', target_id=str(e2e_store.id)).exists())
        self.assertTrue(AuditLog.objects.filter(action='resolve_report', target_id=str(rep_id)).exists())
