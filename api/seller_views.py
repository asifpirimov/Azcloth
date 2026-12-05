import json
import logging

from django.db import transaction
from django.utils import timezone
from django.db.models import Avg, Count, Sum
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.products.models import Category, Product, ProductImage, ProductReview, ProductVariant
from apps.stores.applications import (
    clean_application_fields, promote_verified_seller, snapshot, submit_application,
)
from apps.stores.models import Store
from .serializers import (
    PUBLISH_REQUIRES_IMAGE_MSG,
    PUBLISH_REQUIRES_PRICED_VARIANT_MSG,
    ProductSerializer,
    SellerProductCreateSerializer,
    SellerStoreUpdateSerializer,
    StoreSerializer,
)
from .validators import (
    sanitize_spreadsheet_text,
    validate_image_upload,
    validate_variant_price,
    validate_variant_stock,
    validation_message,
)

logger = logging.getLogger(__name__)


class IsSeller(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == 'SELLER')


class SellerProductViewSet(viewsets.ModelViewSet):
    permission_classes = [IsSeller]
    parser_classes = (MultiPartParser, FormParser, JSONParser)
    # PUT is disabled: full updates bypassed the validated partial_update path
    # (slug/status/suspension/publishing checks). Sellers edit via PATCH only.
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_serializer_class(self):
        if self.action in ['create']:
            return SellerProductCreateSerializer
        return ProductSerializer

    def get_queryset(self):
        user_stores = self.request.user.stores.all()
        if not user_stores.exists():
            return Product.objects.none()
        return Product.objects.filter(store=user_stores.first()).select_related('category', 'store').prefetch_related('variants', 'images', 'reviews')

    def _ensure_store_can_sell(self, store):
        """Only ACTIVE/INACTIVE stores may write products; others get 403."""
        if not store:
            return
        if store.status == Store.STATUS_SUSPENDED:
            raise PermissionDenied("Mağazanız dayandırıldığı üçün məhsul əməliyyatları məhdudlaşdırılıb.")
        if store.status not in (Store.STATUS_ACTIVE, Store.STATUS_INACTIVE):
            raise PermissionDenied("Mağazanız təsdiqləndikdən sonra məhsul əlavə edə bilərsiniz.")

    def create(self, request, *args, **kwargs):
        # Check the selling gate before payload validation so a suspended seller always
        # gets 403, whatever they send.
        self._ensure_store_can_sell(request.user.stores.first())
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        store = self.request.user.stores.first()
        if not store:
            raise ValidationError("Mağaza tapılmadı.")
        self._ensure_store_can_sell(store)

        additional_images = self.request.FILES.getlist('additional_images')
        if len(additional_images) > 10:
            raise ValidationError("Ən fazla 10 əlavə şəkil yüklənə bilər.")
        for img in additional_images:
            validate_image_upload(img, max_mb=5)

        with transaction.atomic():
            product = serializer.save(store=store)
            for img in additional_images:
                ProductImage.objects.create(product=product, image=img)

    def perform_destroy(self, instance):
        self._ensure_store_can_sell(instance.store)
        instance.delete()

    def partial_update(self, request, *args, **kwargs):
        product = self.get_object()
        self._ensure_store_can_sell(product.store)

        has_name_update = 'name' in request.data
        clean_name = None
        if has_name_update:
            raw_name = request.data.get('name')
            if not isinstance(raw_name, str) or not raw_name.strip():
                return Response({'error': 'Məhsul adı boş ola bilməz.'}, status=400)
            clean_name = raw_name.strip()
            if len(clean_name) > 255:
                return Response({'error': 'Məhsul adı maksimum 255 simvol ola bilər.'}, status=400)

        has_desc_update = 'description' in request.data
        clean_desc = ''
        if has_desc_update:
            raw_desc = request.data.get('description')
            clean_desc = '' if raw_desc is None else str(raw_desc)

        # Pre-validate JSON payloads and uploads before mutating DB state
        variants_data = None
        variants_json = request.data.get('variants')
        if variants_json:
            if isinstance(variants_json, str):
                try:
                    variants_data = json.loads(variants_json)
                except (ValueError, TypeError):
                    return Response({'error': 'Variant məlumatları düzgün JSON formatında deyil.'}, status=400)
            elif isinstance(variants_json, list):
                variants_data = variants_json
            else:
                return Response({'error': 'Variant məlumatları siyahı formatında olmalıdır.'}, status=400)
            if not isinstance(variants_data, list):
                return Response({'error': 'Variant məlumatları siyahı formatında olmalıdır.'}, status=400)
            # Validate every variant's price/stock with the shared rules before
            # any write; the parsed values are reused below.
            for v in variants_data:
                if not isinstance(v, dict):
                    return Response({'error': 'Hər bir variant obyekt formatında olmalıdır.'}, status=400)
                try:
                    v['_price'] = validate_variant_price(v.get('price', 0), label='Variant qiyməti')
                    v['_stock'] = validate_variant_stock(v.get('stock', 0), label='Variant stoku')
                except ValidationError as exc:
                    return Response({'error': validation_message(exc)}, status=400)

        delete_ids = None
        delete_images = request.data.get('delete_images')
        if delete_images:
            if isinstance(delete_images, str):
                try:
                    delete_ids = json.loads(delete_images)
                except (ValueError, TypeError):
                    return Response({'error': 'Silinəcək şəkillərin siyahısı düzgün deyil.'}, status=400)
            elif isinstance(delete_images, list):
                delete_ids = delete_images
            else:
                return Response({'error': 'Silinəcək şəkillərin siyahısı düzgün deyil.'}, status=400)
            if not isinstance(delete_ids, list):
                return Response({'error': 'Silinəcək şəkillərin siyahısı düzgün deyil.'}, status=400)

        if 'status' in request.data:
            new_status = request.data['status']
            if not isinstance(new_status, str) or new_status not in dict(Product.STATUS_CHOICES):
                return Response({'error': 'Yanlış məhsul statusu.'}, status=400)
        final_status = request.data['status'] if 'status' in request.data else product.status

        if 'main_image' in request.FILES:
            validate_image_upload(request.FILES['main_image'], max_mb=5)

        new_images = request.FILES.getlist('new_images')
        if len(new_images) > 10:
            raise ValidationError("Ən fazla 10 yeni şəkil yüklənə bilər.")
        for img in new_images:
            validate_image_upload(img, max_mb=5)

        # Publishing rules apply to the state the product will have after this PATCH.
        if final_status == Product.STATUS_PUBLISHED:
            will_have_image = 'main_image' in request.FILES or bool(product.main_image)
            if not will_have_image:
                return Response({'error': PUBLISH_REQUIRES_IMAGE_MSG}, status=400)
            if variants_data is not None:
                # Every incoming variant was checked above to be priced > 0, and
                # variants missing from the list are deleted.
                will_have_priced_variant = len(variants_data) > 0
            else:
                will_have_priced_variant = product.has_publishable_variant()
            if not will_have_priced_variant:
                return Response({'error': PUBLISH_REQUIRES_PRICED_VARIANT_MSG}, status=400)

        has_category_update = 'category_id' in request.data
        category_obj = None
        if has_category_update:
            cat_id = request.data['category_id']
            if cat_id not in (None, ''):
                try:
                    category_obj = Category.objects.filter(id=int(cat_id)).first()
                except (ValueError, TypeError):
                    return Response({'error': 'Yanlış kateqoriya ID-si.'}, status=400)

        with transaction.atomic():
            if has_name_update:
                product.name = clean_name
            if has_desc_update:
                product.description = clean_desc
            if 'status' in request.data:
                product.status = request.data['status']
            if has_category_update:
                product.category = category_obj
            if 'main_image' in request.FILES:
                product.main_image = request.FILES['main_image']

            product.save()

            if variants_data is not None:
                existing_ids = set(product.variants.values_list('id', flat=True))
                incoming_ids = set()

                for v in variants_data:
                    # Already validated before the transaction.
                    price_val = v['_price']
                    stock_val = v['_stock']

                    v_id = v.get('id')
                    is_existing = v_id is not None and str(v_id).isdigit() and int(v_id) in existing_ids

                    if is_existing:
                        variant = ProductVariant.objects.get(id=int(v_id), product=product)
                        raw_size = v.get('size', variant.size) if 'size' in v else variant.size
                        raw_color = v.get('color', variant.color) if 'color' in v else variant.color
                    else:
                        variant = None
                        raw_size = v.get('size', '')
                        raw_color = v.get('color', '')

                    clean_size = '' if raw_size is None else str(raw_size).strip()
                    clean_color = '' if raw_color is None else str(raw_color).strip()
                    if len(clean_size) > 50:
                        raise ValidationError("Ölçü maksimum 50 simvol ola bilər.")
                    if len(clean_color) > 50:
                        raise ValidationError("Rəng maksimum 50 simvol ola bilər.")

                    if is_existing and variant is not None:
                        variant.size = clean_size
                        variant.color = clean_color
                        variant.price = price_val
                        variant.stock = stock_val
                        variant.save()
                        incoming_ids.add(int(v_id))
                    else:
                        ProductVariant.objects.create(
                            product=product,
                            size=clean_size,
                            color=clean_color,
                            price=price_val,
                            stock=stock_val,
                        )

                to_delete = existing_ids - incoming_ids
                if to_delete:
                    ProductVariant.objects.filter(id__in=to_delete, product=product).delete()

            if delete_ids is not None:
                clean_ids = [int(i) for i in delete_ids if str(i).isdigit()]
                if clean_ids:
                    ProductImage.objects.filter(id__in=clean_ids, product=product).delete()

            for img in new_images:
                ProductImage.objects.create(product=product, image=img)

        # Re-fetch so the response reflects the updated variants/images instead
        # of the prefetch cache taken by get_object() before the update.
        product = self.get_queryset().get(pk=product.pk)
        serializer = ProductSerializer(product)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def bulk_import(self, request):
        if 'file' not in request.FILES:
            return Response({"error": "Fayl təqdim edilməyib."}, status=400)

        file = request.FILES['file']
        if not file.name.lower().endswith('.xlsx'):
            return Response({"error": "Yalnız Excel (.xlsx) faylları qəbul edilir."}, status=400)

        if file.size > 5 * 1024 * 1024:
            return Response({"error": "Excel faylının həcmi 5MB-dan çox ola bilməz."}, status=400)

        store = request.user.stores.first()
        if not store:
            return Response({"error": "Mağaza tapılmadı."}, status=404)
        self._ensure_store_can_sell(store)

        try:
            import pandas as pd

            df = pd.read_excel(file)

            if len(df) > 1000:
                return Response({"error": "Bir dəfəyə maksimum 1000 sətir yükləmək mümkündür."}, status=400)

            required_cols = ['Name', 'Category', 'Size', 'Stock', 'Price']
            for col in required_cols:
                if col not in df.columns:
                    return Response({"error": f"Məcburi sütun çatışmır: {col}"}, status=400)

            parsed_rows = {}
            for idx, row in df.iterrows():
                row_num = idx + 2
                raw_name = row.get('Name')
                if pd.isna(raw_name) or not str(raw_name).strip():
                    return Response({"error": f"Sətir {row_num}: Məhsul adı boş ola bilməz."}, status=400)

                if pd.notna(row.get('Size')):
                    size_val = str(row['Size']).strip()
                    if size_val.endswith('.0'):
                        size_val = size_val[:-2]
                    if size_val.isdigit():
                        numeric_size = int(size_val)
                        if not (36 <= numeric_size <= 48):
                            return Response({
                                "error": f"Sətir {row_num}: Rəqəm ölçüləri yalnız 36–48 aralığında ola bilər (məs: 38, 40, 42) və ya hərf formatında olmalıdır (S, M, L, XL, One Size)."
                            }, status=400)

                raw_price = row.get('Price')
                raw_stock = row.get('Stock')
                if pd.isna(raw_price) or pd.isna(raw_stock):
                    return Response({"error": f"Sətir {row_num}: Qiymət və Stok boş ola bilməz."}, status=400)
                try:
                    # Same Decimal rules as create/PATCH; no float rounding.
                    parsed_rows[idx] = (validate_variant_price(raw_price), validate_variant_stock(raw_stock))
                except ValidationError as exc:
                    return Response({"error": f"Sətir {row_num}: {validation_message(exc)}"}, status=400)

            products_created = 0
            variants_created = 0
            grouped = df.groupby('Name')

            with transaction.atomic():
                variant_objects = []
                category_map = {c.name.lower(): c for c in Category.objects.all()}
                fallback_category = category_map.get('digər')

                for name, group in grouped:
                    first_row = group.iloc[0]
                    cat_name = str(first_row.get('Category', '')).strip().lower()
                    category = category_map.get(cat_name) or fallback_category

                    clean_name = sanitize_spreadsheet_text(name)
                    clean_desc = sanitize_spreadsheet_text(first_row.get('Description', '')) if pd.notna(first_row.get('Description')) else ''

                    product = Product(
                        store=store,
                        name=clean_name,
                        description=clean_desc,
                        category=category,
                        status=Product.STATUS_DRAFT,
                    )
                    product.save_with_unique_slug()
                    products_created += 1

                    for row_idx, row in group.iterrows():
                        raw_size = str(row['Size']).strip() if pd.notna(row['Size']) else 'Standart'
                        if raw_size.endswith('.0') and raw_size[:-2].isdigit():
                            raw_size = raw_size[:-2]
                        clean_size = sanitize_spreadsheet_text(raw_size)
                        clean_color = sanitize_spreadsheet_text(row.get('Color', '')) if pd.notna(row.get('Color')) else ''

                        variant_objects.append(ProductVariant(
                            product=product,
                            size=clean_size,
                            color=clean_color,
                            stock=parsed_rows[row_idx][1],
                            price=parsed_rows[row_idx][0],
                        ))
                        variants_created += 1

                ProductVariant.objects.bulk_create(variant_objects)

            return Response({
                "message": f"Toplu əlavə tamamlandı. {products_created} məhsul və {variants_created} variant yaradıldı."
            })

        except Exception:
            logger.exception('Bulk import failed for store %s', store.id)
            return Response({
                "error": "Excel faylı emal edilərkən xəta baş verdi. Zəhmət olmasa şablon formatını yoxlayın."
            }, status=400)


