"""
Schéma GraphQL complet pour le domaine des voyages, destinations, activités et intégrations.
Conforme aux sections 12.2, 12.3 et 12.4 de TRAVELHUB_SPEC.md.
"""

from decimal import Decimal
from django.db.models import Q
from django.utils import timezone
import graphene
from graphene_django import DjangoObjectType
from graphql import GraphQLError

import accounts.schema  # noqa: F401 (enregistre UserType dans Graphene)
from integrations.services import build_destination_details
from travelhub.graphql_views import login_required
from trips.models import Activity, Destination, Participation, Trip
from trips.permissions import get_trip_role
from trips.serializers import (
    ActivitySerializer,
    DestinationSerializer,
    ParticipantAddSerializer,
    TripDuplicateSerializer,
    TripSerializer,
)
from trips.services import create_trip, duplicate_trip


# ----------------------------------------------------------------------
# 1. Types génériques et erreurs
# ----------------------------------------------------------------------


class FieldError(graphene.ObjectType):
    """Représente une erreur de validation par champ."""

    field = graphene.String(required=True)
    messages = graphene.List(graphene.String, required=True)


def format_drf_errors(serializer_errors: dict) -> list[FieldError]:
    """Convertit le dictionnaire d'erreurs d'un serializer DRF en liste de FieldError GraphQL."""
    formatted = []
    for field, msgs in serializer_errors.items():
        if isinstance(msgs, list):
            formatted.append(
                FieldError(field=field, messages=[str(m) for m in msgs])
            )
        elif isinstance(msgs, dict):
            for subfield, submsgs in msgs.items():
                formatted.append(
                    FieldError(
                        field=f"{field}.{subfield}",
                        messages=[str(m) for m in submsgs],
                    )
                )
        else:
            formatted.append(FieldError(field=field, messages=[str(msgs)]))
    return formatted


# ----------------------------------------------------------------------
# 2. Types modèles Django (Trip, Participation, Destination, Activity)
# ----------------------------------------------------------------------


class ParticipationType(DjangoObjectType):
    """Type représentant la participation d'un utilisateur à un voyage."""

    class Meta:
        model = Participation
        fields = ("id", "user", "role", "joined_at")


class ActivityType(DjangoObjectType):
    """Type représentant une activité au sein d'une destination."""

    category_label = graphene.String()
    cost = graphene.Decimal()

    class Meta:
        model = Activity
        fields = (
            "id",
            "destination",
            "name",
            "description",
            "category",
            "date",
            "start_time",
            "cost",
            "created_at",
        )

    def resolve_category_label(self, info):
        return self.get_category_display()


class DestinationType(DjangoObjectType):
    """Type représentant une destination d'un voyage."""

    activities = graphene.List(ActivityType)
    total_cost = graphene.Decimal()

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
            "region",
            "timezone",
            "arrival_date",
            "departure_date",
            "notes",
            "created_at",
        )

    def resolve_activities(self, info):
        return self.activities.all()

    def resolve_total_cost(self, info):
        return sum((a.cost for a in self.activities.all()), Decimal("0.00"))


class TripType(DjangoObjectType):
    """Type complet représentant un voyage et ses relations imbriquées."""

    destinations = graphene.List(DestinationType)
    participations = graphene.List(ParticipationType)
    duration_days = graphene.Int()
    total_cost = graphene.Decimal()
    my_role = graphene.String()

    class Meta:
        model = Trip
        fields = (
            "id",
            "owner",
            "title",
            "description",
            "start_date",
            "end_date",
            "status",
            "image_url",
            "created_at",
            "updated_at",
        )

    def resolve_destinations(self, info):
        return self.destinations.all()

    def resolve_participations(self, info):
        return self.participations.all()

    def resolve_duration_days(self, info):
        return self.duration_days

    def resolve_total_cost(self, info):
        return sum(
            (a.cost for d in self.destinations.all() for a in d.activities.all()),
            Decimal("0.00"),
        )

    def resolve_my_role(self, info):
        user_id = info.context.user.id
        return next((p.role for p in self.participations.all() if p.user_id == user_id), None)


