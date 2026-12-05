"""Admin review API for store applications; the invite API is gone."""

from datetime import timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.db.models.query import QuerySet
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.common.models import AuditLog
from apps.stores.applications import submit_application
from apps.stores.models import Store, StoreApplication

from .test_store_status_authorization import auth_client, make_user

LIST = '/api/admin/applications/'
STALE_MSG = 'Müraciətin statusu dəyişib. Səhifəni yeniləyin.'
REASON_MSG = 'Rədd etmək üçün səbəb qeyd edilməlidir.'
NEW_STATUS_MSG = 'Yeni mağaza yalnız müraciət təsdiqlənərək aktivləşdirilir.'


def detail(store_id):
    return f'{LIST}{store_id}/'


def decision(store_id):
    return f'{LIST}{store_id}/decision/'


class Base(TestCase):
    def setUp(self):
        cache.clear()
        self.admin = make_user('rev_admin', User.ROLE_ADMIN)
        self.client_a = auth_client(self.admin)
        self.seller = make_user('rev_seller', User.ROLE_SELLER, first_name='Aysel', last_name='Quliyeva')
        self.store = self.make_store(self.seller, 'Review Store', 'review-store')

    def make_store(self, owner, name, slug, status=Store.STATUS_PENDING, submit=True):
        store = Store.objects.create(
            owner=owner, name=name, slug=slug, status=status, store_type=Store.TYPE_PHYSICAL,
            city='Bakı', district='Nəsimi', address='Nizami 1',
            whatsapp_number='994501234567', admin_note='ADMIN-ONLY',
        )
        if submit:
            submit_application(store, owner)
        return store

    def current_status(self, store=None):
        return Store.objects.get(pk=(store or self.store).pk).status


class PermissionTests(Base):
    def test_non_admin_forbidden(self):
        anon = APIClient()
        for url, method in ((LIST, 'get'), (detail(self.store.id), 'get'), (decision(self.store.id), 'post')):
            self.assertEqual(getattr(anon, method)(url).status_code, 401, url)
            self.assertEqual(getattr(auth_client(self.seller), method)(url).status_code, 403, url)


class QueueTests(Base):
    def test_queue_lists_pending_oldest_first(self):
        owner2 = make_user('rev_seller2', User.ROLE_SELLER)
        newer = self.make_store(owner2, 'Newer', 'newer')
        older_owner = make_user('rev_seller3', User.ROLE_SELLER)
        oldest = self.make_store(older_owner, 'Oldest', 'oldest')
        StoreApplication.objects.filter(store=oldest).update(submitted_at=timezone.now() - timedelta(days=5))
        StoreApplication.objects.filter(store=self.store).update(submitted_at=timezone.now() - timedelta(days=2))
        # Not in the PENDING queue.
        self.make_store(make_user('rev_s4', User.ROLE_SELLER), 'Active', 'active', status=Store.STATUS_ACTIVE)

        res = self.client_a.get(LIST)
        self.assertEqual(res.status_code, 200, res.content)
        body = res.json()
        self.assertEqual(body['count'], 3)
        names = [item['name'] for item in body['results']]
        self.assertEqual(names, ['Oldest', 'Review Store', 'Newer'])
        first = body['results'][1]
        self.assertEqual(set(first), {
            'store_id', 'name', 'store_type', 'city', 'owner_name', 'submitted_at', 'resubmission_count',
        })
        self.assertEqual(first['store_id'], self.store.id)
        self.assertEqual(first['owner_name'], 'Aysel Quliyeva')
        self.assertEqual(first['resubmission_count'], 0)
        self.assertNotIn('ADMIN-ONLY', str(body))

    def test_rejected_and_approved_filters_and_resubmission_count(self):
        StoreApplication.objects.filter(store=self.store).update(decision='REJECTED', rejection_reason='x')
        Store.objects.filter(pk=self.store.pk).update(status=Store.STATUS_REJECTED)
        submit_application(self.store, self.seller)  # second row (resubmission)
        Store.objects.filter(pk=self.store.pk).update(status=Store.STATUS_REJECTED)

        res = self.client_a.get(LIST, {'status': 'REJECTED'})
        self.assertEqual([i['store_id'] for i in res.json()['results']], [self.store.id])
        self.assertEqual(res.json()['results'][0]['resubmission_count'], 1)
        self.assertEqual(self.client_a.get(LIST).json()['count'], 0)

        approved = self.make_store(make_user('rev_s5', User.ROLE_SELLER), 'Approved', 'approved')
        self.client_a.post(decision(approved.id), {'action': 'approve'}, format='json')
        res = self.client_a.get(LIST, {'status': 'APPROVED'})
        self.assertEqual([i['store_id'] for i in res.json()['results']], [approved.id])

    def test_unknown_status_filter_is_400(self):
        self.assertEqual(self.client_a.get(LIST, {'status': 'NOPE'}).status_code, 400)


