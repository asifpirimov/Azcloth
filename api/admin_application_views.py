"""Admin review of store applications (spec: open store registration)."""

from collections.abc import Mapping

from django.db import transaction
from django.db.models import Count, OuterRef, Subquery
from django.utils import timezone
from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import VIEW_SUPPORT_PHONE_PERM
from apps.stores.applications import snapshot
from apps.stores.models import Store, StoreApplication

from .admin_views import IsAdmin, log_audit

STALE_MSG = 'Müraciətin statusu dəyişib. Səhifəni yeniləyin.'
REASON_MSG = 'Rədd etmək üçün səbəb qeyd edilməlidir.'
NOTE_MAX_LENGTH = 2000
QUEUE_FILTERS = ('PENDING', 'REJECTED', 'APPROVED')


class ApplicationPagination(PageNumberPagination):
    page_size = 20


def _owner_name(owner):
    if not owner:
        return ''
    return (f'{owner.first_name} {owner.last_name}').strip() or owner.username


class AdminApplicationListView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        wanted = request.query_params.get('status', 'PENDING')
        if wanted not in QUEUE_FILTERS:
            return Response({'error': 'Yanlış status filtri.'}, status=status.HTTP_400_BAD_REQUEST)

        latest = StoreApplication.objects.filter(store=OuterRef('pk')).order_by('-submitted_at', '-id')
        stores = (
            Store.objects.select_related('owner')
            .annotate(
                application_count=Count('applications', distinct=True),
                latest_submitted_at=Subquery(latest.values('submitted_at')[:1]),
                latest_decision=Subquery(latest.values('decision')[:1]),
            )
            .filter(application_count__gt=0)
        )
        if wanted == 'APPROVED':
            stores = stores.filter(latest_decision=StoreApplication.DECISION_APPROVED)
        else:
            stores = stores.filter(status=wanted)
        stores = stores.order_by('latest_submitted_at', 'id')

        paginator = ApplicationPagination()
        page = paginator.paginate_queryset(stores, request, view=self)
        items = [
            {
                'store_id': store.id,
                'name': store.name,
                'store_type': store.store_type,
                'city': store.city,
                'owner_name': _owner_name(store.owner),
                'submitted_at': store.latest_submitted_at,
                'resubmission_count': max(store.application_count - 1, 0),
            }
            for store in page
        ]
        return paginator.get_paginated_response(items)


class AdminApplicationDetailView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request, store_id):
        store = Store.objects.select_related('owner').filter(pk=store_id).first()
        if not store or not store.applications.exists():
            return Response({'error': 'Müraciət tapılmadı.'}, status=status.HTTP_404_NOT_FOUND)
        history = [
            {
                'id': app.id,
                'submitted_at': app.submitted_at,
                'data': app.data,
                'decision': app.decision,
                'decided_by': app.decided_by.username if app.decided_by else None,
                'decided_at': app.decided_at,
                'rejection_reason': app.rejection_reason,
            }
            for app in store.applications.select_related('decided_by')
        ]
        store_data = snapshot(store)
        store_data.update(status=store.status, slug=store.slug, admin_note=store.admin_note)
        # Personal support phone: only for explicitly authorised admins (superusers
        # implicitly). Without the permission the key is absent, not null.
        if request.user.has_perm(VIEW_SUPPORT_PHONE_PERM):
            store_data['owner_support_phone'] = store.owner.support_phone if store.owner else ''
        return Response({'store': store_data, 'history': history})


class AdminApplicationDecisionView(APIView):
    permission_classes = [IsAdmin]

    def post(self, request, store_id):
        if not isinstance(request.data, Mapping):
            return Response({'error': 'Sorğu məlumatları yanlış formatdadır.'}, status=status.HTTP_400_BAD_REQUEST)
        action = request.data.get('action')
        if action not in ('approve', 'reject', 'note'):
            return Response({'error': 'Yanlış əməliyyat.'}, status=status.HTTP_400_BAD_REQUEST)

        reason = note = None
        if action == 'reject':
            reason = request.data.get('reason')
            reason = reason.strip() if isinstance(reason, str) else ''
            if not reason:
                return Response({'error': REASON_MSG}, status=status.HTTP_400_BAD_REQUEST)
        elif action == 'note':
            note = request.data.get('note')
            if not isinstance(note, str) or len(note) > NOTE_MAX_LENGTH:
                return Response(
                    {'error': f'Qeyd mətn olmalı və {NOTE_MAX_LENGTH} simvoldan çox olmamalıdır.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        store = Store.objects.filter(pk=store_id).first()
        if not store:
            return Response({'error': 'Mağaza tapılmadı.'}, status=status.HTTP_404_NOT_FOUND)

        if action == 'note':
            Store.objects.filter(pk=store.pk).update(admin_note=note, updated_at=timezone.now())
            log_audit(request.user, 'store_admin_note', 'Store', store.pk)
            return Response({'status': self._current_status(store)})

        new_status = Store.STATUS_ACTIVE if action == 'approve' else Store.STATUS_REJECTED
        new_decision = (
            StoreApplication.DECISION_APPROVED if action == 'approve' else StoreApplication.DECISION_REJECTED
        )
        with transaction.atomic():
            moved = Store.objects.filter(pk=store.pk, status=Store.STATUS_PENDING).update(
                status=new_status, updated_at=timezone.now(),
            )
            if moved != 1:
                return Response(
                    {'error': STALE_MSG, 'status': self._current_status(store)},
                    status=status.HTTP_409_CONFLICT,
                )
            latest = (
                StoreApplication.objects.filter(store=store, decision=StoreApplication.DECISION_PENDING)
                .order_by('-submitted_at', '-id')
                .first()
            )
            decided = 0
            if latest:
                decided = StoreApplication.objects.filter(
                    pk=latest.pk, decision=StoreApplication.DECISION_PENDING,
                ).update(
                    decision=new_decision, decided_by=request.user, decided_at=timezone.now(),
                    rejection_reason=reason or '',
                )
            if action == 'approve' and decided != 1:
                # Fail closed: never activate a store without deciding exactly one
                # pending application row. Rolling back restores PENDING.
                transaction.set_rollback(True)
                return Response(
                    {'error': STALE_MSG, 'status': Store.STATUS_PENDING},
                    status=status.HTTP_409_CONFLICT,
                )
            if action == 'approve':
                log_audit(request.user, 'approve_store', 'Store', store.pk)
            else:
                log_audit(request.user, 'reject_store', 'Store', store.pk, {'reason': reason})
        return Response({'status': new_status})

    @staticmethod
    def _current_status(store):
        return Store.objects.filter(pk=store.pk).values_list('status', flat=True).get()