class SellerStoreView(APIView):
    permission_classes = [IsSeller]
    parser_classes = (MultiPartParser, FormParser, JSONParser)

    def get(self, request):
        store = request.user.stores.first()
        if not store:
            return Response({"error": "Mağaza tapılmadı"}, status=404)
        if store.status == Store.STATUS_PENDING_EMAIL and request.user.is_email_verified:
            # Self-heal: the email was verified by a route that did not submit
            # the application yet. Moves only PENDING_EMAIL -> PENDING.
            promote_verified_seller(request.user)
            store = request.user.stores.first()
        data = dict(StoreSerializer(store, context={'request': request}).data)
        # Owner-only history; never the admin_note or the stored data snapshot.
        data['application'] = list(
            store.applications.order_by('submitted_at', 'id').values(
                'submitted_at', 'decision', 'decided_at', 'rejection_reason',
            )
        )
        return Response(data)

    def patch(self, request):
        store = request.user.stores.first()
        if not store:
            return Response({"error": "Mağaza tapılmadı"}, status=404)

        if store.status in [Store.STATUS_PENDING_EMAIL, Store.STATUS_PENDING]:
            return Response(
                {"error": "Müraciətiniz yoxlanılır. Bu müddətdə dəyişiklik etmək olmaz."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if store.status in [Store.STATUS_SUSPENDED, Store.STATUS_INVITED]:
            return Response(
                {"error": "Dayandırılmış və ya aktivləşdirilməmiş mağazada dəyişiklik etmək olmaz."},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Store status authorization. A seller may only HIDE an ACTIVE store
        # (ACTIVE -> INACTIVE); activation is admin-only. A request carrying a
        # forbidden/invalid status is rejected as a whole before any other field
        # or upload is processed, so nothing is partially saved.
        if 'status' in request.data:
            if hasattr(request.data, 'getlist'):
                values = request.data.getlist('status')
            else:
                values = [request.data.get('status')]
            if len(values) != 1 or not isinstance(values[0], str):
                return Response({"error": "Yanlış mağaza statusu."}, status=400)
            requested = values[0].strip().upper()
            if requested == Store.STATUS_ACTIVE:
                return Response(
                    {"error": "Mağazanı yalnız admin aktivləşdirə bilər."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            if requested != Store.STATUS_INACTIVE:
                return Response({"error": "Yanlış mağaza statusu."}, status=400)
            # Only the hide toggle is applied; other fields sent alongside a valid
            # INACTIVE are ignored (pre-existing behaviour of this branch).
            if store.status == Store.STATUS_INACTIVE:
                # Idempotent: already hidden, nothing to change or audit.
                return Response({"message": "Mağaza artıq gizlidir.", "status": store.status})
            if store.status != Store.STATUS_ACTIVE:
                return Response({"error": "Yanlış mağaza statusu."}, status=400)
            # Conditional UPDATE: only succeeds if the row is still ACTIVE, so a
            # concurrent admin suspend can never be overwritten by a seller hide.
            hidden = Store.objects.filter(pk=store.pk, status=Store.STATUS_ACTIVE).update(
                status=Store.STATUS_INACTIVE, updated_at=timezone.now(),
            )
            if hidden != 1:
                return Response(
                    {"error": "Mağazanın statusu dəyişib. Səhifəni yeniləyin."},
                    status=status.HTTP_409_CONFLICT,
                )
            store.status = Store.STATUS_INACTIVE
            from .admin_views import log_audit
            log_audit(
                request.user, 'seller_hide_store', 'Store', store.id,
                {'from': Store.STATUS_ACTIVE, 'to': Store.STATUS_INACTIVE},
            )
            return Response({"message": "Mağaza deaktiv edildi.", "status": store.status})

        # Validate uploads first, keeping the established image checks/messages.
        image_updates = {}
        if 'logo' in request.FILES:
            validate_image_upload(request.FILES['logo'], max_mb=5)
            image_updates['logo'] = request.FILES['logo']
        if 'cover_image' in request.FILES:
            validate_image_upload(request.FILES['cover_image'], max_mb=5)
            image_updates['cover_image'] = request.FILES['cover_image']

        text_fields = {
            key: request.data.get(key)
            for key in SellerStoreUpdateSerializer.Meta.fields
            if key in request.data
        }
        serializer = SellerStoreUpdateSerializer(store, data=text_fields, partial=True)
        serializer.is_valid(raise_exception=True)
        # Application fields get the shared partial validation; ONLINE clears
        # the address fields. Only keys actually sent are validated.
        app_keys = ('store_type', 'city', 'district', 'other_url')
        app_data = {key: text_fields[key] for key in app_keys if key in text_fields}
        app_updates = clean_application_fields(app_data, partial=True) if app_data else {}
        # Write only the edited columns: a whole-row save would write back the
        # status read at request start and undo a concurrent admin decision.
        updates = {**serializer.validated_data, **image_updates, **app_updates}
        for key, value in updates.items():
            setattr(store, key, value)
        store.save(update_fields=[*updates, 'updated_at'])
        store.refresh_from_db(fields=['status', 'suspension_reason'])
        return Response(StoreSerializer(store, context={'request': request}).data)


class SellerStoreResubmitView(APIView):
    """POST /api/seller/store/resubmit/: send a corrected, rejected application again."""
    permission_classes = [IsSeller]

    def post(self, request):
        store = request.user.stores.first()
        if not store:
            return Response({"error": "Mağaza tapılmadı"}, status=404)
        if store.status != Store.STATUS_REJECTED:
            return Response(
                {"error": "Yalnız rədd edilmiş müraciət yenidən göndərilə bilər."}, status=400,
            )
        # Raises 400 with field errors before any status change.
        clean_application_fields(snapshot(store))
        with transaction.atomic():
            moved = Store.objects.filter(pk=store.pk, status=Store.STATUS_REJECTED).update(
                status=Store.STATUS_PENDING, updated_at=timezone.now(),
            )
            if moved != 1:
                return Response(
                    {"error": "Mağazanın statusu dəyişib. Səhifəni yeniləyin."},
                    status=status.HTTP_409_CONFLICT,
                )
            store.status = Store.STATUS_PENDING
            submit_application(store, request.user)
        return Response({"status": Store.STATUS_PENDING})


class SellerStatisticsView(APIView):
    permission_classes = [IsSeller]

    def get(self, request):
        store = request.user.stores.first()
        if not store:
            return Response({"error": "Mağaza tapılmadı"}, status=404)

        products = Product.objects.filter(store=store)
        total_products = products.count()
        active_products = products.filter(status=Product.STATUS_PUBLISHED).count()

        # Product counters and review aggregates are computed separately: joining
        # reviews into the product aggregate would repeat each product row once
        # per review and inflate the view/click sums.
        product_stats = products.aggregate(
            total_views=Sum('views_count'),
            total_whatsapp_clicks=Sum('whatsapp_clicks'),
        )
        review_stats = ProductReview.objects.filter(
            product__store=store,
            status=ProductReview.STATUS_VISIBLE,
        ).aggregate(
            total_reviews=Count('id'),
            avg_rating=Avg('rating'),
        )

        return Response({
            'total_products': total_products,
            'active_products': active_products,
            'total_views': product_stats['total_views'] or 0,
            'total_whatsapp_clicks': product_stats['total_whatsapp_clicks'] or 0,
            'total_reviews': review_stats['total_reviews'] or 0,
            'avg_rating': round(review_stats['avg_rating'] or 0, 1),
        })
