"""
Sérialiseurs pour l'authentification et les utilisateurs TravelHub.
Conformes à la section 9.1 de TRAVELHUB_SPEC.md.
"""

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """
    Sérialiseur de profil utilisateur.
    Utilisé pour le profil de l'utilisateur connecté (/api/auth/me/) et le retour d'inscription.
    Ne retourne JAMAIS le mot de passe.
    """

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "date_joined",
        )
        read_only_fields = ("id", "date_joined")

    def validate_email(self, value):
        """Vérifie l'unicité de l'adresse courriel lors des mises à jour."""
        email = value.strip().lower()
        user = self.context.get("request").user if self.context.get("request") else None
        qs = User.objects.filter(email__iexact=email)
        if user and user.pk:
            qs = qs.exclude(pk=user.pk)
        if qs.exists():
            raise serializers.ValidationError("Cette adresse courriel est déjà utilisée.")
        return email


class UserSearchSerializer(serializers.ModelSerializer):
    """
    Sérialiseur pour la recherche d'utilisateurs (/api/users/?search=).
    N'expose JAMAIS l'adresse courriel ni les données sensibles des tiers.
    """

    class Meta:
        model = User
        fields = ("id", "username", "first_name", "last_name")
        read_only_fields = ("id", "username", "first_name", "last_name")


class RegisterSerializer(serializers.ModelSerializer):
    """
    Sérialiseur pour l'inscription d'un nouvel utilisateur.
    Valide la force du mot de passe et l'unicité du courriel.
    """

    password = serializers.CharField(
        write_only=True,
        required=True,
        style={"input_type": "password"},
    )
    password2 = serializers.CharField(
        write_only=True,
        required=True,
        style={"input_type": "password"},
        label="Confirmation du mot de passe",
    )

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "password",
            "password2",
        )
        extra_kwargs = {
            "first_name": {"required": False, "allow_blank": True},
            "last_name": {"required": False, "allow_blank": True},
        }

    def validate_email(self, value):
        email = value.strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("Cette adresse courriel est déjà utilisée.")
        return email

    def validate(self, attrs):
        password = attrs.get("password")
        password2 = attrs.get("password2")

        if password != password2:
            raise serializers.ValidationError({
                "password2": "Les deux mots de passe ne correspondent pas."
            })

        # Validation de la robustesse du mot de passe selon les validateurs Django configurés
        user_candidate = User(
            username=attrs.get("username", ""),
            email=attrs.get("email", ""),
            first_name=attrs.get("first_name", ""),
            last_name=attrs.get("last_name", ""),
        )
        validate_password(password, user=user_candidate)

        return attrs

    def create(self, validated_data):
        validated_data.pop("password2", None)
        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            password=validated_data["password"],
            first_name=validated_data.get("first_name", ""),
            last_name=validated_data.get("last_name", ""),
        )
        return user
