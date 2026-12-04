from django.db import models
from django.conf import settings
from apps.stores.models import Store
from django.utils.translation import gettext_lazy as _

class Category(models.Model):
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = 'Categories'

AZ_TRANSLITERATION = str.maketrans({
    'ə': 'e', 'Ə': 'E', 'ı': 'i', 'İ': 'I', 'ö': 'o', 'Ö': 'O',
    'ü': 'u', 'Ü': 'U', 'ç': 'c', 'Ç': 'C', 'ş': 's', 'Ş': 'S', 'ğ': 'g', 'Ğ': 'G',
})


class Product(models.Model):
    STATUS_DRAFT = 'DRAFT'
    STATUS_PUBLISHED = 'PUBLISHED'
    STATUS_HIDDEN = 'HIDDEN'
    
    STATUS_CHOICES = [
        (STATUS_DRAFT, _('Qaralama')),
        (STATUS_PUBLISHED, _('Dərc edilib')),
        (STATUS_HIDDEN, _('Gizlədilib')),
    ]

    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='products')
    name = models.CharField(max_length=255)
    # Globally unique: public product URLs are /products/<slug>/ without a store prefix.
    slug = models.SlugField(max_length=255, unique=True)
    description = models.TextField(blank=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='products')
    brand = models.CharField(max_length=255, blank=True)
    main_image = models.ImageField(upload_to='products/images/')
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default=STATUS_DRAFT)
    
    views_count = models.PositiveIntegerField(default=0)
    whatsapp_clicks = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    @staticmethod
    def slugify_name(name):
        """ASCII slug with Azerbaijani letters transliterated ("Qırmızı Şərf" -> "qirmizi-serf")."""
        from django.utils.text import slugify
        text = str(name or '').translate(AZ_TRANSLITERATION)
        # Leave room for a "-<suffix>" inside max_length=255.
        return slugify(text)[:240].strip('-')

    @classmethod
    def random_slug(cls, name):
        """Base slug (or "product") plus a short random suffix."""
        import uuid
        base_slug = cls.slugify_name(name) or 'product'
        return f"{base_slug}-{uuid.uuid4().hex[:6]}"

    @classmethod
    def generate_unique_slug(cls, name):
        """Return a slug for ``name`` that no other product uses (any store)."""
        base_slug = cls.slugify_name(name)
        if not base_slug:
            # Names with no usable characters: random suffix, not product-N probing.
            slug = cls.random_slug(name)
            while cls.objects.filter(slug=slug).exists():
                slug = cls.random_slug(name)
            return slug
        slug = base_slug
        counter = 1
        while cls.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1
        return slug

    def save_with_unique_slug(self, attempts=3):
        """
        Insert a new product with a globally unique slug.

        generate_unique_slug() checks before inserting, so two concurrent creates
        can still pick the same slug; on IntegrityError retry with a random
        suffix inside a savepoint (up to ``attempts`` tries).
        """
        from django.db import IntegrityError, transaction
        self.slug = self.slug or self.generate_unique_slug(self.name)
        for attempt in range(attempts):
            try:
                with transaction.atomic():
                    self.save(force_insert=True)
                return self
            except IntegrityError:
                if attempt == attempts - 1 or Product.objects.filter(slug=self.slug).count() == 0:
                    raise
                self.pk = None
                self.slug = self.random_slug(self.name)
                # The image was already processed and stored on the first try.
                self._skip_image_processing = True
        return self

    def has_publishable_variant(self):
        """At least one variant priced above zero."""
        return self.variants.filter(price__gt=0).exists()
        
    def save(self, *args, **kwargs):
        if not self.slug:
            candidate = self.random_slug(self.name)
            while Product.objects.filter(slug=candidate).exists():
                candidate = self.random_slug(self.name)
            self.slug = candidate

        update_fields = kwargs.get('update_fields')
        should_check_image = (
            (update_fields is None or 'main_image' in update_fields)
            and not getattr(self, '_skip_image_processing', False)
        )
        if should_check_image:
            # Allow resizing if new or main_image changed
            if self.pk:
                old_obj = Product.objects.filter(pk=self.pk).only('main_image').first()
                if old_obj and old_obj.main_image != self.main_image and self.main_image:
                    resize_image(self.main_image)
            else:
                if self.main_image:
                    resize_image(self.main_image)
        super().save(*args, **kwargs)
    
    @property
    def base_price(self):
        variants = self.variants.all()
        return variants[0].price if variants else 0

    @property
    def total_stock(self):
        return sum(variant.stock for variant in self.variants.all())

from PIL import Image
from io import BytesIO
from django.core.files.uploadedfile import InMemoryUploadedFile
import sys

def resize_image(image_field, max_width=1200):
    if not image_field:
        return
        
    img = Image.open(image_field)
    
    # Check if resize is needed
    if img.width > max_width:
        output_size = (max_width, int(img.height * (max_width / img.width)))
        img = img.resize(output_size, Image.Resampling.LANCZOS)
    
    # Always compress/convert to JPEG or optimize
    output = BytesIO()
    # Convert RGBA/LA/P to RGB if necessary for JPEG
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGB")
        
    img.save(output, format='JPEG', quality=85, optimize=True)
    output.seek(0)
    
    # Change the file extension to .jpg in the filename
    filename = image_field.name.rsplit('.', 1)[0] + '.jpg'
    
    image_field.file = InMemoryUploadedFile(
        output,
        'ImageField',
        filename,
        'image/jpeg',
        sys.getsizeof(output),
        None
    )
    image_field.name = filename

class ProductVariant(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants')
    sku = models.CharField(max_length=100, blank=True)
    size = models.CharField(max_length=50, blank=True)
    color = models.CharField(max_length=50, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.product.name} - {self.color} / {self.size}"

class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='products/images/')
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'created_at']

    def __str__(self):
        return f"Image for {self.product.name}"

    def save(self, *args, **kwargs):
        # Resize only on creation or if image field is updated.
        if self.pk is None:
            resize_image(self.image)
        super().save(*args, **kwargs)

class ProductReview(models.Model):
    STATUS_VISIBLE = 'VISIBLE'
    STATUS_HIDDEN = 'HIDDEN'
    STATUS_CHOICES = [
        (STATUS_VISIBLE, 'Görünür'),
        (STATUS_HIDDEN, 'Gizli'),
    ]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='product_reviews')
    rating = models.PositiveIntegerField(choices=[(i, i) for i in range(1, 6)])
    comment = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_VISIBLE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('product', 'user')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.product.name} ({self.rating}/5)"

class ProductReviewImage(models.Model):
    review = models.ForeignKey(ProductReview, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='reviews/images/')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Image for Review {self.review.id}"

class ProductReport(models.Model):
    STATUS_OPEN = 'OPEN'
    STATUS_UNDER_REVIEW = 'UNDER_REVIEW'
    STATUS_RESOLVED = 'RESOLVED'
    
    STATUS_CHOICES = [
        (STATUS_OPEN, 'Açıq'),
        (STATUS_UNDER_REVIEW, 'Baxışdadır'),
        (STATUS_RESOLVED, 'Həll edilib'),
    ]

    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='product_reports')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reports')
    reason = models.CharField(max_length=255)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_OPEN)
    
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_product_reports')

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Report for {self.product.name} by {self.reporter.username}"

class ProductReportImage(models.Model):
    report = models.ForeignKey(ProductReport, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='reports/product_images/')
    created_at = models.DateTimeField(auto_now_add=True)
