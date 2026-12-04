"""
Week 1 MVP backend fixes (docs/MVP_PLAN.md): A1.1, A2.4, A2.5, A2.6, A3.1, A3.2, A3.3.

All tests run against Django's isolated test database.
"""

import io
import uuid
from decimal import Decimal
from unittest.mock import patch

from django.core.cache import cache
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from api.tests.test_security_and_api import BaseAzClothMixin, make_image_file, make_xlsx_file
from api.validators import mask_phone, normalize_az_phone
from apps.accounts.models import User
from apps.products.models import Category, Product, ProductReview, ProductVariant
from apps.stores.models import Store, StoreInvitation

WHATSAPP_ERROR = "Düzgün WhatsApp nömrəsi daxil edin (məs. 050 123 45 67)."
PHONE_ERROR = "Düzgün telefon nömrəsi daxil edin (məs. 050 123 45 67)."
PUBLISH_IMAGE_ERROR = "Məhsulu dərc etmək üçün əsas şəkil yükləyin."
PUBLISH_VARIANT_ERROR = "Məhsulu dərc etmək üçün qiyməti 0-dan böyük olan ən azı bir variant əlavə edin."
VARIANT_PRICE_ERROR = "Variant qiyməti 0-dan böyük olmalıdır."


def _contains_key(data, key):
    if isinstance(data, dict):
        return key in data or any(_contains_key(v, key) for v in data.values())
    if isinstance(data, list):
        return any(_contains_key(v, key) for v in data)
    return False


# ---------------------------------------------------------------------------
# A1.1 WhatsApp / phone normalisation
# ---------------------------------------------------------------------------

class PhoneNormalisationUnitTests(SimpleTestCase):
    def test_accepted_formats_normalise_to_994(self):
        cases = {
            '050 123 45 67': '994501234567',
            '0501234567': '994501234567',
            '050-123-45-67': '994501234567',
            '(050) 123 45 67': '994501234567',
            '50 123 45 67': '994501234567',
            '501234567': '994501234567',
            '994501234567': '994501234567',
            '+994501234567': '994501234567',
            '+994 50 123 45 67': '994501234567',
            '+994 (55) 123-45-67': '994551234567',
            '  070 123 45 67 ': '994701234567',
        }
        for prefix in ('10', '50', '51', '55', '60', '70', '77', '99'):
            cases[f'0{prefix}1234567'] = f'994{prefix}1234567'
        for raw, expected in cases.items():
            self.assertEqual(normalize_az_phone(raw), expected, raw)

    def test_invalid_numbers_rejected(self):
        for raw in [
            'hello', '12345', '012 345 67 89',  # landline prefix 12
            '040 123 45 67', '0881234567',  # unknown operator prefixes
            '+7 501 234 56 78', '+9945012345678', '99450123456',
            '050 123 45 6x', '+', '050+1234567', '9945O1234567',
        ]:
            self.assertIsNone(normalize_az_phone(raw), raw)

    def test_blank_is_empty_string(self):
        self.assertEqual(normalize_az_phone(''), '')
        self.assertEqual(normalize_az_phone('   '), '')
        self.assertEqual(normalize_az_phone(None), '')

    def test_mask_hides_middle_digits(self):
        self.assertEqual(mask_phone('994501234567'), '994*******67')


