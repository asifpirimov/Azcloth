from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import AdminUserCreationForm, UserChangeForm
from django.core.exceptions import ValidationError as FormValidationError
from rest_framework.exceptions import ValidationError as DRFValidationError

from api.validators import AZ_CONTACT_PHONE_ERROR, validate_az_phone
from django.utils.translation import gettext_lazy as _

from .models import VIEW_SUPPORT_PHONE_PERM, User

SUPPORT_PHONE = 'support_phone'


def _without_phone(names):
    return tuple(name for name in names if name != SUPPORT_PHONE)


class NormalisedSupportPhoneMixin:
    """Admin writes must store the same normalised form the API stores."""

    def clean_support_phone(self):
        value = self.cleaned_data.get(SUPPORT_PHONE, '')
        try:
            return validate_az_phone(value, allow_blank=True, message=AZ_CONTACT_PHONE_ERROR)
        except DRFValidationError as exc:
            raise FormValidationError(AZ_CONTACT_PHONE_ERROR) from exc


class UserAdminChangeForm(NormalisedSupportPhoneMixin, UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = User


class UserAdminCreationForm(NormalisedSupportPhoneMixin, AdminUserCreationForm):
    class Meta(AdminUserCreationForm.Meta):
        model = User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Django's standard user admin plus AzCloth fields.

    support_phone is personal data: it is shown (and editable) only for users with
    accounts.view_support_phone. Everyone else gets no form field, no column, no
    read-only value and no changelist lookup on it.
    """

    form = UserAdminChangeForm
    add_form = UserAdminCreationForm
    fieldsets = BaseUserAdmin.fieldsets + (
        (_('AzCloth'), {'fields': ('role', 'is_email_verified', SUPPORT_PHONE)}),
    )
    list_display = BaseUserAdmin.list_display + ('role', 'is_email_verified', SUPPORT_PHONE)
    list_filter = BaseUserAdmin.list_filter + ('role', 'is_email_verified')

    @staticmethod
    def can_view_support_phone(request):
        return bool(request and request.user.has_perm(VIEW_SUPPORT_PHONE_PERM))

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        if self.can_view_support_phone(request):
            return fieldsets
        return [
            (name, {**options, 'fields': _without_phone(options.get('fields', ()))})
            for name, options in fieldsets
        ]

    def get_fields(self, request, obj=None):
        fields = super().get_fields(request, obj)
        return fields if self.can_view_support_phone(request) else list(_without_phone(fields))

    def get_list_display(self, request):
        list_display = super().get_list_display(request)
        return list_display if self.can_view_support_phone(request) else _without_phone(list_display)

    def get_readonly_fields(self, request, obj=None):
        readonly = super().get_readonly_fields(request, obj)
        return readonly if self.can_view_support_phone(request) else _without_phone(readonly)

    def get_search_fields(self, request):
        search_fields = super().get_search_fields(request)
        if self.can_view_support_phone(request):
            return search_fields
        return tuple(f for f in search_fields if not f.lstrip('^=@').startswith(SUPPORT_PHONE))

    def get_sortable_by(self, request):
        sortable = super().get_sortable_by(request)
        return sortable if self.can_view_support_phone(request) else _without_phone(sortable)

    def lookup_allowed(self, lookup, value, request):
        # Without this, ?support_phone__startswith=… on the changelist would let a
        # staff user without the permission probe numbers by result count.
        if lookup.split('__')[0] == SUPPORT_PHONE and not self.can_view_support_phone(request):
            return False
        return super().lookup_allowed(lookup, value, request)
