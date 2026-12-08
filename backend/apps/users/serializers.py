"""
apps/users/serializers.py
-------------------------
Serializers pour l'authentification et les profils utilisateurs.
"""
from django.db.models import Q
from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field, OpenApiTypes
from apps.users.models import User, Photo, Favorite
from apps.catalogue.models import Product

class UserSerializer(serializers.ModelSerializer):
    """Serializer complet — lecture/écriture du profil utilisateur."""
    spaces = serializers.DictField(source='get_spaces', read_only=True)
    organisations_created = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'uuid', 'username', 'email',
            'first_name', 'last_name', 'password',
            'is_staff', 'role', 'spaces', 'kyc_status', 'organisations_created',
            'date_joined'
        ]
        extra_kwargs = {
            'password': {'write_only': True},
            'is_staff': {'read_only': True},
            'role': {'read_only': True},
            'date_joined': {'read_only': True},
        }

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_organisations_created(self, obj):
        return [{'uuid': str(o.uuid), 'name': o.name} for o in obj.organisations_created.all()]

    def create(self, validated_data):
        password = validated_data.pop('password', None)
        user = User(**validated_data)
        if password:
            user.set_password(password)
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class UserSignupSerializer(serializers.ModelSerializer):
    """Serializer d'inscription — crée un compte utilisateur."""
    password = serializers.CharField(write_only=True, min_length=6)
    plan = serializers.ChoiceField(
        choices=['FREE', 'PRO'],
        default='FREE',
        write_only=True,
    )

    class Meta:
        model = User
        fields = ['uuid', 'username', 'email', 'first_name', 'last_name', 'password', 'role', 'plan']
        read_only_fields = ['uuid']

    def create(self, validated_data):
        from django.utils import timezone
        from datetime import timedelta
        from apps.payments.models import Subscription

        plan = validated_data.pop('plan', 'FREE')
        duration_days = 14 if plan == 'FREE' else 30
        plan_expires_at = timezone.now() + timedelta(days=duration_days)

        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            role=validated_data.get('role'),
            plan=plan,
            plan_expires_at=plan_expires_at,
        )
        Subscription.objects.create(user=user, plan=plan, expires_at=plan_expires_at)
        return user


class MobileSignupSerializer(serializers.ModelSerializer):
    """
    Serializer d'inscription mobile.
    Crée un compte INACTIF (is_active=False) qui sera activé
    uniquement après vérification du code OTP envoyé par email.
    """
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = User
        fields = ['uuid', 'username', 'email', 'first_name', 'last_name', 'password', 'role']
        read_only_fields = ['uuid']

    def validate_role(self, value):
        valid_roles = [c[0] for c in User.ROLE_CHOICES]
        if value not in valid_roles:
            raise serializers.ValidationError(
                f"Rôle invalide. Valeurs acceptées : {', '.join(valid_roles)}"
            )
        return value

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            role=validated_data.get('role'),
            is_active=False,  # Compte inactif jusqu'à validation OTP
        )
        return user


class UserLoginSerializer(serializers.Serializer):

    """
    Serializer de connexion.
    Accepte 'email' ou 'username' pour une compatibilité maximale avec le frontend.
    """
    email    = serializers.EmailField(required=False)
    username = serializers.CharField(required=False)
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        identifier = data.get('email') or data.get('username')
        password = data.get('password')

        if not identifier:
            raise serializers.ValidationError("L'email ou le nom d'utilisateur est requis.")

        try:
            # prefetch_related évite les requêtes supplémentaires dans get_spaces()
            user_obj = User.objects.prefetch_related(
                'group_memberships__role',
                'organisations_created',
            ).get(Q(email__iexact=identifier) | Q(username__iexact=identifier))
        except User.DoesNotExist:
            raise serializers.ValidationError("EMAIL_NOT_FOUND")

        if not user_obj.is_active:
            raise serializers.ValidationError("ACCOUNT_INACTIVE")

        # check_password() évite la 2ème requête DB qu'authenticate() déclencherait
        if not user_obj.check_password(password):
            raise serializers.ValidationError("WRONG_PASSWORD")

        data['user'] = user_obj
        return data


class FarmerDirectorySerializer(serializers.ModelSerializer):
    """
    Serializer pour l'annuaire de découverte des agriculteurs.
    Agrège les informations sur les parcelles et les cultures.
    """
    total_area = serializers.SerializerMethodField()
    crops      = serializers.SerializerMethodField()
    location   = serializers.SerializerMethodField()
    # ✅ AJOUTÉ : permet au frontend de vérifier le type de compte si besoin
    spaces     = serializers.DictField(source='get_spaces', read_only=True)

    class Meta:
        model = User
        fields = [
            'uuid', 'username', 'email', 'first_name', 'last_name',
            'total_area', 'crops', 'location',
            'spaces',  # ✅ AJOUTÉ
        ]

    @extend_schema_field(OpenApiTypes.FLOAT)
    def get_total_area(self, obj):
        from django.db.models import Sum
        return obj.parcels.aggregate(total=Sum('parcel_crops__area'))['total'] or 0.0

    @extend_schema_field(OpenApiTypes.STR)
    def get_crops(self, obj):
        from apps.crops.models import ParcelCrop
        return list(
            ParcelCrop.objects.filter(parcel__owner=obj)
            .values_list('crop__name', flat=True)
            .distinct()
        )

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_location(self, obj):
        parcel = obj.parcels.first()
        return parcel.get_center() if parcel else None



class PhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Photo
        fields = ['id', 'photo', 'created_at']
        read_only_fields = ['created_at']

class FavoriteSerializer(serializers.ModelSerializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.all())
    product_detail = serializers.SerializerMethodField()

    class Meta:
        model = Favorite
        fields = ['id', 'product', 'product_detail']

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_product_detail(self, obj):
        p = obj.product
        request = self.context.get('request')

        image_file = getattr(p, 'image', None) or getattr(p, 'main_image', None)
        if not image_file and hasattr(p, 'images'):
            first = p.images.first()
            image_file = getattr(first, 'image', None) if first else None

        image_url = None
        if image_file:
            try:
                image_url = image_file.url
                if request:
                    image_url = request.build_absolute_uri(image_url)
            except ValueError:
                image_url = None

        return {
            'id': str(p.pk),
            'name': getattr(p, 'name', None) or getattr(p, 'title', None) or str(p),
            'price': str(p.price) if getattr(p, 'price', None) is not None else None,
            'image': image_url,
        }