class StorePhoneWritePathTests(BaseAzClothMixin, TestCase):
    def setUp(self):
        cache.clear()
        self.seller = self.create_user('ph_seller', 'ph_seller@example.com', role=User.ROLE_SELLER)
        self.store = Store.objects.create(owner=self.seller, name='Phone Store', slug='phone-store', status=Store.STATUS_ACTIVE)
        self.client_s = self.auth_client(self.seller)

    def tearDown(self):
        cache.clear()

    def test_store_patch_normalises_whatsapp_and_phone(self):
        for raw in ['050 123 45 67', '+994501234567', '994501234567']:
            res = self.client_s.patch('/api/seller/store/', {'whatsapp_number': raw, 'phone': raw}, format='json')
            self.assertEqual(res.status_code, 200, res.content)
            self.store.refresh_from_db()
            self.assertEqual(self.store.whatsapp_number, '994501234567')
            self.assertEqual(self.store.phone, '994501234567')
            self.assertEqual(res.json()['whatsapp_number'], '994501234567')

    def test_store_patch_rejects_invalid_numbers_with_az_message(self):
        res = self.client_s.patch('/api/seller/store/', {'whatsapp_number': 'hello'}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()['whatsapp_number'], [WHATSAPP_ERROR])

        res = self.client_s.patch('/api/seller/store/', {'phone': '012 345 67 89'}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()['phone'], [PHONE_ERROR])

        self.store.refresh_from_db()
        self.assertEqual(self.store.whatsapp_number, '')
        self.assertEqual(self.store.phone, '')

    def test_store_patch_allows_blank_numbers_multipart(self):
        # Settings.tsx always sends every field as multipart, blanks included.
        self.store.whatsapp_number = '994501234567'
        self.store.save()
        res = self.client_s.patch('/api/seller/store/', {
            'name': 'Phone Store', 'description': '', 'phone': '', 'whatsapp_number': '',
            'address': '', 'instagram_url': '', 'tiktok_url': '', 'theme': 'modern',
        }, format='multipart')
        self.assertEqual(res.status_code, 200, res.content)
        self.store.refresh_from_db()
        self.assertEqual(self.store.whatsapp_number, '')

    @patch('api.auth_views._send_otp_email')
    def test_store_register_normalises_and_rejects_whatsapp(self, mock_send):
        store = Store.objects.create(name='Invite Phone', slug='invite-phone', status=Store.STATUS_INVITED)
        inv = StoreInvitation.objects.create(store=store, token=str(uuid.uuid4()))
        anon = APIClient()

        bad = anon.post('/api/auth/store-register/', {
            'token': inv.token, 'username': 'phone_owner', 'email': 'phone_owner@example.com',
            'password': 'StrongPassword123!', 'whatsapp_number': 'hello',
        }, format='json')
        self.assertEqual(bad.status_code, 400)
        self.assertEqual(bad.json()['whatsapp_number'], [WHATSAPP_ERROR])
        self.assertFalse(User.objects.filter(username='phone_owner').exists())
        inv.refresh_from_db()
        self.assertFalse(inv.is_revoked)

        cache.clear()
        ok = anon.post('/api/auth/store-register/', {
            'token': inv.token, 'username': 'phone_owner', 'email': 'phone_owner@example.com',
            'password': 'StrongPassword123!', 'whatsapp_number': '050 123 45 67',
        }, format='json')
        self.assertEqual(ok.status_code, 201, ok.content)
        store.refresh_from_db()
        self.assertEqual(store.whatsapp_number, '994501234567')


class NormalizeStorePhonesCommandTests(TestCase):
    def setUp(self):
        self.s1 = Store.objects.create(name='S1', slug='s1', whatsapp_number='+994 50 123 45 67', phone='055-111-22-33')
        self.s2 = Store.objects.create(name='S2', slug='s2', whatsapp_number='050 765 43 21')
        self.s3 = Store.objects.create(name='S3', slug='s3', whatsapp_number='not a number')
        self.s4 = Store.objects.create(name='S4', slug='s4', whatsapp_number='994701112233')
        self.s5 = Store.objects.create(name='S5', slug='s5')

    def _run(self, *args):
        out = io.StringIO()
        call_command('normalize_store_phones', *args, stdout=out)
        return out.getvalue()

    def test_dry_run_reports_without_writing(self):
        output = self._run()
        self.assertIn('DRY RUN', output)
        self.assertIn(f'store={self.s1.id} whatsapp_number:', output)
        self.assertIn('-> 994*******67', output)
        self.assertIn(f'store={self.s1.id} phone:', output)
        self.assertIn(f'store={self.s3.id} whatsapp_number:', output)
        self.assertIn('INVALID', output)
        self.assertNotIn(f'store={self.s4.id}', output)  # already normalised
        # Full numbers are never printed.
        self.assertNotIn('994501234567', output)
        self.assertNotIn('1234567', output)

        self.s1.refresh_from_db()
        self.s2.refresh_from_db()
        self.assertEqual(self.s1.whatsapp_number, '+994 50 123 45 67')
        self.assertEqual(self.s2.whatsapp_number, '050 765 43 21')

    def test_apply_writes_valid_and_leaves_invalid(self):
        output = self._run('--apply')
        self.assertIn('Applied', output)
        for s in (self.s1, self.s2, self.s3, self.s4, self.s5):
            s.refresh_from_db()
        self.assertEqual(self.s1.whatsapp_number, '994501234567')
        self.assertEqual(self.s1.phone, '994551112233')
        self.assertEqual(self.s2.whatsapp_number, '994507654321')
        self.assertEqual(self.s3.whatsapp_number, 'not a number')
        self.assertEqual(self.s4.whatsapp_number, '994701112233')
        self.assertEqual(self.s5.whatsapp_number, '')


