"""Open store registration: data model and invitation revocation migration."""

import importlib

from django.apps import apps as django_apps
from django.db.models import ProtectedError
from django.test import TestCase

from apps.stores.models import Store, StoreApplication, StoreInvitation


class StoreApplicationModelTests(TestCase):
    def test_new_store_defaults_to_pending_email(self):
        store = Store.objects.create(name='X', slug='x')
        self.assertEqual(store.status, 'PENDING_EMAIL')

    def test_legacy_statuses_still_valid(self):
        for i, status in enumerate(['ACTIVE', 'INACTIVE', 'SUSPENDED', 'INVITED']):
            store = Store.objects.create(name=f'S{i}', slug=f's{i}', status=status)
            store.full_clean()
            store.refresh_from_db()
            self.assertEqual(store.status, status)

    def test_application_snapshot_row(self):
        store = Store.objects.create(name='X', slug='x')
        app = StoreApplication.objects.create(store=store, data={'name': 'X'})
        self.assertEqual(app.decision, 'PENDING')
        self.assertEqual(app.decision, StoreApplication.DECISION_PENDING)
        self.assertEqual(store.applications.count(), 1)

    def test_store_with_applications_cannot_be_deleted(self):
        store = Store.objects.create(name='X', slug='x')
        StoreApplication.objects.create(store=store, data={})
        with self.assertRaises(ProtectedError):
            store.delete()


class RevokeOpenInvitationsMigrationTests(TestCase):
    def test_revoke_open_invitations_migration(self):
        module = importlib.import_module(
            'apps.stores.migrations.0007_revoke_open_invitations')
        s1 = Store.objects.create(name='A', slug='a', status='INVITED')
        s2 = Store.objects.create(name='B', slug='b', status='INVITED')
        open_inv = StoreInvitation.objects.create(store=s1, token='t1')
        revoked_inv = StoreInvitation.objects.create(
            store=s2, token='t2', is_revoked=True)

        module.revoke(django_apps, None)
        open_inv.refresh_from_db()
        revoked_inv.refresh_from_db()
        self.assertTrue(open_inv.is_revoked)
        self.assertTrue(revoked_inv.is_revoked)

        module.revoke(django_apps, None)  # idempotent
        open_inv.refresh_from_db()
        self.assertTrue(open_inv.is_revoked)
