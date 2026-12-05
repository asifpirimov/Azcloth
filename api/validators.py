import os
import re
from decimal import Decimal, InvalidOperation
from PIL import Image, UnidentifiedImageError
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import URLValidator
from rest_framework.exceptions import ValidationError

ALLOWED_IMAGE_EXTENSIONS = {'jpg', 'jpeg', 'png', 'webp'}
ALLOWED_IMAGE_FORMATS = {'JPEG', 'PNG', 'WEBP'}
MAX_IMAGE_PIXELS = 25_000_000


def validate_image_upload(file, max_mb=5):
    """Validate uploaded image size, extension, format, pixel bounds, and integrity."""
    if file is None:
        return file

    max_bytes = max_mb * 1024 * 1024
    if getattr(file, 'size', 0) > max_bytes:
        raise ValidationError(f"Şəkil həcmi {max_mb}MB-dan çox ola bilməz.")

    ext = os.path.splitext(getattr(file, 'name', '') or '')[1].lstrip('.').lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError("Yalnız JPG, JPEG, PNG və WEBP formatlı şəkillər qəbul edilir.")

    try:
        file.seek(0)
        with Image.open(file) as img:
            if (img.format or '').upper() not in ALLOWED_IMAGE_FORMATS:
                raise ValidationError("Yalnız JPG, JPEG, PNG və WEBP formatlı şəkillər qəbul edilir.")
            if img.width * img.height > MAX_IMAGE_PIXELS:
                raise ValidationError("Şəkil ölçüsü çox böyükdür (maksimum 25 MP).")
            img.verify()
    except ValidationError:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError):
        raise ValidationError("Yüklənən fayl etibarlı şəkil deyil və ya zədələnib.")
    finally:
        try:
            file.seek(0)
        except Exception:
            pass

    return file


# A leading "scheme:" without dots (javascript:, data:, mailto:) is an explicit
# scheme; "instagram.com/x" or "shop.az:8080" is a bare host.
_EXPLICIT_SCHEME = re.compile(r'^[A-Za-z][A-Za-z0-9+\-]*:')


def default_https_scheme(value):
    """Prepend https:// to a non-empty value typed without a scheme."""
    cleaned = '' if value is None else str(value).strip()
    if not cleaned or '://' in cleaned or _EXPLICIT_SCHEME.match(cleaned):
        return cleaned
    if cleaned.startswith('//'):
        return 'https:' + cleaned
    return 'https://' + cleaned


def validate_safe_url(value, field_name='URL', assume_https=False):
    """Allow empty string or a valid http/https URL; reject unsafe schemes.

    With ``assume_https`` a value typed without a scheme (``instagram.com/x``)
    gets ``https://`` before validation; explicit schemes are left untouched.
    """
    if value is None:
        return ''
    cleaned = str(value).strip()
    if not cleaned:
        return ''
    if assume_https:
        cleaned = default_https_scheme(cleaned)

    validator = URLValidator(schemes=['http', 'https'])
    try:
        validator(cleaned)
    except DjangoValidationError:
        raise ValidationError(
            f"{field_name} yalnız http:// və ya https:// ilə başlayan düzgün URL olmalıdır."
        )
    return cleaned


def sanitize_spreadsheet_text(value):
    """Strip whitespace and neutralize spreadsheet formula prefixes."""
    if value is None:
        return ''
    text = str(value).strip()
    if text and text[0] in ('=', '+', '-', '@', '\t', '\r'):
        return "'" + text
    return text


AZ_MOBILE_PREFIXES = ('10', '50', '51', '55', '60', '70', '77', '99')
AZ_PHONE_ERROR = "Düzgün WhatsApp nömrəsi daxil edin (məs. 050 123 45 67)."
AZ_CONTACT_PHONE_ERROR = "Düzgün telefon nömrəsi daxil edin (məs. 050 123 45 67)."
_PHONE_SEPARATORS = str.maketrans('', '', ' -()\t')


