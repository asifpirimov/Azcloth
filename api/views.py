import hashlib
import logging
from django.core.cache import cache
from django.db import IntegrityError, connection, transaction
from django.db.models import Avg, Count, F, Q
from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.products.models import (
    Category,
    Product,
    ProductReport,
    ProductReportImage,
    ProductReview,
    ProductReviewImage,
)
from apps.stores.models import Store, StoreReport, StoreReportImage
from .auth_views import _get_client_ip
from .serializers import (
    CategorySerializer,
    ProductReportSerializer,
    ProductReviewSerializer,
    ProductSerializer,
    StoreReportSerializer,
    StoreSerializer,
)
from .validators import validate_image_upload

logger = logging.getLogger(__name__)


def _validate_images_list(files, max_count=5, max_mb=5):
    if len(files) > max_count:
        raise ValidationError(f"Ən fazla {max_count} şəkil yüklənə bilər.")
    for img in files:
        validate_image_upload(img, max_mb=max_mb)
    return files


class HealthCheckView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute('SELECT 1')
                cursor.fetchone()
            return Response({'status': 'ok', 'database': 'ok'})
        except Exception:
            logger.exception('Health check database query failed')
            return Response({'status': 'error', 'database': 'unavailable'}, status=503)


class SitemapDataView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        stores = list(
            Store.objects.filter(status=Store.STATUS_ACTIVE)
            .order_by('-updated_at')
            .values('slug', 'updated_at')
        )
        products = list(
            Product.objects.filter(
                status=Product.STATUS_PUBLISHED,
                store__status=Store.STATUS_ACTIVE,
            )
            .order_by('-updated_at')
            .values('slug', 'updated_at')
        )
        categories = list(
            Category.objects.annotate(
                published_count=Count(
                    'products',
                    filter=Q(
                        products__status=Product.STATUS_PUBLISHED,
                        products__store__status=Store.STATUS_ACTIVE,
                    ),
                )
            )
            .filter(published_count__gte=4)
            .order_by('slug')
            .values('slug')
        )
        return Response({
            'stores': stores,
            'products': products,
            'categories': categories,
        })


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]
    lookup_field = 'slug'

    def get_object(self):
        queryset = self.filter_queryset(self.get_queryset())
        lookup_url_kwarg = self.lookup_url_kwarg or self.lookup_field
        filter_kwargs = {self.lookup_field: self.kwargs[lookup_url_kwarg]}
        obj = queryset.filter(**filter_kwargs).first()
        if not obj:
            raise Http404
        self.check_object_permissions(self.request, obj)
        return obj

    def get_queryset(self):
        # Admin suspended/inactive stores should not show their products
        queryset = Product.objects.filter(
            status=Product.STATUS_PUBLISHED,
            store__status=Store.STATUS_ACTIVE,
        ).select_related('category', 'store').prefetch_related(
            'variants', 'images', 'reviews'
        )
        category_slug = self.request.query_params.get('category')
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)

        store_slug = self.request.query_params.get('store')
        if store_slug:
            queryset = queryset.filter(store__slug=store_slug)

        search_query = self.request.query_params.get('search')
        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) |
                Q(description__icontains=search_query) |
                Q(store__name__icontains=search_query)
            )

        return queryset.order_by('-created_at')

    def _increment_metric(self, request, product, metric_name, field_name):
        ip = _get_client_ip(request)
        key = f"track_{metric_name}_" + hashlib.sha256(f"{product.pk}:{ip}".encode()).hexdigest()[:24]
        if cache.add(key, 1, timeout=10):
            Product.objects.filter(pk=product.pk).update(**{field_name: F(field_name) + 1})

    # Anonymous counters: they never read request.user, so they skip
    # authentication entirely. Otherwise a logged-in shopper's access_token
    # cookie would trigger the cookie-auth CSRF check and the SPA (which has
    # no CSRF token) would get 403 and the click/view would be lost.
    @action(detail=True, methods=['post'], authentication_classes=[])
    def track_view(self, request, slug=None):
        product = self.get_object()
        self._increment_metric(request, product, 'view', 'views_count')
        return Response({'status': 'view tracked'})

    @action(detail=True, methods=['post'], authentication_classes=[])
    def track_whatsapp(self, request, slug=None):
        product = self.get_object()
        self._increment_metric(request, product, 'whatsapp', 'whatsapp_clicks')
        return Response({'status': 'whatsapp click tracked'})


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]


class StoreViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = StoreSerializer
    permission_classes = [AllowAny]
    lookup_field = 'slug'

    def get_queryset(self):
        return Store.objects.filter(status=Store.STATUS_ACTIVE).annotate(
            annotated_product_count=Count('products', filter=Q(products__status=Product.STATUS_PUBLISHED), distinct=True),
            annotated_avg_rating=Avg('products__reviews__rating', filter=Q(products__reviews__status=ProductReview.STATUS_VISIBLE)),
        )


class ProductReviewListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = ProductReviewSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        slug = self.kwargs['slug']
        return ProductReview.objects.filter(product__slug=slug, status=ProductReview.STATUS_VISIBLE)

    def perform_create(self, serializer):
        slug = self.kwargs['slug']
        product = Product.objects.filter(
            slug=slug,
            status=Product.STATUS_PUBLISHED,
            store__status=Store.STATUS_ACTIVE,
        ).first()
        if not product:
            raise Http404("Məhsul tapılmadı")
        if product.store.owner_id == self.request.user.id:
            raise ValidationError({'error': 'Öz mağazanızın məhsuluna rəy yaza bilməzsiniz.'})

        images = _validate_images_list(self.request.FILES.getlist('images'), max_count=5, max_mb=5)
        if ProductReview.objects.filter(product=product, user=self.request.user).exists():
            raise ValidationError({'error': 'Bu məhsul üçün artıq rəy yazmısınız.'})

        try:
            with transaction.atomic():
                review = serializer.save(user=self.request.user, product=product)
                for img in images:
                    ProductReviewImage.objects.create(review=review, image=img)
        except IntegrityError:
            raise ValidationError({'error': 'Bu məhsul üçün artıq rəy yazmısınız.'})


class ProductReviewRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ProductReviewSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ProductReview.objects.filter(user=self.request.user)


class StoreReportCreateAPIView(generics.CreateAPIView):
    serializer_class = StoreReportSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        store_id = self.kwargs['pk']
        store = get_object_or_404(Store, id=store_id, status=Store.STATUS_ACTIVE)
        images = _validate_images_list(self.request.FILES.getlist('images'), max_count=5, max_mb=5)
        with transaction.atomic():
            report = serializer.save(user=self.request.user, store=store)
            for img in images:
                StoreReportImage.objects.create(report=report, image=img)


class ProductReportCreateAPIView(generics.CreateAPIView):
    serializer_class = ProductReportSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        slug = self.kwargs['slug']
        product = get_object_or_404(
            Product,
            slug=slug,
            status=Product.STATUS_PUBLISHED,
            store__status=Store.STATUS_ACTIVE,
        )
        images = _validate_images_list(self.request.FILES.getlist('images'), max_count=5, max_mb=5)
        with transaction.atomic():
            report = serializer.save(reporter=self.request.user, product=product)
            for img in images:
                ProductReportImage.objects.create(report=report, image=img)
