import json

from rest_framework import serializers
from apps.products.models import Product, ProductVariant, Category, ProductReview, ProductImage, ProductReviewImage
from apps.stores.models import Store, StoreReport, StoreReportImage
from api.auth_serializers import UserSerializer

class SimpleStoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Store
        fields = ['id', 'name', 'slug', 'logo', 'whatsapp_number']

class StoreSerializer(serializers.ModelSerializer):
    avg_rating = serializers.SerializerMethodField()
    product_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Store
        fields = [
            'id', 'name', 'slug', 'description', 'logo', 'cover_image',
            'theme', 'phone', 'whatsapp_number', 'address', 'instagram_url',
            'tiktok_url', 'status', 'suspension_reason', 'avg_rating',
            'product_count', 'updated_at', 'store_type', 'city', 'district',
            'other_url',
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        is_owner = bool(user and user.is_authenticated and instance.owner_id == user.id)
        is_admin = bool(user and user.is_authenticated and hasattr(user, 'is_admin_role') and user.is_admin_role())
        if not (is_owner or is_admin):
            data['suspension_reason'] = None
            if instance.store_type == Store.TYPE_ONLINE:
                data['address'] = ''
                data['city'] = ''
                data['district'] = ''
        return data

    def get_avg_rating(self, obj):
        if hasattr(obj, 'annotated_avg_rating'):
            return obj.annotated_avg_rating or 0
        from django.db.models import Avg
        from apps.products.models import ProductReview
        avg = ProductReview.objects.filter(
            product__store=obj,
            status=ProductReview.STATUS_VISIBLE,
        ).aggregate(Avg('rating'))['rating__avg']
        return avg if avg else 0
        
    def get_product_count(self, obj):
        if hasattr(obj, 'annotated_product_count'):
            return obj.annotated_product_count
        return obj.products.filter(status='PUBLISHED').count()

class SellerStoreUpdateSerializer(serializers.ModelSerializer):
    """
    Validates seller-editable store profile fields for PATCH /api/seller/store/.

    Logo/cover uploads and the seller hide toggle (ACTIVE -> INACTIVE only) are
    handled in SellerStoreView. `status` is deliberately NOT a field here.
    """
    name = serializers.CharField(
        max_length=255,
        allow_blank=False,
        trim_whitespace=True,
        error_messages={
            'blank': 'Mağaza adı boş ola bilməz.',
            'null': 'Mağaza adı boş ola bilməz.',
            'max_length': 'Mağaza adı maksimum 255 simvol ola bilər.',
        },
    )
    description = serializers.CharField(allow_blank=True, trim_whitespace=False)
    address = serializers.CharField(allow_blank=True)
    phone = serializers.CharField(allow_blank=True, max_length=50)
    whatsapp_number = serializers.CharField(allow_blank=True, max_length=50)
    instagram_url = serializers.CharField(allow_blank=True, max_length=200)
    tiktok_url = serializers.CharField(allow_blank=True, max_length=200)
    theme = serializers.CharField()
    # Application fields: validated/normalised by clean_application_fields in
    # SellerStoreView; accepted here so they pass through the field whitelist.
    store_type = serializers.CharField(allow_blank=True)
    city = serializers.CharField(allow_blank=True)
    district = serializers.CharField(allow_blank=True)
    other_url = serializers.CharField(allow_blank=True)

    class Meta:
        model = Store
        fields = [
            'name', 'description', 'address', 'phone', 'whatsapp_number',
            'instagram_url', 'tiktok_url', 'theme', 'store_type', 'city',
            'district', 'other_url',
        ]

    def validate_phone(self, value):
        from .validators import AZ_CONTACT_PHONE_ERROR, validate_az_phone
        return validate_az_phone(value, allow_blank=True, message=AZ_CONTACT_PHONE_ERROR)

    def validate_whatsapp_number(self, value):
        from .validators import validate_az_phone
        return validate_az_phone(value, allow_blank=True)

    @staticmethod
    def _limit_url_length(field, value):
        # The https:// prefix is added after DRF's max_length check, so re-check.
        limit = Store._meta.get_field(field).max_length
        if len(value) > limit:
            raise serializers.ValidationError(f'Maksimum {limit} simvol ola bilər.')
        return value

    def validate_instagram_url(self, value):
        from .validators import validate_safe_url
        return self._limit_url_length('instagram_url', validate_safe_url(value, field_name='Instagram linki', assume_https=True))

    def validate_tiktok_url(self, value):
        from .validators import validate_safe_url
        return self._limit_url_length('tiktok_url', validate_safe_url(value, field_name='TikTok linki', assume_https=True))

    def validate_theme(self, value):
        if value not in dict(Store.THEME_CHOICES):
            raise serializers.ValidationError('Yanlış mağaza teması.')
        return value


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug']

class ProductVariantSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductVariant
        fields = ['id', 'color', 'size', 'price', 'stock']

class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ['id', 'image', 'order']

class ProductReviewImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductReviewImage
        fields = ['id', 'image']

REVIEWER_FALLBACK_NAME = 'AzCloth istifadəçisi'


class PublicReviewerSerializer(serializers.Serializer):
    """
    Public reviewer identity: id and a display name only. Never exposes email or
    username (Google sign-ups get username = email local part).
    """
    id = serializers.IntegerField(read_only=True)
    display_name = serializers.SerializerMethodField()

    def get_display_name(self, obj):
        first = (obj.first_name or '').strip()
        last = (obj.last_name or '').strip()
        if first:
            return f"{first} {last[0]}." if last else first
        return REVIEWER_FALLBACK_NAME


class ProductReviewSerializer(serializers.ModelSerializer):
    user = PublicReviewerSerializer(read_only=True)
    images = ProductReviewImageSerializer(many=True, read_only=True)
    
    class Meta:
        model = ProductReview
        fields = ['id', 'product', 'user', 'rating', 'comment', 'images', 'created_at']
        read_only_fields = ['product']

class StoreReportImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = StoreReportImage
        fields = ['id', 'image']

class StoreReportSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    store = StoreSerializer(read_only=True)
    store_id = serializers.PrimaryKeyRelatedField(queryset=Store.objects.all(), source='store', write_only=True, required=False)
    images = StoreReportImageSerializer(many=True, read_only=True)
    
    class Meta:
        model = StoreReport
        fields = ['id', 'store', 'store_id', 'user', 'reason', 'description', 'status', 'images', 'created_at', 'reviewed_at']
        read_only_fields = ['status', 'reviewed_at']

class ProductSerializer(serializers.ModelSerializer):
    store = SimpleStoreSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    base_price = serializers.ReadOnlyField()
    avg_rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Product
        fields = [
            'id', 'store', 'category', 'name', 'slug', 'description',
            'brand', 'base_price', 'status', 'created_at', 'updated_at',
            'variants', 'images', 'main_image', 'avg_rating', 'review_count'
        ]
        # Slug is generated server-side; status changes go through the seller
        # partial_update path, which enforces publishing rules.
        read_only_fields = ['slug', 'status']

    def _visible_reviews(self, obj):
        return [r for r in obj.reviews.all() if r.status == ProductReview.STATUS_VISIBLE]

    def get_avg_rating(self, obj):
        if hasattr(obj, 'annotated_avg_rating'):
            return obj.annotated_avg_rating or 0
        reviews = self._visible_reviews(obj)
        if reviews:
            return sum(r.rating for r in reviews) / len(reviews)
        return 0
        
    def get_review_count(self, obj):
        if hasattr(obj, 'annotated_review_count'):
            return obj.annotated_review_count
        return len(self._visible_reviews(obj))

PUBLISH_REQUIRES_IMAGE_MSG = "Məhsulu dərc etmək üçün əsas şəkil yükləyin."
PUBLISH_REQUIRES_PRICED_VARIANT_MSG = "Məhsulu dərc etmək üçün qiyməti 0-dan böyük olan ən azı bir variant əlavə edin."
VARIANT_PRICE_POSITIVE_MSG = "Variant qiyməti 0-dan böyük olmalıdır."
MAX_VARIANTS_PER_PRODUCT = 100
VARIANTS_BAD_JSON_MSG = "Variant məlumatları düzgün JSON formatında deyil."
VARIANTS_NOT_LIST_MSG = "Variant məlumatları siyahı formatında olmalıdır."
VARIANTS_EMPTY_MSG = "Ən azı bir variant əlavə edin."
VARIANTS_TOO_MANY_MSG = "Ən çox 100 variant əlavə edilə bilər."
VARIANT_NOT_OBJECT_MSG = "Hər bir variant obyekt formatında olmalıdır."
VARIANT_SIZE_TOO_LONG_MSG = "Ölçü maksimum 50 simvol ola bilər."
VARIANT_COLOR_TOO_LONG_MSG = "Rəng maksimum 50 simvol ola bilər."
VARIANT_DUPLICATE_MSG = "Eyni ölçü və rəng birdən çox dəfə əlavə edilib."


class RawJSONField(serializers.JSONField):
    """JSONField that hands the raw value to validate_<field>, which owns parsing and messages."""

    def to_internal_value(self, data):
        return data


class SellerProductCreateSerializer(serializers.ModelSerializer):
    # CharField so the shared Decimal validator owns all price rules and messages.
    # price/stock are required unless a `variants` list is sent (checked in validate()).
    price = serializers.CharField(write_only=True, required=False)
    stock = serializers.IntegerField(write_only=True, required=False)
    variants = RawJSONField(write_only=True, required=False)
    size = serializers.CharField(max_length=50, required=False, allow_blank=True, write_only=True, default='')
    color = serializers.CharField(max_length=50, required=False, allow_blank=True, write_only=True, default='')
    status = serializers.ChoiceField(
        choices=[(Product.STATUS_DRAFT, 'Qaralama'), (Product.STATUS_PUBLISHED, 'Dərc edilib')],
        default=Product.STATUS_DRAFT,
        required=False,
    )
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), source='category', required=False, allow_null=True
    )
    main_image = serializers.ImageField(required=False, allow_null=True)
    
    class Meta:
        model = Product
        fields = ['id', 'name', 'description', 'category_id', 'main_image', 'price', 'stock', 'size', 'color', 'variants', 'status']

    def validate_price(self, value):
        from .validators import validate_variant_price
        return validate_variant_price(value)

    def validate_stock(self, value):
        from .validators import validate_variant_stock
        return validate_variant_stock(value)

    def validate_main_image(self, value):
        if value is None:
            return value
        from .validators import validate_image_upload
        return validate_image_upload(value, max_mb=5)

    def validate_variants(self, value):
        if isinstance(value, (str, bytes)):
            try:
                value = json.loads(value)
            except (TypeError, ValueError):
                raise serializers.ValidationError(VARIANTS_BAD_JSON_MSG)
        if not isinstance(value, list):
            raise serializers.ValidationError(VARIANTS_NOT_LIST_MSG)
        return value

    def _clean_variants(self, items):
        from .validators import validate_variant_price, validate_variant_stock
        if not items:
            raise serializers.ValidationError(VARIANTS_EMPTY_MSG)
        if len(items) > MAX_VARIANTS_PER_PRODUCT:
            raise serializers.ValidationError(VARIANTS_TOO_MANY_MSG)
        cleaned, seen = [], set()
        for item in items:
            if not isinstance(item, dict):
                raise serializers.ValidationError(VARIANT_NOT_OBJECT_MSG)
            price = validate_variant_price(item.get('price'), label='Variant qiyməti')
            stock = validate_variant_stock(item.get('stock'), label='Variant stoku')
            size = str(item.get('size') or '').strip()
            color = str(item.get('color') or '').strip()
            if len(size) > 50:
                raise serializers.ValidationError(VARIANT_SIZE_TOO_LONG_MSG)
            if len(color) > 50:
                raise serializers.ValidationError(VARIANT_COLOR_TOO_LONG_MSG)
            key = (size.lower(), color.lower())
            if key in seen:
                raise serializers.ValidationError(VARIANT_DUPLICATE_MSG)
            seen.add(key)
            cleaned.append({'size': size, 'color': color, 'price': price, 'stock': stock})
        return cleaned

    def validate(self, attrs):
        # Publishing rule: a PUBLISHED product needs a main image and a variant
        # priced above zero (price > 0 is already enforced by validate_price).
        if attrs.get('status') == Product.STATUS_PUBLISHED and not attrs.get('main_image'):
            raise serializers.ValidationError({'main_image': [PUBLISH_REQUIRES_IMAGE_MSG]})
        if 'variants' in attrs:
            try:
                attrs['variants'] = self._clean_variants(attrs['variants'])
            except serializers.ValidationError as exc:
                raise serializers.ValidationError({'variants': exc.detail})
        else:
            missing = {f: [self.fields[f].error_messages['required']] for f in ('price', 'stock') if f not in attrs}
            if missing:
                raise serializers.ValidationError(missing)
        return attrs

    def create(self, validated_data):
        variants = validated_data.pop('variants', None)
        price = validated_data.pop('price', None)
        stock = validated_data.pop('stock', None)
        size = (validated_data.pop('size', '') or '').strip()
        color = (validated_data.pop('color', '') or '').strip()
        if variants is None:
            variants = [{'size': size, 'color': color, 'price': price, 'stock': stock}]

        product = Product(**validated_data)
        product.save_with_unique_slug()

        for index, variant in enumerate(variants, start=1):
            ProductVariant.objects.create(
                product=product,
                sku=f"SKU-{product.id}" if index == 1 else f"SKU-{product.id}-{index}",
                **variant,
            )
        return product

from apps.products.models import ProductReport, ProductReportImage

class ProductReportImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductReportImage
        fields = ['id', 'image', 'created_at']

class ProductReportSerializer(serializers.ModelSerializer):
    reporter = UserSerializer(read_only=True)
    images = ProductReportImageSerializer(many=True, read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_slug = serializers.CharField(source='product.slug', read_only=True)
    store_name = serializers.CharField(source='product.store.name', read_only=True)
    
    class Meta:
        model = ProductReport
        fields = [
            'id', 'reporter', 'product_name', 'product_slug', 'store_name',
            'reason', 'description', 'status', 'images', 'created_at'
        ]
