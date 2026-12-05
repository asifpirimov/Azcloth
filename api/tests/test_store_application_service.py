"""Open store registration: application validation, snapshot and submit service."""

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from rest_framework.exceptions import ValidationError

from apps.common.models import AuditLog
from apps.stores.applications import (
    clean_application_fields,
    snapshot,
    submit_application,
)
from apps.stores.models import Store

User = get_user_model()

REQUIRED_MSG = 'Bu sahə tələb olunur.'


def valid_online(**overrides):
    data = {'name': 'Moda', 'whatsapp_number': '050 123 45 67', 'store_type': 'ONLINE'}
    data.update(overrides)
    return data


def valid_physical(**overrides):
    data = valid_online(store_type='PHYSICAL', city='Bakı', district='Nəsimi', address='Fizuli 1')
    data.update(overrides)
    return data


class CleanApplicationFieldsTests(SimpleTestCase):
    def test_online_clears_address_fields(self):
        cleaned = clean_application_fields(
            valid_online(city='Bakı', district='Nəsimi', address='Fizuli 1')
        )
        self.assertEqual((cleaned['city'], cleaned['district'], cleaned['address']), ('', '', ''))

    def test_physical_requires_city_district_address(self):
        with self.assertRaises(ValidationError) as ctx:
            clean_application_fields(valid_online(store_type='PHYSICAL'))
        self.assertEqual(set(ctx.exception.detail), {'city', 'district', 'address'})
        self.assertEqual(str(ctx.exception.detail['city'][0]), REQUIRED_MSG)

    def test_physical_whitespace_counts_as_missing(self):
        with self.assertRaises(ValidationError) as ctx:
            clean_application_fields(valid_physical(city='   ', district=' ', address='\t'))
        self.assertEqual(set(ctx.exception.detail), {'city', 'district', 'address'})

    def test_physical_valid_is_stripped(self):
        cleaned = clean_application_fields(valid_physical(name='  Moda ', city=' Bakı '))
        self.assertEqual(cleaned['name'], 'Moda')
        self.assertEqual(cleaned['city'], 'Bakı')
        self.assertEqual(cleaned['store_type'], 'PHYSICAL')

    def test_socials_optional(self):
        cleaned = clean_application_fields(valid_online())
        self.assertEqual(cleaned['instagram_url'], '')
        self.assertEqual(cleaned['tiktok_url'], '')
        self.assertEqual(cleaned['other_url'], '')
        self.assertEqual(cleaned['description'], '')
        self.assertEqual(cleaned['phone'], '')

    def test_bad_url_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            clean_application_fields(valid_online(instagram_url='javascript:alert(1)'))
        self.assertEqual(set(ctx.exception.detail), {'instagram_url'})

    def test_invalid_store_type(self):
        with self.assertRaises(ValidationError) as ctx:
            clean_application_fields(valid_online(store_type='MARKET'))
        self.assertEqual(
            str(ctx.exception.detail['store_type'][0]),
            'Mağaza növü ONLINE və ya PHYSICAL olmalıdır.',
        )

    def test_missing_name_and_store_type_collected_together(self):
        with self.assertRaises(ValidationError) as ctx:
            clean_application_fields({'whatsapp_number': '050 123 45 67', 'name': '  '})
        self.assertEqual(set(ctx.exception.detail), {'name', 'store_type'})
        self.assertEqual(str(ctx.exception.detail['name'][0]), REQUIRED_MSG)
        self.assertEqual(str(ctx.exception.detail['store_type'][0]), REQUIRED_MSG)

    def test_whatsapp_required_and_validated(self):
        with self.assertRaises(ValidationError) as ctx:
            clean_application_fields(valid_online(whatsapp_number=''))
        self.assertEqual(set(ctx.exception.detail), {'whatsapp_number'})
        with self.assertRaises(ValidationError) as ctx:
            clean_application_fields(valid_online(whatsapp_number='123'))
        self.assertEqual(set(ctx.exception.detail), {'whatsapp_number'})
        cleaned = clean_application_fields(valid_online())
        self.assertTrue(cleaned['whatsapp_number'].startswith('994'))

    def test_unknown_keys_ignored(self):
        cleaned = clean_application_fields(valid_online(owner_email='a@b.az', junk=1))
        self.assertNotIn('owner_email', cleaned)
        self.assertNotIn('junk', cleaned)

    def test_partial_validates_only_given_keys(self):
        self.assertEqual(clean_application_fields({'name': ' Yeni '}, partial=True), {'name': 'Yeni'})
        with self.assertRaises(ValidationError) as ctx:
            clean_application_fields({'name': ''}, partial=True)
        self.assertEqual(set(ctx.exception.detail), {'name'})

    def test_partial_online_forces_blank_address_fields(self):
        cleaned = clean_application_fields({'store_type': 'ONLINE'}, partial=True)
        self.assertEqual(
            cleaned, {'store_type': 'ONLINE', 'city': '', 'district': '', 'address': ''}
        )

    def test_partial_physical_does_not_require_address_fields(self):
        self.assertEqual(
            clean_application_fields({'store_type': 'PHYSICAL'}, partial=True),
            {'store_type': 'PHYSICAL'},
        )


class SnapshotAndSubmitTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username='owner', email='owner@example.com', password='x',
            first_name='Aysel', last_name='Məmmədova',
        )
        self.store = Store.objects.create(
            name='Moda', slug='moda', owner=self.owner, whatsapp_number='+994501234567',
            store_type='ONLINE', admin_note='internal only',
        )

    def test_snapshot_has_owner_contact_and_no_admin_note(self):
        snap = snapshot(self.store)
        self.assertEqual(snap['name'], 'Moda')
        self.assertEqual(snap['whatsapp_number'], '+994501234567')
        self.assertEqual(snap['owner_first_name'], 'Aysel')
        self.assertEqual(snap['owner_last_name'], 'Məmmədova')
        self.assertEqual(snap['owner_email'], 'owner@example.com')
        self.assertEqual(snap['owner_username'], 'owner')
        self.assertNotIn('admin_note', snap)
        for key in ('phone', 'store_type', 'city', 'district', 'address',
                    'instagram_url', 'tiktok_url', 'other_url', 'description'):
            self.assertIn(key, snap)

    def test_snapshot_roundtrips_through_clean(self):
        cleaned = clean_application_fields(snapshot(self.store))
        self.assertEqual(cleaned['name'], 'Moda')

    def test_submit_creates_row_and_audit(self):
        first = submit_application(self.store, self.owner)
        self.assertEqual(first.store, self.store)
        self.assertEqual(first.submitted_by, self.owner)
        self.assertEqual(first.data['name'], 'Moda')
        self.assertEqual(first.decision, 'PENDING')
        self.assertTrue(AuditLog.objects.filter(
            actor=self.owner, action='store_application_submitted', target_type='Store',
            target_id=str(self.store.pk),
        ).exists())

        self.store.name = 'Moda 2'
        self.store.save()
        second = submit_application(self.store, self.owner)
        self.assertTrue(AuditLog.objects.filter(
            actor=self.owner, action='store_application_resubmitted', target_type='Store',
            target_id=str(self.store.pk),
        ).exists())
        self.assertEqual(self.store.applications.count(), 2)
        first.refresh_from_db()
        self.assertEqual(first.data['name'], 'Moda')
        self.assertEqual(second.data['name'], 'Moda 2')


class LengthLimitTests(SimpleTestCase):
    def test_each_limit_rejected_with_message(self):
        from apps.stores.applications import LENGTH_LIMITED_FIELDS
        long_url = 'https://example.com/' + 'a' * 200
        values = {
            'name': 'n' * 256, 'city': 'c' * 101, 'district': 'd' * 101,
            'instagram_url': long_url, 'tiktok_url': long_url, 'other_url': long_url,
        }
        for key, value in values.items():
            with self.subTest(field=key):
                limit = Store._meta.get_field(key).max_length
                with self.assertRaises(ValidationError) as ctx:
                    clean_application_fields(valid_physical(**{key: value}))
                self.assertEqual(ctx.exception.detail[key], [f'Maksimum {limit} simvol ola bilər.'])
        for key in ('phone', 'whatsapp_number'):
            self.assertIn(key, LENGTH_LIMITED_FIELDS)

    def test_limit_applies_in_partial_mode(self):
        with self.assertRaises(ValidationError) as ctx:
            clean_application_fields({'name': 'n' * 256}, partial=True)
        self.assertIn('name', ctx.exception.detail)

    def test_value_at_limit_accepted(self):
        cleaned = clean_application_fields(valid_physical(name='n' * 255, city='c' * 100))
        self.assertEqual(len(cleaned['name']), 255)


class UniqueSlugLengthTests(TestCase):
    def test_long_name_with_collision_fits_slug_field(self):
        from apps.stores.applications import unique_store_slug
        name = 'a' * 255
        first = unique_store_slug(name)
        self.assertEqual(len(first), 255)
        Store.objects.create(name=name, slug=first)
        second = unique_store_slug(name)
        self.assertNotEqual(first, second)
        self.assertLessEqual(len(second), 255)
        self.assertTrue(second.endswith('-1'))