def normalize_az_phone(value):
    """
    Normalise an Azerbaijani mobile number to ``994XXXXXXXXX``.

    Accepts ``0XX XXX XX XX``, ``XX XXX XX XX`` (9 digits), ``994XXXXXXXXX``
    and ``+994 XX XXX XX XX`` with any spaces, dashes or parentheses.
    Returns ``None`` when the value is not a valid Azerbaijani mobile number.
    Empty input returns ``''``.
    """
    if value is None:
        return ''
    raw = str(value).strip()
    if not raw:
        return ''

    compact = raw.translate(_PHONE_SEPARATORS)
    if compact.startswith('+'):
        compact = compact[1:]
        if not compact.startswith('994'):
            return None
    # ASCII 0-9 only: str.isdigit() also accepts Arabic-Indic, full-width, etc.
    if not compact or not all('0' <= ch <= '9' for ch in compact):
        return None

    if len(compact) == 12 and compact.startswith('994'):
        local = compact[3:]
    elif len(compact) == 10 and compact.startswith('0'):
        local = compact[1:]
    elif len(compact) == 9:
        local = compact
    else:
        return None

    if local[:2] not in AZ_MOBILE_PREFIXES:
        return None
    return f'994{local}'


def validate_az_phone(value, allow_blank=True, message=AZ_PHONE_ERROR):
    """DRF-style validator: return the normalised number or raise ValidationError."""
    normalized = normalize_az_phone(value)
    if normalized is None:
        raise ValidationError(message)
    if normalized == '' and not allow_blank:
        raise ValidationError(message)
    return normalized


def mask_phone(value):
    """Mask the middle digits of a phone number for logs/console output."""
    text = '' if value is None else str(value)
    if len(text) <= 5:
        return '*' * len(text)
    return f'{text[:3]}{"*" * (len(text) - 5)}{text[-2:]}'


# ProductVariant.price is DecimalField(max_digits=10, decimal_places=2).
MAX_VARIANT_PRICE = Decimal('99999999.99')
MAX_VARIANT_STOCK = 1_000_000
_CENT = Decimal('0.01')


def validate_variant_price(value, label='Qiymət'):
    """
    Shared price rule for product create, PATCH and Excel import.

    Returns a Decimal with exactly 2 decimal places, or raises ValidationError.
    The value must be a finite number > 0, have at most 2 decimal places (so it
    can never round to 0.00 in the decimal(10,2) column) and be <= 99999999.99.
    """
    if isinstance(value, bool) or value is None:
        raise ValidationError(f"{label} düzgün ədəd olmalıdır.")
    try:
        price = Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError):
        raise ValidationError(f"{label} düzgün ədəd olmalıdır.")
    if not price.is_finite():
        raise ValidationError(f"{label} düzgün ədəd olmalıdır.")
    if price <= 0:
        raise ValidationError(f"{label} 0-dan böyük olmalıdır.")
    if price > MAX_VARIANT_PRICE:
        raise ValidationError(f"{label} maksimum {MAX_VARIANT_PRICE} ola bilər.")
    if price != price.quantize(_CENT):
        raise ValidationError(f"{label} ən çox 2 onluq rəqəmlə yazıla bilər (məs. 49.90).")
    return price.quantize(_CENT)


def validate_variant_stock(value, label='Stok'):
    """Shared stock rule: a whole number from 0 to 1,000,000."""
    if isinstance(value, bool) or value is None:
        raise ValidationError(f"{label} düzgün tam ədəd olmalıdır.")
    try:
        stock = Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError):
        raise ValidationError(f"{label} düzgün tam ədəd olmalıdır.")
    if not stock.is_finite() or stock != stock.to_integral_value():
        raise ValidationError(f"{label} düzgün tam ədəd olmalıdır.")
    if stock < 0:
        raise ValidationError(f"{label} mənfi ola bilməz.")
    if stock > MAX_VARIANT_STOCK:
        raise ValidationError(f"{label} maksimum {MAX_VARIANT_STOCK} ola bilər.")
    return int(stock)


def validation_message(exc):
    """First human-readable message from a DRF ValidationError."""
    detail = exc.detail
    while isinstance(detail, (list, tuple)) and detail:
        detail = detail[0]
    if isinstance(detail, dict) and detail:
        return validation_message(ValidationError(next(iter(detail.values()))))
    return str(detail)
