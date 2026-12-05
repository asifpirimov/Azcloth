"""Open store registration: validation, snapshot and submission of applications."""

from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify
from rest_framework.exceptions import ValidationError

from api.validators import AZ_CONTACT_PHONE_ERROR, validate_az_phone, validate_safe_url

from .models import Store, StoreApplication

REQUIRED_MSG = 'Bu sahə tələb olunur.'
STORE_TYPE_MSG = 'Mağaza növü ONLINE və ya PHYSICAL olmalıdır.'

MAX_LENGTH_MSG = 'Maksimum {n} simvol ola bilər.'
LENGTH_LIMITED_FIELDS = (
    'name', 'whatsapp_number', 'phone', 'city', 'district',
    'instagram_url', 'tiktok_url', 'other_url',
)
TEXT_FIELDS = ('name', 'description', 'phone', 'city', 'district', 'address')
URL_FIELDS = ('instagram_url', 'tiktok_url', 'other_url')
URL_FIELD_LABELS = {
    'instagram_url': 'Instagram linki',
    'tiktok_url': 'TikTok linki',
    'other_url': 'Digər link',
}
ADDRESS_FIELDS = ('city', 'district', 'address')
APPLICATION_FIELDS = (
    'name', 'whatsapp_number', 'phone', 'store_type', 'city', 'district',
    'address', 'instagram_url', 'tiktok_url', 'other_url', 'description',
)


def unique_store_slug(name: str) -> str:
    """Slugify ``name`` and add a -1, -2 ... suffix until it is unused."""
    max_len = Store._meta.get_field('slug').max_length
    base_slug = (slugify(name) or 'magaza')[:max_len].strip('-') or 'magaza'
    slug = base_slug
    counter = 1
    while Store.objects.filter(slug=slug).exists():
        suffix = f"-{counter}"
        slug = f"{base_slug[:max_len - len(suffix)].rstrip('-')}{suffix}"
        counter += 1
    return slug


def _text(value):
    return '' if value is None else str(value).strip()


def clean_application_fields(data, *, partial=False):
    """Validate and normalise application fields; raise DRF ValidationError.

    Unknown keys are ignored. With ``partial=True`` only the keys present are
    validated (an ONLINE store_type still forces the address fields blank).
    """
    errors = {}
    cleaned = {}

    def wanted(key):
        return not partial or key in data

    if wanted('name'):
        name = _text(data.get('name'))
        if name:
            cleaned['name'] = name
        else:
            errors['name'] = [REQUIRED_MSG]

    if wanted('whatsapp_number'):
        raw = _text(data.get('whatsapp_number'))
        if not raw:
            errors['whatsapp_number'] = [REQUIRED_MSG]
        else:
            try:
                cleaned['whatsapp_number'] = validate_az_phone(raw, allow_blank=False)
            except ValidationError as exc:
                errors['whatsapp_number'] = [str(m) for m in exc.detail]

    if wanted('phone'):
        try:
            cleaned['phone'] = validate_az_phone(
                    _text(data.get('phone')), allow_blank=True, message=AZ_CONTACT_PHONE_ERROR
                )
        except ValidationError as exc:
            errors['phone'] = [str(m) for m in exc.detail]

    store_type = None
    if wanted('store_type'):
        store_type = _text(data.get('store_type'))
        if not store_type:
            errors['store_type'] = [REQUIRED_MSG]
            store_type = None
        elif store_type not in (Store.TYPE_ONLINE, Store.TYPE_PHYSICAL):
            errors['store_type'] = [STORE_TYPE_MSG]
            store_type = None
        else:
            cleaned['store_type'] = store_type

    if store_type == Store.TYPE_ONLINE:
        for key in ADDRESS_FIELDS:
            cleaned[key] = ''
    else:
        for key in ('city', 'district', 'address'):
            if not wanted(key):
                continue
            value = _text(data.get(key))
            if value:
                cleaned[key] = value
            elif store_type == Store.TYPE_PHYSICAL and not partial:
                errors[key] = [REQUIRED_MSG]
            else:
                cleaned[key] = value

    if wanted('description'):
        cleaned['description'] = _text(data.get('description'))

    for key in URL_FIELDS:
        if wanted(key):
            try:
                cleaned[key] = validate_safe_url(
                    data.get(key), field_name=URL_FIELD_LABELS[key], assume_https=True,
                )
            except ValidationError as exc:
                errors[key] = [str(m) for m in exc.detail]

    for key in LENGTH_LIMITED_FIELDS:
        limit = Store._meta.get_field(key).max_length
        if key in cleaned and key not in errors and len(cleaned[key]) > limit:
            errors[key] = [MAX_LENGTH_MSG.format(n=limit)]

    if errors:
        raise ValidationError(errors)
    return cleaned


def snapshot(store):
    """Applicant-facing data of a store plus owner contact; never admin_note."""
    data = {key: getattr(store, key) for key in APPLICATION_FIELDS}
    owner = store.owner
    data.update(
        owner_first_name=owner.first_name if owner else '',
        owner_last_name=owner.last_name if owner else '',
        owner_email=owner.email if owner else '',
        owner_username=owner.username if owner else '',
    )
    return data


def submit_application(store, user):
    """Record an immutable snapshot, audit it and notify admins."""
    from api.admin_views import log_audit  # circular-import risk at module level

    resubmission = store.applications.exists()
    application = StoreApplication.objects.create(
        store=store, submitted_by=user, data=snapshot(store),
    )
    log_audit(
        user,
        'store_application_resubmitted' if resubmission else 'store_application_submitted',
        'Store',
        store.pk,
        {'application_id': application.pk},
    )
    notify_admins_new_application(application)
    return application


def promote_verified_seller(user):
    """Submit the application of a seller whose email is now verified.

    Every route that verifies an email (OTP, password reset, Google login, and
    the seller status view as a self-heal) calls this. Only a PENDING_EMAIL
    store moves, to PENDING (never ACTIVE), via a conditional update, so calling
    it again never creates a second application. Returns the application or None.
    """
    with transaction.atomic():
        pks = list(
            Store.objects.filter(owner=user, status=Store.STATUS_PENDING_EMAIL)
            .values_list('pk', flat=True)
        )
        application = None
        for pk in pks:
            moved = Store.objects.filter(pk=pk, status=Store.STATUS_PENDING_EMAIL).update(
                status=Store.STATUS_PENDING, updated_at=timezone.now(),
            )
            if moved == 1:
                application = submit_application(Store.objects.get(pk=pk), user)
        return application


def notify_admins_new_application(application):
    """Placeholder: admin notification is specified in spec section 7 (not yet built)."""
    return None
