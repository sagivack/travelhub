"""
Sérialiseurs Django REST Framework pour l'application trips.
Conformes aux sections 7, 8 et 9 de TRAVELHUB_SPEC.md.
Toutes les règles de validation partagées (trips/validators.py) sont appliquées
et converties en rest_framework.serializers.ValidationError (400 Bad Request).
"""

from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.exceptions import NON_FIELD_ERRORS, ValidationError as DjangoValidationError
from rest_framework import serializers

from trips.models import Activity, Destination, Participation, Trip
from trips.permissions import get_trip_role
from trips.validators import (
    validate_activity_within_destination,
    validate_destination_date_reduction,
    validate_destination_dates,
    validate_destination_no_overlap,
    validate_destination_within_trip,
    validate_immutable_field,
    validate_not_blank,
    validate_positive_cost,
    validate_trip_date_reduction,
    validate_trip_dates,
)

User = get_user_model()


def to_drf_errors(exc: DjangoValidationError):
    """Convertit une erreur Django en erreurs DRF (clé non_field_errors pour l'erreur globale)."""
    if not hasattr(exc, "error_dict"):
        return exc.messages
    return {
        ("non_field_errors" if field == NON_FIELD_ERRORS else field): messages
        for field, messages in exc.message_dict.items()
    }


class UserSummarySerializer(serializers.ModelSerializer):
    """Résumé d'un utilisateur (sans aucune donnée sensible)."""

    class Meta:
        model = User
        fields = ("id", "username", "first_name", "last_name")
        read_only_fields = fields


class ParticipationSerializer(serializers.ModelSerializer):
    """Sérialiseur de participation pour la consultation des participants."""

    user = UserSummarySerializer(read_only=True)
    role_display = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = Participation
        fields = ("id", "user", "role", "role_display", "joined_at")
        read_only_fields = ("id", "user", "role_display", "joined_at")


class ParticipantAddSerializer(serializers.Serializer):
    """Sérialiseur pour ajouter un participant à un voyage."""

    user_id = serializers.IntegerField(required=True)
    role = serializers.ChoiceField(
        choices=[
            (Participation.Role.EDITOR, "Éditeur"),
            (Participation.Role.VIEWER, "Lecteur"),
        ],
        required=True,
    )

    def validate_user_id(self, value):
        if not User.objects.filter(id=value).exists():
            raise serializers.ValidationError("Utilisateur introuvable.")
        return value

    def validate(self, attrs):
        trip = self.context.get("trip")
        user_id = attrs.get("user_id")

        if trip and Participation.objects.filter(trip=trip, user_id=user_id).exists():
            raise serializers.ValidationError({
                "user_id": "Cet utilisateur est déjà participant à ce voyage."
            })
        return attrs


class ParticipantUpdateSerializer(serializers.Serializer):
    """Sérialiseur pour modifier le rôle d'un participant."""

    role = serializers.ChoiceField(
        choices=[
            (Participation.Role.EDITOR, "Éditeur"),
            (Participation.Role.VIEWER, "Lecteur"),
        ],
        required=True,
    )


class ActivitySerializer(serializers.ModelSerializer):
    """
    Sérialiseur d'une activité.
    Expose le libellé de catégorie et applique les validations métier.
    """

    category_label = serializers.CharField(source="get_category_display", read_only=True)

    class Meta:
        model = Activity
        fields = (
            "id",
            "destination",
            "name",
            "description",
            "category",
            "category_label",
            "date",
            "start_time",
            "cost",
            "created_at",
        )
        read_only_fields = ("id", "category_label", "created_at")

    def validate(self, attrs):
        request = self.context.get("request")
        user = request.user if request else None

        destination = attrs.get("destination", getattr(self.instance, "destination", None))
        name = attrs.get("name", getattr(self.instance, "name", None))
        date_val = attrs.get("date", getattr(self.instance, "date", None))
        cost = attrs.get("cost", getattr(self.instance, "cost", None))

        # Vérification des droits d'écriture sur le voyage parent (owner ou editor)
        if not self.instance:
            if not destination:
                raise serializers.ValidationError({"destination": "Ce champ est obligatoire."})
            role = get_trip_role(user, destination.trip)
            if role not in (Participation.Role.OWNER, Participation.Role.EDITOR):
                raise serializers.ValidationError({
                    "destination": "Destination introuvable ou accès refusé."
                })

        try:
            if name is not None:
                validate_not_blank(name, "name")
            if destination and date_val:
                validate_activity_within_destination(date_val, destination)
            if cost is not None:
                validate_positive_cost(cost)
            if self.instance and "destination" in attrs:
                validate_immutable_field(self.instance, "destination", attrs["destination"])
        except DjangoValidationError as exc:
            raise serializers.ValidationError(to_drf_errors(exc))

        return attrs


