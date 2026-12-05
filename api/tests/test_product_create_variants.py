"""Creating a product with a list of variants in one request."""

import json

from django.test import TestCase

from api.tests.test_security_and_api import BaseAzClothMixin
from apps.accounts.models import User
from apps.products.models import Product, ProductVariant
from apps.stores.models import Store

URL = '/api/seller/products/'


class ProductCreateVariantsTests(BaseAzClothMixin, TestCase):
    def setUp(self):
        self.seller = self.create_user('var_seller', 'var_seller@example.com', role=User.ROLE_SELLER)
        self.store = Store.objects.create(
            owner=self.seller, name='Var Store', slug='var-store', status=Store.STATUS_ACTIVE,
        )
        self.client = self.auth_client(self.seller)

    def post(self, variants, **extra):
        data = {'name': 'Köynək', 'status': 'DRAFT'}
        data.update(extra)
        if variants is not None:
            data['variants'] = variants if isinstance(variants, str) else json.dumps(variants)
        return self.client.post(URL, data, format='multipart')

    @staticmethod
    def item(size='M', color='Qara', price='30', stock=1):
        return {'size': size, 'color': color, 'price': price, 'stock': stock}

    def assertError(self, res, msg):
        self.assertEqual(res.status_code, 400, res.content)
        self.assertIn(msg, json.dumps(res.json(), ensure_ascii=False))

    def test_creates_all_variants(self):
        res = self.post([
            self.item('S', 'Qara', '30', 5),
            self.item('S', 'Ağ', '30', 2),
            self.item('M', 'Qara', '30', 4),
        ])
        self.assertEqual(res.status_code, 201, res.content)
        product = Product.objects.get(id=res.json()['id'])
        got = [(v.sku, v.size, v.color, str(v.price), v.stock) for v in product.variants.order_by('id')]
        self.assertEqual(got, [
            (f'SKU-{product.id}', 'S', 'Qara', '30.00', 5),
            (f'SKU-{product.id}-2', 'S', 'Ağ', '30.00', 2),
            (f'SKU-{product.id}-3', 'M', 'Qara', '30.00', 4),
        ])

    def test_variant_with_blank_size_and_color(self):
        res = self.post([{'size': '', 'color': '', 'price': '15', 'stock': 3}])
        self.assertEqual(res.status_code, 201, res.content)
        variants = list(ProductVariant.objects.filter(product_id=res.json()['id']))
        self.assertEqual(len(variants), 1)
        self.assertEqual((variants[0].size, variants[0].color), ('', ''))

    def test_duplicate_pair_case_insensitive(self):
        before = Product.objects.count()
        res = self.post([self.item(' m ', 'Qara'), self.item('M', 'Qara')])
        self.assertError(res, 'Eyni ölçü və rəng birdən çox dəfə əlavə edilib.')
        self.assertEqual(Product.objects.count(), before)

    def test_too_many_variants(self):
        res = self.post([self.item(str(i), 'Qara') for i in range(101)])
        self.assertError(res, 'Ən çox 100 variant əlavə edilə bilər.')

    def test_empty_list(self):
        self.assertError(self.post([]), 'Ən azı bir variant əlavə edin.')

    def test_bad_json(self):
        self.assertError(self.post('not json'), 'Variant məlumatları düzgün JSON formatında deyil.')

    def test_not_a_list(self):
        self.assertError(self.post('{"a":1}'), 'Variant məlumatları siyahı formatında olmalıdır.')

    def test_item_not_object(self):
        self.assertError(self.post('[1]'), 'Hər bir variant obyekt formatında olmalıdır.')

    def test_bad_item_rolls_back_everything(self):
        products, variants = Product.objects.count(), ProductVariant.objects.count()
        res = self.post([self.item('S'), self.item('M', price='0')])
        self.assertEqual(res.status_code, 400, res.content)
        self.assertEqual(Product.objects.count(), products)
        self.assertEqual(ProductVariant.objects.count(), variants)

    def test_size_too_long(self):
        self.assertError(self.post([self.item('x' * 51)]), 'Ölçü maksimum 50 simvol ola bilər.')

    def test_single_variant_request_still_works(self):
        res = self.client.post(
            URL, {'name': 'Köynək', 'price': '20', 'stock': 2, 'size': 'L', 'color': 'Ağ'}, format='multipart',
        )
        self.assertEqual(res.status_code, 201, res.content)
        v = ProductVariant.objects.get(product_id=res.json()['id'])
        self.assertEqual((v.size, v.color, str(v.price), v.stock), ('L', 'Ağ', '20.00', 2))

    def test_published_with_variants_still_needs_image(self):
        res = self.post([self.item()], status='PUBLISHED')
        self.assertEqual(res.status_code, 400, res.content)
        self.assertIn('main_image', res.json())

    def test_pending_store_cannot_create(self):
        self.store.status = Store.STATUS_PENDING
        self.store.save()
        self.assertEqual(self.post([self.item()]).status_code, 403)