# ----------------------------------------------------------------------
# 3. Types pour l'agrégation externe (destinationDetails)
# ----------------------------------------------------------------------


class GeolocationDataType(graphene.ObjectType):
    latitude = graphene.Float()
    longitude = graphene.Float()
    region = graphene.String()
    timezone = graphene.String()


class GeolocationType(graphene.ObjectType):
    status = graphene.String(required=True)
    data = graphene.Field(GeolocationDataType)
    message = graphene.String()


class CurrentWeatherDataType(graphene.ObjectType):
    temperature = graphene.Float()
    apparent_temperature = graphene.Float()
    precipitation = graphene.Float()
    wind_speed = graphene.Float()
    weather_code = graphene.Int()
    description = graphene.String()


class DailyForecastItemType(graphene.ObjectType):
    date = graphene.String()
    temperature_min = graphene.Float()
    temperature_max = graphene.Float()
    precipitation_sum = graphene.Float()
    wind_speed_max = graphene.Float()
    weather_code = graphene.Int()
    description = graphene.String()


class WeatherUnitsType(graphene.ObjectType):
    temperature = graphene.String()
    precipitation = graphene.String()
    wind_speed = graphene.String()


class WeatherDataType(graphene.ObjectType):
    current = graphene.Field(CurrentWeatherDataType)
    forecast_available = graphene.Boolean()
    daily = graphene.List(DailyForecastItemType)
    units = graphene.Field(WeatherUnitsType)
    message = graphene.String()


class WeatherType(graphene.ObjectType):
    status = graphene.String(required=True)
    data = graphene.Field(WeatherDataType)
    message = graphene.String()


class CountryInfoDataType(graphene.ObjectType):
    code = graphene.String()
    name = graphene.String()
    native = graphene.String()
    capital = graphene.String()
    emoji = graphene.String()
    continent = graphene.String()
    currencies = graphene.List(graphene.String)
    languages = graphene.List(graphene.String)


class CountryInfoType(graphene.ObjectType):
    status = graphene.String(required=True)
    data = graphene.Field(CountryInfoDataType)
    message = graphene.String()


class CategoryBudgetType(graphene.ObjectType):
    category = graphene.String()
    label = graphene.String()
    total = graphene.String()
    count = graphene.Int()


class DestinationBudgetType(graphene.ObjectType):
    total_cost = graphene.String()
    by_category = graphene.List(CategoryBudgetType)


class DestinationParentTripType(graphene.ObjectType):
    id = graphene.ID()
    title = graphene.String()


class DestinationSimpleType(graphene.ObjectType):
    id = graphene.ID()
    city = graphene.String()
    country = graphene.String()
    country_code = graphene.String()
    arrival_date = graphene.String()
    departure_date = graphene.String()
    notes = graphene.String()
    trip = graphene.Field(DestinationParentTripType)


class DestinationActivityItemType(graphene.ObjectType):
    id = graphene.ID()
    name = graphene.String()
    description = graphene.String()
    category = graphene.String()
    category_label = graphene.String()
    date = graphene.String()
    start_time = graphene.String()
    cost = graphene.String()


class SourcesType(graphene.ObjectType):
    internal = graphene.String()
    geolocation = graphene.String()
    weather = graphene.String()
    country = graphene.String()


class DestinationDetailsType(graphene.ObjectType):
    destination = graphene.Field(DestinationSimpleType)
    activities = graphene.List(DestinationActivityItemType)
    budget = graphene.Field(DestinationBudgetType)
    geolocation = graphene.Field(GeolocationType)
    weather = graphene.Field(WeatherType)
    country = graphene.Field(CountryInfoType)
    sources = graphene.Field(SourcesType)
    generated_at = graphene.String()