# ---------------------------------------------------------------------------
# A3.1 Google login pre-hijack
# ---------------------------------------------------------------------------

class GoogleLoginPreHijackTests(BaseAzClothMixin, TestCase):
    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    @patch('api.auth_views.id_token.verify_oauth2_token')
    @patch('api.auth_views._send_otp_email')
    def test_unverified_password_is_discarded_on_google_login(self, mock_send, mock_verify):
        anon = APIClient()
        reg = anon.post('/api/auth/register/', {
            'username': 'squatter', 'email': 'victim@example.com', 'password': 'AttackerPass123!',
        }, format='json')
        self.assertEqual(reg.status_code, 201, reg.content)
        user = User.objects.get(email='victim@example.com')
        self.assertFalse(user.is_email_verified)
        self.assertTrue(user.check_password('AttackerPass123!'))

        mock_verify.return_value = {'email': 'victim@example.com', 'email_verified': True}
        res = anon.post('/api/auth/google/', {'token': 'fake-token'}, format='json')
        self.assertEqual(res.status_code, 200, res.content)

        user.refresh_from_db()
        self.assertTrue(user.is_email_verified)
        self.assertFalse(user.has_usable_password())
        self.assertFalse(user.check_password('AttackerPass123!'))

        login = APIClient().post('/api/auth/login/', {
            'username': 'squatter', 'password': 'AttackerPass123!',
        }, format='json')
        self.assertEqual(login.status_code, 401)

    @patch('api.auth_views.id_token.verify_oauth2_token')
    def test_verified_user_keeps_password_on_google_login(self, mock_verify):
        user = self.create_user('owner', 'owner@example.com', password='OwnerPass123!', verified=True)
        mock_verify.return_value = {'email': 'owner@example.com', 'email_verified': True}
        res = APIClient().post('/api/auth/google/', {'token': 'fake-token'}, format='json')
        self.assertEqual(res.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.check_password('OwnerPass123!'))


# ---------------------------------------------------------------------------
# A3.2 Reviewer emails
# ---------------------------------------------------------------------------

class ReviewerPrivacyTests(BaseAzClothMixin, TestCase):
    def test_public_reviews_do_not_expose_email(self):
        seller = self.create_user('rv_seller', 'rv_seller@example.com', role=User.ROLE_SELLER)
        store = Store.objects.create(owner=seller, name='RV', slug='rv', status=Store.STATUS_ACTIVE)
        product = Product.objects.create(
            store=store, name='RV Dress', slug='rv-dress', main_image=make_image_file('rv.png'),
            status=Product.STATUS_PUBLISHED,
        )
        buyer = self.create_user('rv_buyer', 'rv_buyer@example.com')
        buyer.first_name, buyer.last_name = 'Aysel', 'Məmmədova'
        buyer.save()
        ProductReview.objects.create(product=product, user=buyer, rating=5, comment='Əla')

        res = APIClient().get(f'/api/products/{product.slug}/reviews/')
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(len(body), 1)
        self.assertFalse(_contains_key(body, 'email'))
        self.assertNotIn('rv_buyer@example.com', res.content.decode())
        reviewer = body[0]['user']
        self.assertEqual(set(reviewer.keys()), {'id', 'display_name'})
        self.assertEqual(reviewer['id'], buyer.id)
        self.assertEqual(reviewer['display_name'], 'Aysel M.')
        self.assertNotIn('rv_buyer', res.content.decode())

        # Without a first name the reviewer gets a neutral name, never the username.
        anon_buyer = self.create_user('aysel.private', 'aysel.private@example.com')
        ProductReview.objects.create(product=product, user=anon_buyer, rating=4)
        res = APIClient().get(f'/api/products/{product.slug}/reviews/')
        names = {r['user']['display_name'] for r in res.json()}
        self.assertEqual(names, {'Aysel M.', 'AzCloth istifadəçisi'})
        self.assertNotIn('aysel.private', res.content.decode())


# ---------------------------------------------------------------------------
# A3.3 Seller PUT bypass + global slug uniqueness
# ---------------------------------------------------------------------------