class DestinationSerializer(serializers.ModelSerializer):
    """
    Sérialiseur de destination.
    Coordonnées et code pays gérés automatiquement par le géocodage (lecture seule).
    """

    activity_count = serializers.IntegerField(read_only=True, default=0)
    total_cost = serializers.DecimalField(
        max_digits=20,
        decimal_places=2,
        read_only=True,
        default=Decimal("0.00"),
    )

    class Meta:
        model = Destination
        fields = (
            "id",
            "trip",
            "city",
            "country",
            "country_code",
            "latitude",
            "longitude",
            "arrival_date",
            "departure_date",
            "notes",
            "activity_count",
            "total_cost",
            "created_at",
        )
        read_only_fields = (
            "id",
            "country_code",
            "latitude",
            "longitude",
            "activity_count",
            "total_cost",
            "created_at",
        )

    def validate(self, attrs):
        request = self.context.get("request")
        user = request.user if request else None

        trip = attrs.get("trip", getattr(self.instance, "trip", None))
        city = attrs.get("city", getattr(self.instance, "city", None))
        country = attrs.get("country", getattr(self.instance, "country", None))
        arrival_date = attrs.get("arrival_date", getattr(self.instance, "arrival_date", None))
        departure_date = attrs.get("departure_date", getattr(self.instance, "departure_date", None))

        # Vérification des droits d'écriture sur le voyage parent (owner ou editor)
        if not self.instance:
            if not trip:
                raise serializers.ValidationError({"trip": "Ce champ est obligatoire."})
            role = get_trip_role(user, trip)
            if role not in (Participation.Role.OWNER, Participation.Role.EDITOR):
                raise serializers.ValidationError({
                    "trip": "Voyage introuvable ou accès refusé."
                })

        try:
            if city is not None:
                validate_not_blank(city, "city")
            if country is not None:
                validate_not_blank(country, "country")
            if arrival_date and departure_date:
                validate_destination_dates(arrival_date, departure_date)
            if trip and arrival_date and departure_date:
                validate_destination_within_trip(arrival_date, departure_date, trip)
                validate_destination_no_overlap(self.instance, trip, arrival_date, departure_date)
            if self.instance and arrival_date and departure_date:
                validate_destination_date_reduction(self.instance, arrival_date, departure_date)
            if self.instance and "trip" in attrs:
                validate_immutable_field(self.instance, "trip", attrs["trip"])
        except DjangoValidationError as exc:
            raise serializers.ValidationError(to_drf_errors(exc))

        return attrs


class DestinationDetailSerializer(DestinationSerializer):
    """Sérialiseur de destination incluant la liste de ses activités imbriquées."""

    activities = ActivitySerializer(many=True, read_only=True)
    # Calculés sur les activités préchargées : la destination imbriquée n'est pas annotée.
    activity_count = serializers.SerializerMethodField()
    total_cost = serializers.SerializerMethodField()

    class Meta(DestinationSerializer.Meta):
        fields = DestinationSerializer.Meta.fields + ("activities",)

    def get_activity_count(self, obj) -> int:
        return len(obj.activities.all())

    def get_total_cost(self, obj) -> str:
        return str(sum((act.cost for act in obj.activities.all()), Decimal("0.00")))


class TripSerializer(serializers.ModelSerializer):
    """
    Sérialiseur principal de voyage (liste et création/mise à jour standard).
    Calcule duration_days, my_role, destination_count, activity_count et total_cost.
    """

    owner = UserSummarySerializer(read_only=True)
    my_role = serializers.SerializerMethodField()
    duration_days = serializers.IntegerField(read_only=True)
    destination_count = serializers.IntegerField(read_only=True, default=0)
    activity_count = serializers.IntegerField(read_only=True, default=0)
    total_cost = serializers.DecimalField(
        max_digits=20,
        decimal_places=2,
        read_only=True,
        default=Decimal("0.00"),
    )

    class Meta:
        model = Trip
        fields = (
            "id",
            "title",
            "description",
            "start_date",
            "end_date",
            "status",
            "image_url",
            "duration_days",
            "owner",
            "my_role",
            "destination_count",
            "activity_count",
            "total_cost",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "duration_days",
            "owner",
            "my_role",
            "destination_count",
            "activity_count",
            "total_cost",
            "created_at",
            "updated_at",
        )

    def get_my_role(self, obj) -> str | None:
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return get_trip_role(request.user, obj)
        return None

    def validate(self, attrs):
        title = attrs.get("title", getattr(self.instance, "title", None))
        start_date = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end_date = attrs.get("end_date", getattr(self.instance, "end_date", None))

        try:
            if title is not None:
                validate_not_blank(title, "title")
            if start_date and end_date:
                validate_trip_dates(start_date, end_date)
            if self.instance and (start_date or end_date):
                validate_trip_date_reduction(self.instance, start_date, end_date)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(to_drf_errors(exc))

        return attrs


class TripDetailSerializer(TripSerializer):
    """
    Sérialiseur détaillé d'un voyage (action retrieve).
    Ajoute les participants et les destinations imbriquées avec leurs activités.
    """

    participants = ParticipationSerializer(source="participations", many=True, read_only=True)
    destinations = DestinationDetailSerializer(many=True, read_only=True)

    class Meta(TripSerializer.Meta):
        fields = TripSerializer.Meta.fields + ("participants", "destinations")


class TripDuplicateSerializer(serializers.Serializer):
    """Sérialiseur pour la duplication personnalisée d'un voyage."""

    title = serializers.CharField(required=False, allow_blank=True, max_length=150)
    start_date = serializers.DateField(required=False)

    def validate_start_date(self, value):
        trip = self.context.get("trip")
        if trip:
            try:
                trip.end_date + (value - trip.start_date)
            except OverflowError:
                raise serializers.ValidationError("Cette date est trop éloignée.")
        return value