# ----------------------------------------------------------------------
# 4. Inputs et Payloads pour les Mutations
# ----------------------------------------------------------------------


class DeletePayload(graphene.ObjectType):
    ok = graphene.Boolean(required=True)
    errors = graphene.List(FieldError)


class TripPayload(graphene.ObjectType):
    ok = graphene.Boolean(required=True)
    trip = graphene.Field(TripType)
    errors = graphene.List(FieldError)


class DestinationPayload(graphene.ObjectType):
    ok = graphene.Boolean(required=True)
    destination = graphene.Field(DestinationType)
    errors = graphene.List(FieldError)


class ActivityPayload(graphene.ObjectType):
    ok = graphene.Boolean(required=True)
    activity = graphene.Field(ActivityType)
    errors = graphene.List(FieldError)


class ParticipationPayload(graphene.ObjectType):
    ok = graphene.Boolean(required=True)
    participation = graphene.Field(ParticipationType)
    errors = graphene.List(FieldError)


class TripInput(graphene.InputObjectType):
    title = graphene.String(required=True)
    description = graphene.String()
    start_date = graphene.Date(required=True)
    end_date = graphene.Date(required=True)
    status = graphene.String()
    image_url = graphene.String()


class TripUpdateInput(graphene.InputObjectType):
    title = graphene.String()
    description = graphene.String()
    start_date = graphene.Date()
    end_date = graphene.Date()
    status = graphene.String()
    image_url = graphene.String()


class DestinationInput(graphene.InputObjectType):
    trip_id = graphene.ID(required=True)
    city = graphene.String(required=True)
    country = graphene.String(required=True)
    country_code = graphene.String()
    arrival_date = graphene.Date(required=True)
    departure_date = graphene.Date(required=True)
    notes = graphene.String()


class DestinationUpdateInput(graphene.InputObjectType):
    city = graphene.String()
    country = graphene.String()
    country_code = graphene.String()
    arrival_date = graphene.Date()
    departure_date = graphene.Date()
    notes = graphene.String()


class ActivityInput(graphene.InputObjectType):
    destination_id = graphene.ID(required=True)
    name = graphene.String(required=True)
    description = graphene.String()
    category = graphene.String(required=True)
    date = graphene.Date(required=True)
    start_time = graphene.Time()
    cost = graphene.Decimal()


class ActivityUpdateInput(graphene.InputObjectType):
    name = graphene.String()
    description = graphene.String()
    category = graphene.String()
    date = graphene.Date()
    start_time = graphene.Time()
    cost = graphene.Decimal()


# ----------------------------------------------------------------------
# 5. Définition des Mutations
# ----------------------------------------------------------------------


class CreateTrip(graphene.Mutation):
    """Création d'un voyage avec son propriétaire dans une transaction atomique."""

    class Arguments:
        input = TripInput(required=True)

    Output = TripPayload

    @login_required
    def mutate(self, info, input):
        serializer = TripSerializer(
            data=dict(input),
            context={"request": info.context},
        )
        if not serializer.is_valid():
            return TripPayload(ok=False, errors=format_drf_errors(serializer.errors))

        new_trip = create_trip(owner=info.context.user, **serializer.validated_data)
        return TripPayload(ok=True, trip=new_trip, errors=[])


class UpdateTrip(graphene.Mutation):
    """Mise à jour des informations d'un voyage (réservé au propriétaire)."""

    class Arguments:
        id = graphene.ID(required=True)
        input = TripUpdateInput(required=True)

    Output = TripPayload

    @login_required
    def mutate(self, info, id, input):
        accessible_ids = Participation.objects.filter(
            user=info.context.user
        ).values_list("trip_id", flat=True)
        trip = Trip.objects.filter(id=id, id__in=accessible_ids).first()
        if not trip:
            raise GraphQLError("Ressource introuvable.")

        if get_trip_role(info.context.user, trip) != Participation.Role.OWNER:
            raise GraphQLError("Accès refusé.")

        serializer = TripSerializer(
            trip,
            data=dict(input),
            partial=True,
            context={"request": info.context},
        )
        if not serializer.is_valid():
            return TripPayload(ok=False, errors=format_drf_errors(serializer.errors))

        updated_trip = serializer.save()
        return TripPayload(ok=True, trip=updated_trip, errors=[])