class SellerProductWriteHardeningTests(BaseAzClothMixin, TestCase):
    def setUp(self):
        cache.clear()
        self.seller = self.create_user('hp_seller', 'hp_seller@example.com', role=User.ROLE_SELLER)
        self.store = Store.objects.create(owner=self.seller, name='HP', slug='hp', status=Store.STATUS_ACTIVE)
        self.product = Product.objects.create(
            store=self.store, name='HP Dress', slug='hp-dress', main_image=make_image_file('hp.png'),
            status=Product.STATUS_DRAFT,
        )
        ProductVariant.objects.create(product=self.product, size='M', price=Decimal('40.00'), stock=3)
        self.client_s = self.auth_client(self.seller)

    def tearDown(self):
        cache.clear()

    def test_put_returns_405_and_changes_nothing(self):
        res = self.client_s.put(f'/api/seller/products/{self.product.id}/', {
            'name': 'Hijacked', 'slug': 'other-store-slug', 'status': 'PUBLISHED',
        }, format='json')
        self.assertEqual(res.status_code, 405)
        self.product.refresh_from_db()
        self.assertEqual(self.product.name, 'HP Dress')
        self.assertEqual(self.product.slug, 'hp-dress')
        self.assertEqual(self.product.status, Product.STATUS_DRAFT)

    def test_patch_cannot_change_slug(self):
        res = self.client_s.patch(f'/api/seller/products/{self.product.id}/', {'slug': 'new-slug', 'name': 'Renamed'}, format='json')
        self.assertEqual(res.status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(self.product.slug, 'hp-dress')
        self.assertEqual(self.product.name, 'Renamed')

    def test_suspended_seller_gets_403_on_every_write(self):
        self.store.status = Store.STATUS_SUSPENDED
        self.store.save()
        pid = self.product.id
        self.assertEqual(self.client_s.patch(f'/api/seller/products/{pid}/', {'status': 'PUBLISHED'}, format='json').status_code, 403)
        # Create returns 403 even with an invalid payload (checked before validation).
        self.assertEqual(self.client_s.post('/api/seller/products/', {}, format='json').status_code, 403)
        self.assertEqual(self.client_s.post('/api/seller/products/', {
            'name': 'X', 'price': '10', 'stock': 1, 'status': 'PUBLISHED', 'main_image': make_image_file('x.png'),
        }, format='multipart').status_code, 403)
        self.assertEqual(self.client_s.delete(f'/api/seller/products/{pid}/').status_code, 403)
        self.assertEqual(self.client_s.put(f'/api/seller/products/{pid}/', {'name': 'X'}, format='json').status_code, 405)
        self.assertTrue(Product.objects.filter(pk=pid).exists())

    def test_slug_collision_across_stores_is_impossible(self):
        other_seller = self.create_user('hp_other', 'hp_other@example.com', role=User.ROLE_SELLER)
        other_store = Store.objects.create(owner=other_seller, name='Other', slug='other', status=Store.STATUS_ACTIVE)

        # Database level: unique constraint across stores.
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Product.objects.create(store=other_store, name='Dup', slug='hp-dress', main_image=make_image_file('d.png'))

        # API level: same product name in another store gets a different slug.
        res = self.auth_client(other_seller).post('/api/seller/products/', {
            'name': 'HP Dress', 'price': '25.00', 'stock': 2,
        }, format='json')
        self.assertEqual(res.status_code, 201, res.content)
        created = Product.objects.get(pk=res.json()['id'])
        self.assertNotEqual(created.slug, 'hp-dress')
        self.assertEqual(Product.objects.filter(slug=created.slug).count(), 1)

        # Bulk import also generates globally unique slugs.
        xlsx = make_xlsx_file([['HP Dress', 'Desc', 'Digər', 'M', 'Qara', 2, 30.0]])
        res = self.auth_client(other_seller).post('/api/seller/products/bulk_import/', {'file': xlsx}, format='multipart')
        self.assertEqual(res.status_code, 200, res.content)
        slugs = list(Product.objects.values_list('slug', flat=True))
        self.assertEqual(len(slugs), len(set(slugs)))

    def test_public_lookup_by_slug_still_works(self):
        self.product.status = Product.STATUS_PUBLISHED
        self.product.save()
        res = APIClient().get(f'/api/products/{self.product.slug}/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()['id'], self.product.id)

    def test_long_name_slug_fits_max_length(self):
        name = 'a' * 255
        Product.objects.create(store=self.store, name=name, slug=Product.generate_unique_slug(name), main_image=make_image_file('l.png'))
        slug = Product.generate_unique_slug(name)
        self.assertLessEqual(len(slug), 255)
        self.assertFalse(Product.objects.filter(slug=slug).exists())


# ---------------------------------------------------------------------------
# A2.4 Seller statistics inflation
# ---------------------------------------------------------------------------

class SellerStatisticsTests(BaseAzClothMixin, TestCase):
    def test_reviews_do_not_inflate_views_or_clicks(self):
        seller = self.create_user('st_seller', 'st_seller@example.com', role=User.ROLE_SELLER)
        store = Store.objects.create(owner=seller, name='ST', slug='st', status=Store.STATUS_ACTIVE)
        p1 = Product.objects.create(store=store, name='P1', slug='st-p1', main_image=make_image_file('1.png'),
                                    status=Product.STATUS_PUBLISHED, views_count=60, whatsapp_clicks=7)
        Product.objects.create(store=store, name='P2', slug='st-p2', main_image=make_image_file('2.png'),
                               status=Product.STATUS_PUBLISHED, views_count=40, whatsapp_clicks=3)
        ratings = [5, 4, 3]
        for i, rating in enumerate(ratings):
            buyer = self.create_user(f'st_b{i}', f'st_b{i}@example.com')
            ProductReview.objects.create(product=p1, user=buyer, rating=rating)
        hidden_buyer = self.create_user('st_hidden', 'st_hidden@example.com')
        ProductReview.objects.create(product=p1, user=hidden_buyer, rating=1, status=ProductReview.STATUS_HIDDEN)

        res = self.auth_client(seller).get('/api/seller/statistics/')
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data['total_views'], 100)
        self.assertEqual(data['total_whatsapp_clicks'], 10)
        self.assertEqual(data['total_reviews'], 3)
        self.assertEqual(data['avg_rating'], 4.0)
        self.assertEqual(data['total_products'], 2)
        self.assertEqual(data['active_products'], 2)


# ---------------------------------------------------------------------------
# A2.5 Store PATCH validation
# ---------------------------------------------------------------------------

class StorePatchValidationTests(BaseAzClothMixin, TestCase):
    def setUp(self):
        self.seller = self.create_user('sp_seller', 'sp_seller@example.com', role=User.ROLE_SELLER)
        self.store = Store.objects.create(owner=self.seller, name='SP Store', slug='sp-store', status=Store.STATUS_ACTIVE)
        self.client_s = self.auth_client(self.seller)

    def test_empty_name_returns_400(self):
        for value in ['', '   ', None]:
            res = self.client_s.patch('/api/seller/store/', {'name': value}, format='json')
            self.assertEqual(res.status_code, 400, value)
            self.assertIn('name', res.json())
        self.store.refresh_from_db()
        self.assertEqual(self.store.name, 'SP Store')

    def test_300_char_name_returns_400(self):
        res = self.client_s.patch('/api/seller/store/', {'name': 'N' * 300}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()['name'], ['Mağaza adı maksimum 255 simvol ola bilər.'])

    def test_null_description_returns_400_not_500(self):
        res = self.client_s.patch('/api/seller/store/', {'description': None}, format='json')
        self.assertEqual(res.status_code, 400)

    def test_invalid_theme_returns_400(self):
        res = self.client_s.patch('/api/seller/store/', {'theme': 'neon'}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()['theme'], ['Yanlış mağaza teması.'])

    def test_valid_patch_returns_200(self):
        res = self.client_s.patch('/api/seller/store/', {
            'name': '  New Name  ', 'description': 'Desc', 'address': 'Bakı',
            'instagram_url': 'https://instagram.com/sp', 'theme': 'minimal',
            'whatsapp_number': '055 123 45 67',
        }, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.store.refresh_from_db()
        self.assertEqual(self.store.name, 'New Name')
        self.assertEqual(self.store.theme, 'minimal')
        self.assertEqual(self.store.whatsapp_number, '994551234567')
        self.assertEqual(self.store.slug, 'sp-store')

    def test_logo_upload_still_works_with_text_fields(self):
        res = self.client_s.patch('/api/seller/store/', {
            'name': 'With Logo', 'logo': make_image_file('logo.png'),
        }, format='multipart')
        self.assertEqual(res.status_code, 200, res.content)
        self.store.refresh_from_db()
        self.assertEqual(self.store.name, 'With Logo')
        self.assertTrue(self.store.logo)

    def test_seller_cannot_patch_non_profile_fields(self):
        res = self.client_s.patch('/api/seller/store/', {'slug': 'hijack', 'suspension_reason': 'x'}, format='json')
        self.assertEqual(res.status_code, 200)
        self.store.refresh_from_db()
        self.assertEqual(self.store.slug, 'sp-store')
        self.assertIsNone(self.store.suspension_reason)


# ---------------------------------------------------------------------------
# A2.6 Publishing rules
# ---------------------------------------------------------------------------

class PublishingRulesTests(BaseAzClothMixin, TestCase):
    def setUp(self):
        cache.clear()
        self.seller = self.create_user('pr_seller', 'pr_seller@example.com', role=User.ROLE_SELLER)
        self.store = Store.objects.create(owner=self.seller, name='PR', slug='pr', status=Store.STATUS_ACTIVE)
        self.category = Category.objects.create(name='Digər', slug='diger')
        self.client_s = self.auth_client(self.seller)

    def tearDown(self):
        cache.clear()

    def _draft(self, with_image=True, price=Decimal('20.00')):
        product = Product.objects.create(
            store=self.store, name='Draft', slug=f'draft-{uuid.uuid4().hex[:6]}',
            main_image=make_image_file('d.png') if with_image else '',
            status=Product.STATUS_DRAFT,
        )
        if price is not None:
            ProductVariant.objects.create(product=product, size='M', price=price, stock=1)
        return product

    # create
    def test_create_published_without_image_rejected(self):
        res = self.client_s.post('/api/seller/products/', {
            'name': 'No Img', 'price': '10.00', 'stock': 1, 'status': 'PUBLISHED',
        }, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()['main_image'], [PUBLISH_IMAGE_ERROR])
        self.assertFalse(Product.objects.filter(name='No Img').exists())

    def test_create_with_zero_price_rejected(self):
        res = self.client_s.post('/api/seller/products/', {
            'name': 'Zero', 'price': '0', 'stock': 1, 'status': 'PUBLISHED', 'main_image': make_image_file('z.png'),
        }, format='multipart')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()['price'], ['Qiymət 0-dan böyük olmalıdır.'])

    def test_create_draft_without_image_allowed(self):
        res = self.client_s.post('/api/seller/products/', {'name': 'Draft OK', 'price': '10.00', 'stock': 1}, format='json')
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(Product.objects.get(name='Draft OK').status, Product.STATUS_DRAFT)

    def test_create_published_with_image_and_price_allowed(self):
        res = self.client_s.post('/api/seller/products/', {
            'name': 'Good', 'price': '10.00', 'stock': 1, 'status': 'PUBLISHED', 'main_image': make_image_file('g.png'),
        }, format='multipart')
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(Product.objects.get(name='Good').status, Product.STATUS_PUBLISHED)

    # status change / partial_update
    def test_publish_without_image_rejected(self):
        product = self._draft(with_image=False)
        res = self.client_s.patch(f'/api/seller/products/{product.id}/', {'status': 'PUBLISHED'}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()['error'], PUBLISH_IMAGE_ERROR)
        product.refresh_from_db()
        self.assertEqual(product.status, Product.STATUS_DRAFT)

    def test_publish_with_image_upload_in_same_patch_allowed(self):
        product = self._draft(with_image=False)
        res = self.client_s.patch(f'/api/seller/products/{product.id}/', {
            'status': 'PUBLISHED', 'main_image': make_image_file('new.png'),
        }, format='multipart')
        self.assertEqual(res.status_code, 200, res.content)
        product.refresh_from_db()
        self.assertEqual(product.status, Product.STATUS_PUBLISHED)

    def test_publish_without_variant_rejected(self):
        product = self._draft(price=None)
        res = self.client_s.patch(f'/api/seller/products/{product.id}/', {'status': 'PUBLISHED'}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()['error'], PUBLISH_VARIANT_ERROR)

    def test_publish_with_only_zero_priced_legacy_variant_rejected(self):
        product = self._draft(price=Decimal('0.00'))
        res = self.client_s.patch(f'/api/seller/products/{product.id}/', {'status': 'PUBLISHED'}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()['error'], PUBLISH_VARIANT_ERROR)

    def test_publish_valid_product_allowed_and_unpublish_always_allowed(self):
        product = self._draft()
        res = self.client_s.patch(f'/api/seller/products/{product.id}/', {'status': 'PUBLISHED'}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        res = self.client_s.patch(f'/api/seller/products/{product.id}/', {'status': 'DRAFT'}, format='json')
        self.assertEqual(res.status_code, 200)

    def test_variant_price_zero_rejected_on_edit_and_add(self):
        product = self._draft()
        variant = product.variants.get()
        res = self.client_s.patch(f'/api/seller/products/{product.id}/', {
            'variants': [{'id': variant.id, 'size': 'M', 'price': '0', 'stock': 1}],
        }, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()['error'], VARIANT_PRICE_ERROR)

        res = self.client_s.patch(f'/api/seller/products/{product.id}/', {
            'variants': [{'id': variant.id, 'size': 'M', 'price': '20', 'stock': 1}, {'size': 'L', 'price': '-5', 'stock': 1}],
        }, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()['error'], VARIANT_PRICE_ERROR)
        self.assertEqual(product.variants.count(), 1)
        variant.refresh_from_db()
        self.assertEqual(variant.price, Decimal('20.00'))

    def test_variant_price_nan_or_infinite_rejected_not_500(self):
        product = self._draft()
        for bad in ['NaN', 'Infinity', '1e20']:
            res = self.client_s.patch(f'/api/seller/products/{product.id}/', {
                'variants': [{'size': 'M', 'price': bad, 'stock': 1}],
            }, format='json')
            self.assertEqual(res.status_code, 400, bad)

    def test_edit_legacy_published_product_must_meet_rules_or_unpublish(self):
        # A legacy PUBLISHED product with no priced variant cannot be saved as
        # PUBLISHED, but the seller can fix it in the same request or unpublish.
        product = self._draft(price=None)
        Product.objects.filter(pk=product.pk).update(status=Product.STATUS_PUBLISHED)
        res = self.client_s.patch(f'/api/seller/products/{product.id}/', {'name': 'Renamed'}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()['error'], PUBLISH_VARIANT_ERROR)

        res = self.client_s.patch(f'/api/seller/products/{product.id}/', {
            'name': 'Renamed', 'variants': [{'size': 'M', 'price': '15', 'stock': 1}],
        }, format='json')
        self.assertEqual(res.status_code, 200, res.content)

        product2 = self._draft(price=None)
        Product.objects.filter(pk=product2.pk).update(status=Product.STATUS_PUBLISHED)
        res = self.client_s.patch(f'/api/seller/products/{product2.id}/', {'status': 'DRAFT'}, format='json')
        self.assertEqual(res.status_code, 200, res.content)

    def test_bulk_import_creates_drafts_without_image_and_rejects_zero_price(self):
        xlsx = make_xlsx_file([['Imported', 'Desc', 'Digər', 'M', 'Qara', 2, 30.0]])
        res = self.client_s.post('/api/seller/products/bulk_import/', {'file': xlsx}, format='multipart')
        self.assertEqual(res.status_code, 200, res.content)
        imported = Product.objects.get(name='Imported')
        self.assertEqual(imported.status, Product.STATUS_DRAFT)
        self.assertFalse(imported.main_image)

        zero = make_xlsx_file([['Zero Import', 'Desc', 'Digər', 'M', 'Qara', 2, 0]])
        res = self.client_s.post('/api/seller/products/bulk_import/', {'file': zero}, format='multipart')
        self.assertEqual(res.status_code, 400)
        self.assertIn('Qiymət 0-dan böyük olmalıdır', res.json()['error'])
        self.assertFalse(Product.objects.filter(name='Zero Import').exists())

        # The imported draft cannot be published until it has an image.
        res = self.client_s.patch(f'/api/seller/products/{imported.id}/', {'status': 'PUBLISHED'}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()['error'], PUBLISH_IMAGE_ERROR)


# ---------------------------------------------------------------------------
# QA follow-up: shared price/stock rules, slugs
# ---------------------------------------------------------------------------

class SharedPriceStockRuleTests(SimpleTestCase):
    def test_price_rules(self):
        from rest_framework.exceptions import ValidationError
        from api.validators import validate_variant_price
        self.assertEqual(validate_variant_price('49.9'), Decimal('49.90'))
        self.assertEqual(validate_variant_price(10), Decimal('10.00'))
        self.assertEqual(validate_variant_price('99999999.99'), Decimal('99999999.99'))
        for bad in ['0', '-1', '0.001', '0.004', '10.005', '99999999.999', '100000000',
                    'NaN', 'Infinity', 'abc', '', None, True]:
            with self.assertRaises(ValidationError, msg=repr(bad)):
                validate_variant_price(bad)

    def test_stock_rules(self):
        from rest_framework.exceptions import ValidationError
        from api.validators import validate_variant_stock
        self.assertEqual(validate_variant_stock('5'), 5)
        self.assertEqual(validate_variant_stock(5.0), 5)
        self.assertEqual(validate_variant_stock(1_000_000), 1_000_000)
        for bad in [-1, 1_000_001, '1.5', 'abc', None, 'NaN', True]:
            with self.assertRaises(ValidationError, msg=repr(bad)):
                validate_variant_stock(bad)


class PriceStockEndpointTests(BaseAzClothMixin, TestCase):
    def setUp(self):
        cache.clear()
        self.seller = self.create_user('ps_seller', 'ps_seller@example.com', role=User.ROLE_SELLER)
        self.store = Store.objects.create(owner=self.seller, name='PS', slug='ps', status=Store.STATUS_ACTIVE)
        Category.objects.create(name='Digər', slug='diger')
        self.client_s = self.auth_client(self.seller)
        self.product = Product.objects.create(store=self.store, name='PS', slug='ps-p', main_image=make_image_file('p.png'))
        ProductVariant.objects.create(product=self.product, size='M', price=Decimal('10.00'), stock=1)

    def tearDown(self):
        cache.clear()

    def test_create_rejects_out_of_range_price_and_stock(self):
        for price, stock in [('99999999.999', 1), ('0.001', 1), ('10', 1_000_001), ('10', -1)]:
            res = self.client_s.post('/api/seller/products/', {'name': 'X', 'price': price, 'stock': stock}, format='json')
            self.assertEqual(res.status_code, 400, (price, stock))
        self.assertEqual(Product.objects.filter(name='X').count(), 0)

    def test_patch_rejects_out_of_range_price_and_stock(self):
        for v in [{'price': '99999999.999', 'stock': 1}, {'price': '10.001', 'stock': 1},
                  {'price': '10', 'stock': 1_000_001}, {'price': '10', 'stock': 'lots'}]:
            res = self.client_s.patch(f'/api/seller/products/{self.product.id}/', {'variants': [dict(v, size='M')]}, format='json')
            self.assertEqual(res.status_code, 400, v)
        self.assertEqual(self.product.variants.get().price, Decimal('10.00'))

    def test_bulk_import_rejects_out_of_range_stock(self):
        xlsx = make_xlsx_file([['Big', '', 'Digər', 'M', '', 1_000_001, 10]])
        res = self.client_s.post('/api/seller/products/bulk_import/', {'file': xlsx}, format='multipart')
        self.assertEqual(res.status_code, 400)
        self.assertFalse(Product.objects.filter(name='Big').exists())

    def test_patch_response_contains_new_variant_ids(self):
        res = self.client_s.patch(f'/api/seller/products/{self.product.id}/', {
            'variants': [{'size': 'L', 'price': '12.50', 'stock': 2}],
        }, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        variants = res.json()['variants']
        self.assertEqual(len(variants), 1)
        self.assertEqual(variants[0]['id'], self.product.variants.get().id)
        self.assertEqual(variants[0]['price'], '12.50')


class SlugGenerationTests(BaseAzClothMixin, TestCase):
    def setUp(self):
        self.store = Store.objects.create(name='SG', slug='sg', status=Store.STATUS_ACTIVE)

    def test_azerbaijani_transliteration(self):
        self.assertEqual(Product.generate_unique_slug('Qırmızı Şərf'), 'qirmizi-serf')
        self.assertEqual(Product.generate_unique_slug('ÇÖĞÜŞ İƏ gödəkçə'), 'cogus-ie-godekce')

    def test_empty_slug_uses_random_suffix(self):
        slug = Product.generate_unique_slug('!!! ***')
        self.assertRegex(slug, r'^product-[0-9a-f]{6}$')

    def test_existing_slug_is_not_changed_on_save(self):
        p = Product.objects.create(store=self.store, name='Old Name', slug='legacy-slug', main_image=make_image_file('a.png'))
        p.name = 'Qırmızı Şərf'
        p.save()
        p.refresh_from_db()
        self.assertEqual(p.slug, 'legacy-slug')

    def test_save_with_unique_slug_retries_on_race(self):
        Product.objects.create(store=self.store, name='Race', slug='race', main_image=make_image_file('r.png'))
        # Simulate the race: the pre-check returned a slug that is now taken.
        p = Product(store=self.store, name='Race', slug='race', main_image=make_image_file('r2.png'))
        p.save_with_unique_slug()
        self.assertRegex(p.slug, r'^race-[0-9a-f]{6}$')
        self.assertEqual(Product.objects.filter(name='Race').count(), 2)