class DetailTests(Base):
    def test_detail_shows_all_fields_and_history(self):
        res = self.client_a.get(detail(self.store.id))
        self.assertEqual(res.status_code, 200, res.content)
        body = res.json()
        store = body['store']
        self.assertEqual(store['name'], 'Review Store')
        self.assertEqual(store['city'], 'Bakı')
        self.assertEqual(store['whatsapp_number'], '994501234567')
        self.assertEqual(store['owner_email'], 'rev_seller@example.com')
        self.assertEqual(store['status'], 'PENDING')
        self.assertEqual(store['slug'], 'review-store')
        self.assertEqual(store['admin_note'], 'ADMIN-ONLY')
        self.assertEqual(len(body['history']), 1)
        row = body['history'][0]
        self.assertEqual(row['decision'], 'PENDING')
        self.assertEqual(row['data']['name'], 'Review Store')
        self.assertIsNone(row['decided_by'])
        self.assertIsNone(row['decided_at'])
        self.assertEqual(row['rejection_reason'], '')

    def test_detail_404_for_unknown_store(self):
        self.assertEqual(self.client_a.get(detail(999999)).status_code, 404)

    def test_detail_404_for_store_without_applications(self):
        legacy = self.make_store(
            make_user('rev_legacy', User.ROLE_SELLER), 'Legacy', 'legacy', status=Store.STATUS_ACTIVE, submit=False,
        )
        self.assertEqual(self.client_a.get(detail(legacy.id)).status_code, 404)