class DeleteTrip(graphene.Mutation):
    """Suppression d'un voyage (réservé au propriétaire)."""

    class Arguments:
        id = graphene.ID(required=True)

    Output = DeletePayload

    @login_required
    def mutate(self, info, id):
        accessible_ids = Participation.objects.filter(
            user=info.context.user
        ).values_list("trip_id", flat=True)
        trip = Trip.objects.filter(id=id, id__in=accessible_ids).first()
        if not trip:
            raise GraphQLError("Ressource introuvable.")

        if get_trip_role(info.context.user, trip) != Participation.Role.OWNER:
            raise GraphQLError("Accès refusé.")

        trip.delete()
        return DeletePayload(ok=True, errors=[])


class DuplicateTrip(graphene.Mutation):
    """Duplication transactionnelle d'un voyage accessible."""

    class Arguments:
        id = graphene.ID(required=True)
        title = graphene.String()
        start_date = graphene.Date()

    Output = TripPayload

    @login_required
    def mutate(self, info, id, title=None, start_date=None):
        accessible_ids = Participation.objects.filter(
            user=info.context.user
        ).values_list("trip_id", flat=True)
        trip = Trip.objects.filter(id=id, id__in=accessible_ids).first()
        if not trip:
            raise GraphQLError("Ressource introuvable.")

        data = {}
        if title is not None:
            data["title"] = title
        if start_date is not None:
            data["start_date"] = start_date

        serializer = TripDuplicateSerializer(data=data, context={"trip": trip})
        if not serializer.is_valid():
            return TripPayload(ok=False, errors=format_drf_errors(serializer.errors))

        new_trip = duplicate_trip(
            trip=trip,
            new_owner=info.context.user,
            title=serializer.validated_data.get("title"),
            start_date=serializer.validated_data.get("start_date"),
        )
        return TripPayload(ok=True, trip=new_trip, errors=[])


class CreateDestination(graphene.Mutation):
    """Ajout d'une destination à un voyage (propriétaire ou éditeur)."""

    class Arguments:
        input = DestinationInput(required=True)

    Output = DestinationPayload

    @login_required
    def mutate(self, info, input):
        data = dict(input)
        trip_id = data.pop("trip_id")
        data["trip"] = trip_id

        accessible_ids = Participation.objects.filter(
            user=info.context.user
        ).values_list("trip_id", flat=True)
        trip = Trip.objects.filter(id=trip_id, id__in=accessible_ids).first()
        if not trip:
            raise GraphQLError("Ressource introuvable.")

        if get_trip_role(info.context.user, trip) == Participation.Role.VIEWER:
            raise GraphQLError("Accès refusé.")

        serializer = DestinationSerializer(
            data=data,
            context={"request": info.context},
        )
        if not serializer.is_valid():
            return DestinationPayload(ok=False, errors=format_drf_errors(serializer.errors))

        dest = serializer.save()
        return DestinationPayload(ok=True, destination=dest, errors=[])


