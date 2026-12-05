from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from apps.accounts.models import User


def _validate_user_password(password, username='', email=''):
    temp_user = User(username=username or '', email=email or '')
    try:
        validate_password(password, user=temp_user)
    except DjangoValidationError as exc:
        raise serializers.ValidationError({'password': list(exc.messages)})


class UserSerializer(serializers.ModelSerializer):
    store_slug = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role', 'store_slug']

    def get_store_slug(self, obj):
        if obj.role == 'SELLER':
            store = obj.stores.filter(status='ACTIVE').first()
            if store:
                return store.slug
        return None


class ProfileSerializer(UserSerializer):
    """The user's own profile. Only ProfileView may use it: it carries support_phone.

    UserSerializer stays phone-free because it is nested in reviews, reports and
    login responses.
    """

    class Meta(UserSerializer.Meta):
        fields = UserSerializer.Meta.fields + ['support_phone']
        read_only_fields = fields


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password']

    def validate_email(self, value):
        cleaned = (value or '').strip().lower()
        if not cleaned:
            raise serializers.ValidationError('Email tələb olunur.')
        if User.objects.filter(email__iexact=cleaned).exists():
            raise serializers.ValidationError('Bu email artıq qeydiyyatdan keçib.')
        return cleaned

    def validate(self, attrs):
        _validate_user_password(
            attrs.get('password', ''),
            username=attrs.get('username', ''),
            email=attrs.get('email', ''),
        )
        return attrs

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            role=User.ROLE_BUYER
        )
        return user


TERMS_ACCEPTED_MSG = 'Satıcı qaydalarını qəbul etməlisiniz.'
REQUIRED_MSG = 'Bu sahə tələb olunur.'


class _TermsAcceptedField(serializers.Field):
    """Accepts boolean true (or "true"/"1"/"on" from forms); anything else is an error."""

    default_error_messages = {
        'required': TERMS_ACCEPTED_MSG,
        'null': TERMS_ACCEPTED_MSG,
        'invalid': TERMS_ACCEPTED_MSG,
    }

    def to_internal_value(self, data):
        if data is True or (isinstance(data, str) and data.strip().lower() in ('true', '1', 'on')):
            return True
        self.fail('invalid')

    def to_representation(self, value):
        return bool(value)


class StoreRegisterSerializer(serializers.ModelSerializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    first_name = serializers.CharField(
        max_length=150, error_messages={'required': REQUIRED_MSG, 'blank': REQUIRED_MSG, 'null': REQUIRED_MSG},
    )
    last_name = serializers.CharField(
        max_length=150, error_messages={'required': REQUIRED_MSG, 'blank': REQUIRED_MSG, 'null': REQUIRED_MSG},
    )
    terms_accepted = _TermsAcceptedField(write_only=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'first_name', 'last_name', 'terms_accepted']

    def validate_email(self, value):
        cleaned = (value or '').strip().lower()
        if not cleaned:
            raise serializers.ValidationError('Email tələb olunur.')
        if User.objects.filter(email__iexact=cleaned).exists():
            raise serializers.ValidationError('Bu email artıq qeydiyyatdan keçib.')
        return cleaned

    def validate(self, attrs):
        _validate_user_password(
            attrs.get('password', ''),
            username=attrs.get('username', ''),
            email=attrs.get('email', ''),
        )
        return attrs

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            role=User.ROLE_SELLER
        )
        return user