class DecisionTests(Base):
    def post(self, body, store=None):
        return self.client_a.post(decision((store or self.store).id), body, format='json')

    def test_approve_activates_and_records_decision(self):
        res = self.post({'action': 'approve'})
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.json()['status'], 'ACTIVE')
        self.assertEqual(self.current_status(), Store.STATUS_ACTIVE)
        row = self.store.applications.get()
        self.assertEqual(row.decision, 'APPROVED')
        self.assertEqual(row.decided_by, self.admin)
        self.assertIsNotNone(row.decided_at)
        log = AuditLog.objects.filter(action='approve_store').get()
        self.assertEqual(log.actor, self.admin)
        self.assertEqual(log.target_type, 'Store')
        self.assertEqual(log.target_id, str(self.store.id))

    def test_reject_requires_reason(self):
        for bad in ('', '   ', 123, ['x'], None):
            with self.subTest(reason=bad):
                body = {'action': 'reject'} if bad is None else {'action': 'reject', 'reason': bad}
                res = self.post(body)
                self.assertEqual(res.status_code, 400, res.content)
                self.assertEqual(res.json()['error'], REASON_MSG)
        self.assertEqual(self.current_status(), Store.STATUS_PENDING)
        self.assertEqual(self.store.applications.get().decision, 'PENDING')
        self.assertFalse(AuditLog.objects.filter(action='reject_store').exists())

    def test_reject_records_reason_and_history(self):
        res = self.post({'action': 'reject', 'reason': '  Şəkillər keyfiyyətsizdir  '})
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.json()['status'], 'REJECTED')
        self.assertEqual(self.current_status(), Store.STATUS_REJECTED)
        row = self.store.applications.get()
        self.assertEqual(row.decision, 'REJECTED')
        self.assertEqual(row.rejection_reason, 'Şəkillər keyfiyyətsizdir')
        self.assertEqual(row.decided_by, self.admin)
        self.assertIsNotNone(row.decided_at)
        log = AuditLog.objects.filter(action='reject_store').get()
        self.assertEqual(log.metadata, {'reason': 'Şəkillər keyfiyyətsizdir'})
        hist = self.client_a.get(detail(self.store.id)).json()['history']
        self.assertEqual(hist[0]['decided_by'], 'rev_admin')
        self.assertEqual(hist[0]['rejection_reason'], 'Şəkillər keyfiyyətsizdir')

    def test_note_keeps_pending_and_is_admin_only(self):
        res = self.post({'action': 'note', 'note': 'Zəng edildi'})
        self.assertEqual(res.status_code, 200, res.content)
        self.store.refresh_from_db()
        self.assertEqual(self.store.status, Store.STATUS_PENDING)
        self.assertEqual(self.store.admin_note, 'Zəng edildi')
        self.assertEqual(self.store.applications.get().decision, 'PENDING')
        self.assertTrue(AuditLog.objects.filter(action='store_admin_note').exists())
        # never visible to the seller
        seller_res = auth_client(self.seller).get('/api/seller/store/')
        self.assertNotIn('Zəng edildi', seller_res.content.decode())
        self.assertNotIn('admin_note', seller_res.json())

    def test_note_validation(self):
        self.assertEqual(self.post({'action': 'note', 'note': 5}).status_code, 400)
        self.assertEqual(self.post({'action': 'note'}).status_code, 400)
        self.assertEqual(self.post({'action': 'note', 'note': 'a' * 2001}).status_code, 400)
        self.assertEqual(self.post({'action': 'note', 'note': 'a' * 2000}).status_code, 200)

    def test_unknown_action_and_unknown_store(self):
        self.assertEqual(self.post({'action': 'explode'}).status_code, 400)
        self.assertEqual(self.post({}).status_code, 400)
        res = self.client_a.post(decision(999999), {'action': 'approve'}, format='json')
        self.assertEqual(res.status_code, 404)

    def test_concurrent_approve_and_reject_one_wins(self):
        stale = Store.objects.get(pk=self.store.pk)  # what a second admin tab read: PENDING
        self.assertEqual(self.post({'action': 'approve'}).status_code, 200)
        real_first = QuerySet.first

        def first_returning_stale(qs):
            if qs.model is Store:
                return stale
            return real_first(qs)

        with patch.object(QuerySet, 'first', first_returning_stale):
            res = self.post({'action': 'reject', 'reason': 'Gec'})
        self.assertEqual(res.status_code, 409, res.content)
        self.assertEqual(res.json()['error'], STALE_MSG)
        self.assertEqual(self.current_status(), Store.STATUS_ACTIVE)
        rows = self.store.applications.all()
        self.assertEqual(rows.count(), 1)
        self.assertEqual(rows.filter(decision='APPROVED').count(), 1)
        self.assertEqual(rows.get().rejection_reason, '')
        self.assertFalse(AuditLog.objects.filter(action='reject_store').exists())

    def test_cannot_approve_rejected_or_active(self):
        for status in (Store.STATUS_REJECTED, Store.STATUS_ACTIVE, Store.STATUS_PENDING_EMAIL, Store.STATUS_SUSPENDED):
            Store.objects.filter(pk=self.store.pk).update(status=status)
            for body in ({'action': 'approve'}, {'action': 'reject', 'reason': 'x'}):
                with self.subTest(status=status, action=body['action']):
                    res = self.post(body)
                    self.assertEqual(res.status_code, 409, res.content)
                    self.assertEqual(res.json()['error'], STALE_MSG)
                    self.assertEqual(self.current_status(), status)
        self.assertEqual(self.store.applications.get().decision, 'PENDING')
        self.assertFalse(AuditLog.objects.filter(action__in=('approve_store', 'reject_store')).exists())

    def test_history_rows_immutable(self):
        self.assertEqual(self.post({'action': 'reject', 'reason': 'Natamam'}).status_code, 200)
        res = auth_client(self.seller).post('/api/seller/store/resubmit/', {}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(self.post({'action': 'approve'}).status_code, 200)
        rows = list(self.store.applications.order_by('submitted_at', 'id'))
        self.assertEqual(len(rows), 2)
        self.assertEqual((rows[0].decision, rows[0].rejection_reason), ('REJECTED', 'Natamam'))
        self.assertEqual(rows[1].decision, 'APPROVED')
        self.assertEqual(rows[1].rejection_reason, '')


class ActivateAndInviteTests(Base):
    def test_old_activate_refuses_new_statuses(self):
        for status in (Store.STATUS_PENDING_EMAIL, Store.STATUS_PENDING, Store.STATUS_REJECTED):
            Store.objects.filter(pk=self.store.pk).update(status=status)
            with self.subTest(status=status):
                res = self.client_a.post(
                    f'/api/admin/stores/{self.store.id}/status/', {'action': 'activate'}, format='json',
                )
                self.assertEqual(res.status_code, 409, res.content)
                self.assertEqual(res.json()['error'], NEW_STATUS_MSG)
                self.assertEqual(self.current_status(), status)
        self.assertFalse(AuditLog.objects.filter(action='activate_store').exists())

    def test_invites_endpoint_removed(self):
        self.assertEqual(self.client_a.get('/api/admin/invites/').status_code, 404)
        self.assertEqual(self.client_a.post('/api/admin/invites/', {'store_name': 'X'}, format='json').status_code, 404)

    def test_dashboard_pending_count(self):
        self.make_store(make_user('rev_s6', User.ROLE_SELLER), 'P2', 'p2')
        self.make_store(make_user('rev_s7', User.ROLE_SELLER), 'Rej', 'rej', status=Store.STATUS_REJECTED)
        res = self.client_a.get('/api/admin/dashboard/')
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.json()['pending_applications'], 2)