class UpdateDestination(graphene.Mutation):
    """Mise à jour d'une destination (propriétaire ou éditeur)."""

    class Arguments:
        id = graphene.ID(required=True)
        input = DestinationUpdateInput(required=True)

    Output = DestinationPayload

    @login_required
    def mutate(self, info, id, input):
        dest = Destination.objects.filter(
            id=id,
            trip__participations__user=info.context.user,
        ).select_related("trip").first()
        if not dest:
            raise GraphQLError("Ressource introuvable.")

        if get_trip_role(info.context.user, dest.trip) == Participation.Role.VIEWER:
            raise GraphQLError("Accès refusé.")

        serializer = DestinationSerializer(
            dest,
            data=dict(input),
            partial=True,
            context={"request": info.context},
        )
        if not serializer.is_valid():
            return DestinationPayload(ok=False, errors=format_drf_errors(serializer.errors))

        updated_dest = serializer.save()
        return DestinationPayload(ok=True, destination=updated_dest, errors=[])


class DeleteDestination(graphene.Mutation):
    """Suppression d'une destination (propriétaire ou éditeur)."""

    class Arguments:
        id = graphene.ID(required=True)

    Output = DeletePayload

    @login_required
    def mutate(self, info, id):
        dest = Destination.objects.filter(
            id=id,
            trip__participations__user=info.context.user,
        ).select_related("trip").first()
        if not dest:
            raise GraphQLError("Ressource introuvable.")

        if get_trip_role(info.context.user, dest.trip) == Participation.Role.VIEWER:
            raise GraphQLError("Accès refusé.")

        dest.delete()
        return DeletePayload(ok=True, errors=[])


class CreateActivity(graphene.Mutation):
    """Ajout d'une activité à une destination (propriétaire ou éditeur)."""

    class Arguments:
        input = ActivityInput(required=True)

    Output = ActivityPayload

    @login_required
    def mutate(self, info, input):
        data = dict(input)
        dest_id = data.pop("destination_id")
        data["destination"] = dest_id

        dest = Destination.objects.filter(
            id=dest_id,
            trip__participations__user=info.context.user,
        ).select_related("trip").first()
        if not dest:
            raise GraphQLError("Ressource introuvable.")

        if get_trip_role(info.context.user, dest.trip) == Participation.Role.VIEWER:
            raise GraphQLError("Accès refusé.")

        serializer = ActivitySerializer(
            data=data,
            context={"request": info.context},
        )
        if not serializer.is_valid():
            return ActivityPayload(ok=False, errors=format_drf_errors(serializer.errors))

        act = serializer.save()
        return ActivityPayload(ok=True, activity=act, errors=[])


class UpdateActivity(graphene.Mutation):
    """Mise à jour d'une activité (propriétaire ou éditeur)."""

    class Arguments:
        id = graphene.ID(required=True)
        input = ActivityUpdateInput(required=True)

    Output = ActivityPayload

    @login_required
    def mutate(self, info, id, input):
        act = Activity.objects.filter(
            id=id,
            destination__trip__participations__user=info.context.user,
        ).select_related("destination__trip").first()
        if not act:
            raise GraphQLError("Ressource introuvable.")

        if get_trip_role(info.context.user, act.destination.trip) == Participation.Role.VIEWER:
            raise GraphQLError("Accès refusé.")

        serializer = ActivitySerializer(
            act,
            data=dict(input),
            partial=True,
            context={"request": info.context},
        )
        if not serializer.is_valid():
            return ActivityPayload(ok=False, errors=format_drf_errors(serializer.errors))

        updated_act = serializer.save()
        return ActivityPayload(ok=True, activity=updated_act, errors=[])


class DeleteActivity(graphene.Mutation):
    """Suppression d'une activité (propriétaire ou éditeur)."""

    class Arguments:
        id = graphene.ID(required=True)

    Output = DeletePayload

    @login_required
    def mutate(self, info, id):
        act = Activity.objects.filter(
            id=id,
            destination__trip__participations__user=info.context.user,
        ).select_related("destination__trip").first()
        if not act:
            raise GraphQLError("Ressource introuvable.")

        if get_trip_role(info.context.user, act.destination.trip) == Participation.Role.VIEWER:
            raise GraphQLError("Accès refusé.")

        act.delete()
        return DeletePayload(ok=True, errors=[])


