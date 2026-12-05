from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
import secrets

class Store(models.Model):
    STATUS_INVITED = 'INVITED'
    STATUS_CLAIMED = 'CLAIMED'
    STATUS_ACTIVE = 'ACTIVE'
    STATUS_INACTIVE = 'INACTIVE'
    STATUS_SUSPENDED = 'SUSPENDED'
    STATUS_PENDING_EMAIL = 'PENDING_EMAIL'
    STATUS_PENDING = 'PENDING'
    STATUS_REJECTED = 'REJECTED'

    STATUS_CHOICES = [
        (STATUS_PENDING_EMAIL, _('Email təsdiqi gözlənilir')),
        (STATUS_PENDING, _('Yoxlamada')),
        (STATUS_REJECTED, _('Rədd edilib')),
        (STATUS_INVITED, _('Dəvət edilib')),
        (STATUS_ACTIVE, _('Aktiv')),
        (STATUS_INACTIVE, _('Deaktiv (Gizli)')),
        (STATUS_SUSPENDED, _('Dayandırılıb')),
    ]

    TYPE_ONLINE = 'ONLINE'
    TYPE_PHYSICAL = 'PHYSICAL'

    TYPE_CHOICES = [
        (TYPE_ONLINE, _('Onlayn')),
        (TYPE_PHYSICAL, _('Fiziki mağaza')),
    ]

    THEME_MODERN = 'modern'
    THEME_MINIMAL = 'minimal'
    THEME_BOUTIQUE = 'boutique'
    THEME_CLASSIC = 'classic'

    THEME_CHOICES = [
        (THEME_MODERN, 'Modern'),
        (THEME_MINIMAL, 'Minimal'),
        (THEME_BOUTIQUE, 'Boutique'),
        (THEME_CLASSIC, 'Classic'),
    ]

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='stores')
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True, max_length=255)
    description = models.TextField(blank=True)
    logo = models.ImageField(upload_to='stores/logos/', blank=True, null=True)
    cover_image = models.ImageField(upload_to='stores/covers/', blank=True, null=True)
    phone = models.CharField(max_length=50, blank=True)
    whatsapp_number = models.CharField(max_length=50, blank=True)
    address = models.TextField(blank=True)
    instagram_url = models.URLField(blank=True)
    tiktok_url = models.URLField(blank=True)
    theme = models.CharField(max_length=50, choices=THEME_CHOICES, default=THEME_MODERN)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default=STATUS_PENDING_EMAIL)
    suspension_reason = models.TextField(blank=True, null=True)
    store_type = models.CharField(max_length=20, choices=TYPE_CHOICES, blank=True)
    city = models.CharField(max_length=100, blank=True)
    district = models.CharField(max_length=100, blank=True)
    other_url = models.URLField(blank=True)
    terms_accepted_at = models.DateTimeField(null=True, blank=True)
    admin_note = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

class StoreInvitation(models.Model):
    store = models.OneToOneField(Store, on_delete=models.CASCADE, related_name='invitation')
    token = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_revoked = models.BooleanField(default=False)

    @classmethod
    def generate_token(cls):
        return secrets.token_urlsafe(32)

    def __str__(self):
        return f"Invitation for {self.store.name}"

class StoreApplication(models.Model):
    DECISION_PENDING = 'PENDING'
    DECISION_APPROVED = 'APPROVED'
    DECISION_REJECTED = 'REJECTED'

    DECISION_CHOICES = [
        (DECISION_PENDING, 'Yoxlamada'),
        (DECISION_APPROVED, 'Təsdiqlənib'),
        (DECISION_REJECTED, 'Rədd edilib'),
    ]

    store = models.ForeignKey(Store, on_delete=models.PROTECT, related_name='applications')
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='store_applications',
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    data = models.JSONField()
    decision = models.CharField(max_length=20, choices=DECISION_CHOICES, default=DECISION_PENDING)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='decided_store_applications',
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)

    class Meta:
        ordering = ['submitted_at', 'id']

    def __str__(self):
        return f"Application for {self.store.name} ({self.decision})"

class StoreReport(models.Model):
    STATUS_OPEN = 'OPEN'
    STATUS_UNDER_REVIEW = 'UNDER_REVIEW'
    STATUS_RESOLVED = 'RESOLVED'

    STATUS_CHOICES = [
        (STATUS_OPEN, 'Açıq'),
        (STATUS_UNDER_REVIEW, 'Baxışdadır'),
        (STATUS_RESOLVED, 'Həll edilib'),
    ]

    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='reports')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='store_reports')
    reason = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resolved_store_reports',
    )

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Report for {self.store.name} by {self.user.username}"

class StoreReportImage(models.Model):
    report = models.ForeignKey(StoreReport, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='reports/images/')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Image for Report {self.report.id}"
