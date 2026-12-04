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


class StoreRegisterSerializer(serializers.ModelSerializer):
    token = serializers.CharField(write_only=True)
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'token']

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
        # Token claiming is handled atomically inside StoreRegisterView.
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            role=User.ROLE_SELLER
        )
        return user