class AddParticipant(graphene.Mutation):
    """Ajout d'un participant à un voyage (réservé au propriétaire)."""

    class Arguments:
        trip_id = graphene.ID(required=True)
        user_id = graphene.ID(required=True)
        role = graphene.String(required=True)

    Output = ParticipationPayload

    @login_required
    def mutate(self, info, trip_id, user_id, role):
        accessible_ids = Participation.objects.filter(
            user=info.context.user
        ).values_list("trip_id", flat=True)
        trip = Trip.objects.filter(id=trip_id, id__in=accessible_ids).first()
        if not trip:
            raise GraphQLError("Ressource introuvable.")

        if get_trip_role(info.context.user, trip) != Participation.Role.OWNER:
            raise GraphQLError("Accès refusé.")

        serializer = ParticipantAddSerializer(
            data={"user_id": user_id, "role": role},
            context={"trip": trip},
        )
        if not serializer.is_valid():
            return ParticipationPayload(ok=False, errors=format_drf_errors(serializer.errors))

        part = Participation.objects.create(
            trip=trip,
            user_id=serializer.validated_data["user_id"],
            role=serializer.validated_data["role"],
        )
        return ParticipationPayload(ok=True, participation=part, errors=[])


class RemoveParticipant(graphene.Mutation):
    """Retrait d'un participant d'un voyage (réservé au propriétaire)."""

    class Arguments:
        trip_id = graphene.ID(required=True)
        user_id = graphene.ID(required=True)

    Output = DeletePayload

    @login_required
    def mutate(self, info, trip_id, user_id):
        accessible_ids = Participation.objects.filter(
            user=info.context.user
        ).values_list("trip_id", flat=True)
        trip = Trip.objects.filter(id=trip_id, id__in=accessible_ids).first()
        if not trip:
            raise GraphQLError("Ressource introuvable.")

        if get_trip_role(info.context.user, trip) != Participation.Role.OWNER:
            raise GraphQLError("Accès refusé.")

        part = trip.participations.filter(user_id=user_id).first()
        if not part:
            raise GraphQLError("Ressource introuvable.")

        if part.role == Participation.Role.OWNER:
            return DeletePayload(
                ok=False,
                errors=[
                    FieldError(
                        field="user_id",
                        messages=["Le propriétaire du voyage ne peut pas être retiré."],
                    )
                ],
            )

        part.delete()
        return DeletePayload(ok=True, errors=[])


class Mutation(graphene.ObjectType):
    """Mutations racine du domaine voyages et activités."""

    create_trip = CreateTrip.Field()
    update_trip = UpdateTrip.Field()
    delete_trip = DeleteTrip.Field()
    duplicate_trip = DuplicateTrip.Field()

    create_destination = CreateDestination.Field()
    update_destination = UpdateDestination.Field()
    delete_destination = DeleteDestination.Field()

    create_activity = CreateActivity.Field()
    update_activity = UpdateActivity.Field()
    delete_activity = DeleteActivity.Field()

    add_participant = AddParticipant.Field()
    remove_participant = RemoveParticipant.Field()


# ----------------------------------------------------------------------
# 6. Définition des Requêtes (Queries)
# ----------------------------------------------------------------------

ORDER_BY_WHITELIST = {
    "start_date",
    "-start_date",
    "end_date",
    "-end_date",
    "title",
    "-title",
    "created_at",
    "-created_at",
}


class Query(graphene.ObjectType):
    """Requêtes GraphQL pour la consultation des voyages, destinations et activités."""

    trips = graphene.List(
        TripType,
        status=graphene.String(),
        search=graphene.String(),
        upcoming=graphene.Boolean(),
        order_by=graphene.String(),
        description="Liste des voyages auxquels l'utilisateur participe.",
    )
    trip = graphene.Field(
        TripType,
        id=graphene.ID(required=True),
        description="Détail d'un voyage accessible.",
    )
    destinations = graphene.List(
        DestinationType,
        trip_id=graphene.ID(),
        country=graphene.String(),
        description="Liste des destinations des voyages accessibles.",
    )
    destination = graphene.Field(
        DestinationType,
        id=graphene.ID(required=True),
        description="Détail d'une destination accessible.",
    )
    activities = graphene.List(
        ActivityType,
        destination_id=graphene.ID(),
        trip_id=graphene.ID(),
        category=graphene.String(),
        description="Liste des activités des voyages accessibles.",
    )
    destination_details = graphene.Field(
        DestinationDetailsType,
        id=graphene.ID(required=True),
        description="Données enrichies agrégées pour une destination (PostgreSQL + Open-Meteo + Countries).",
    )

    @login_required
    def resolve_trips(self, info, status=None, search=None, upcoming=None, order_by=None):
        accessible_ids = Participation.objects.filter(
            user=info.context.user
        ).values_list("trip_id", flat=True)
        qs = Trip.objects.filter(id__in=accessible_ids).distinct()

        if status:
            qs = qs.filter(status=status)
        if search:
            clean_search = search.strip()
            qs = qs.filter(
                Q(title__icontains=clean_search)
                | Q(description__icontains=clean_search)
                | Q(destinations__city__icontains=clean_search)
            ).distinct()
        if upcoming:
            qs = qs.filter(start_date__gte=timezone.localdate())

        if order_by:
            if order_by not in ORDER_BY_WHITELIST:
                raise GraphQLError("Critère de tri non valide.")
            qs = qs.order_by(order_by, "id")
        else:
            qs = qs.order_by("-start_date", "id")

        # Préchargement des relations : nombre de requêtes SQL constant (pas de N+1)
        return qs.select_related("owner").prefetch_related(
            "participations__user", "destinations__activities"
        )

    @login_required
    def resolve_trip(self, info, id):
        accessible_ids = Participation.objects.filter(
            user=info.context.user
        ).values_list("trip_id", flat=True)
        trip = Trip.objects.filter(id=id, id__in=accessible_ids).first()
        if not trip:
            raise GraphQLError("Ressource introuvable.")
        return trip

    @login_required
    def resolve_destinations(self, info, trip_id=None, country=None):
        accessible_ids = Participation.objects.filter(
            user=info.context.user
        ).values_list("trip_id", flat=True)
        qs = Destination.objects.filter(trip_id__in=accessible_ids)

        if trip_id:
            qs = qs.filter(trip_id=trip_id)
        if country:
            qs = qs.filter(country__icontains=country.strip())

        return qs.order_by("arrival_date", "id")

    @login_required
    def resolve_destination(self, info, id):
        accessible_ids = Participation.objects.filter(
            user=info.context.user
        ).values_list("trip_id", flat=True)
        dest = Destination.objects.filter(id=id, trip_id__in=accessible_ids).first()
        if not dest:
            raise GraphQLError("Ressource introuvable.")
        return dest

    @login_required
    def resolve_activities(self, info, destination_id=None, trip_id=None, category=None):
        accessible_ids = Participation.objects.filter(
            user=info.context.user
        ).values_list("trip_id", flat=True)
        qs = Activity.objects.filter(destination__trip_id__in=accessible_ids)

        if destination_id:
            qs = qs.filter(destination_id=destination_id)
        if trip_id:
            qs = qs.filter(destination__trip_id=trip_id)
        if category:
            qs = qs.filter(category=category)

        return qs.order_by("date", "start_time", "id")

    @login_required
    def resolve_destination_details(self, info, id):
        accessible_ids = Participation.objects.filter(
            user=info.context.user
        ).values_list("trip_id", flat=True)
        dest = Destination.objects.filter(id=id, trip_id__in=accessible_ids).first()
        if not dest:
            raise GraphQLError("Ressource introuvable.")

        # Réutilisation directe du service d'agrégation de la section 11
        return build_destination_details(dest)
