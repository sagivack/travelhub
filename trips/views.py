"""
Vues API REST (ViewSets) pour les voyages, destinations et activités.
Conformes aux sections 8 et 9 de TRAVELHUB_SPEC.md.
"""

from decimal import Decimal
from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from trips.filters import ActivityFilter, DestinationFilter, TripFilter
from trips.models import Activity, Destination, Participation, Trip
from trips.permissions import CanEditTripContent, IsTripOwner, get_trip_role
from trips.serializers import (
    ActivitySerializer,
    DestinationSerializer,
    ParticipantAddSerializer,
    ParticipantUpdateSerializer,
    ParticipationSerializer,
    TripDetailSerializer,
    TripDuplicateSerializer,
    TripSerializer,
)
from trips.services import create_trip, duplicate_trip


from drf_yasg.utils import swagger_auto_schema

from integrations.clients.countries import get_country_info
from integrations.clients.open_meteo import geocode, get_weather_forecast
from integrations.exceptions import (
    CountryNotFoundError,
    ExternalServiceError,
    LocationNotFoundError,
)
from integrations.services import build_destination_details


class TripViewSet(viewsets.ModelViewSet):
    """
    Point d'accès complet pour la gestion des voyages (/api/trips/).
    - Filtrage strict à la source (get_queryset) : voyages où l'utilisateur est participant.
    - Permissions objet : IsTripOwner (modification réservée au propriétaire).
    """

    permission_classes = [permissions.IsAuthenticated, IsTripOwner]
    filterset_class = TripFilter
    search_fields = ["title", "description", "destinations__city"]
    ordering_fields = [
        "start_date",
        "end_date",
        "title",
        "created_at",
        "total_cost",
        "destination_count",
    ]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False) or not self.request.user.is_authenticated:
            return Trip.objects.none()

        # Sous-requête évitant les jointures démultiplicatrices pour les agrégations
        accessible_trip_ids = Participation.objects.filter(
            user=self.request.user
        ).values("trip_id")

        qs = (
            Trip.objects.filter(id__in=accessible_trip_ids)
            .annotate(
                destination_count=Count("destinations", distinct=True),
                activity_count=Count("destinations__activities", distinct=True),
                total_cost=Coalesce(
                    Sum("destinations__activities__cost"), Decimal("0.00")
                ),
            )
            .select_related("owner")
            .order_by("start_date", "id")
        )

        if self.action == "retrieve":
            qs = qs.prefetch_related(
                "participations__user",
                "destinations__activities",
            )
        return qs

    def get_serializer_class(self):
        if self.action == "retrieve":
            return TripDetailSerializer
        return TripSerializer

    def perform_create(self, serializer):
        # Appel transactionnel garantissant la création du voyage et de la participation owner
        trip = create_trip(owner=self.request.user, **serializer.validated_data)
        serializer.instance = trip

    @swagger_auto_schema(
        operation_description="Synthèse et agrégats du voyage (durée, budget total, répartition par catégorie, pays visités, participants et prochaine activité à venir).",
        responses={
            200: "Synthèse détaillée du voyage avec budget et statistiques",
            401: "Authentification requise",
            404: "Voyage introuvable ou accès non autorisé",
        },
    )
    @action(detail=True, methods=["get"], permission_classes=[permissions.IsAuthenticated])
    def summary(self, request, pk=None):
        """
        Agrégats et synthèse d'un voyage : totaux, répartition budgétaire par catégorie,
        pays visités, participants et prochaine activité à venir.
        """
        trip = self.get_object()

        # Coût par catégorie avec libellés français
        cost_by_category_qs = (
            Activity.objects.filter(destination__trip=trip)
            .values("category")
            .annotate(total=Sum("cost"), count=Count("id"))
            .order_by("-total")
        )
        category_dict = dict(Activity.Category.choices)
        cost_by_category = [
            {
                "category": item["category"],
                "label": category_dict.get(item["category"], item["category"]),
                "total": str(item["total"] or Decimal("0.00")),
                "count": item["count"],
            }
            for item in cost_by_category_qs
        ]

        # Liste distincte des pays des destinations
        countries = list(
            trip.destinations.order_by("country")
            .values_list("country", flat=True)
            .distinct()
        )

        # Liste des participants
        participants_data = [
            {
                "id": part.user.id,
                "username": part.user.username,
                "first_name": part.user.first_name,
                "last_name": part.user.last_name,
                "role": part.role,
                "role_display": part.get_role_display(),
            }
            for part in trip.participations.select_related("user")
        ]

        # Prochaine activité à venir (date >= aujourd'hui)
        today = timezone.now().date()
        next_act = (
            Activity.objects.filter(destination__trip=trip, date__gte=today)
            .order_by("date", "start_time")
            .first()
        )
        next_activity_data = None
        if next_act:
            next_activity_data = {
                "id": next_act.id,
                "name": next_act.name,
                "category": next_act.category,
                "date": next_act.date.isoformat(),
                "start_time": next_act.start_time.isoformat() if next_act.start_time else None,
                "destination_city": next_act.destination.city,
            }

        data = {
            "duration_days": trip.duration_days,
            "destination_count": trip.destinations.count(),
            "activity_count": Activity.objects.filter(destination__trip=trip).count(),
            "total_cost": str(
                Activity.objects.filter(destination__trip=trip).aggregate(
                    total=Coalesce(Sum("cost"), Decimal("0.00"))
                )["total"]
            ),
            "cost_by_category": cost_by_category,
            "countries": countries,
            "participants": participants_data,
            "next_activity": next_activity_data,
        }
        return Response(data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_description="Duplique un voyage, ses destinations et ses activités dans une transaction atomique. Décale toutes les dates si start_date est fournie.",
        request_body=TripDuplicateSerializer,
        responses={
            201: TripSerializer,
            400: "Erreur de validation des paramètres",
            401: "Authentification requise",
            404: "Voyage d'origine introuvable",
        },
    )
    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAuthenticated])
    def duplicate(self, request, pk=None):
        """
        Duplique un voyage, ses destinations et ses activités dans une transaction atomique.
        Nécessite d'être participant au voyage d'origine.
        """
        trip = self.get_object()
        serializer = TripDuplicateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        new_trip = duplicate_trip(
            trip=trip,
            new_owner=request.user,
            title=serializer.validated_data.get("title"),
            start_date=serializer.validated_data.get("start_date"),
        )
        output_serializer = TripSerializer(new_trip, context={"request": request})
        return Response(output_serializer.data, status=status.HTTP_201_CREATED)

    @swagger_auto_schema(
        method="get",
        operation_description="Consulte la liste des participants d'un voyage.",
        responses={
            200: ParticipationSerializer(many=True),
            401: "Authentification requise",
            404: "Voyage introuvable",
        },
    )
    @swagger_auto_schema(
        method="post",
        operation_description="Ajoute un participant au voyage (réservé au propriétaire 'owner').",
        request_body=ParticipantAddSerializer,
        responses={
            201: ParticipationSerializer,
            400: "Utilisateur inexistant ou déjà participant",
            403: "Action réservée au propriétaire",
            404: "Voyage introuvable",
        },
    )
    @action(detail=True, methods=["get", "post"], permission_classes=[permissions.IsAuthenticated])
    def participants(self, request, pk=None):
        """
        GET  : Liste des participants d'un voyage (accessible à tout participant).
        POST : Ajout d'un nouveau participant (réservé au propriétaire 'owner').
        """
        trip = self.get_object()

        if request.method == "GET":
            participations = trip.participations.select_related("user").all()
            serializer = ParticipationSerializer(participations, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        # POST : réservé au propriétaire du voyage
        if get_trip_role(request.user, trip) != Participation.Role.OWNER:
            raise PermissionDenied("Seul le propriétaire du voyage peut ajouter des participants.")

        serializer = ParticipantAddSerializer(data=request.data, context={"trip": trip})
        serializer.is_valid(raise_exception=True)

        participation = Participation.objects.create(
            trip=trip,
            user_id=serializer.validated_data["user_id"],
            role=serializer.validated_data["role"],
        )
        return Response(
            ParticipationSerializer(participation).data,
            status=status.HTTP_201_CREATED,
        )

    @swagger_auto_schema(
        method="patch",
        operation_description="Modifie le rôle d'un participant existant (editor <-> viewer, réservé au propriétaire).",
        request_body=ParticipantUpdateSerializer,
        responses={
            200: ParticipationSerializer,
            400: "Modification interdite sur le propriétaire",
            403: "Action réservée au propriétaire",
            404: "Participant introuvable",
        },
    )
    @swagger_auto_schema(
        method="delete",
        operation_description="Retire un participant du voyage (réservé au propriétaire).",
        responses={
            204: "Participant retiré avec succès",
            400: "Le propriétaire ne peut pas être retiré",
            403: "Action réservée au propriétaire",
            404: "Participant introuvable",
        },
    )
    @action(
        detail=True,
        methods=["patch", "delete"],
        url_path=r"participants/(?P<user_id>\d+)",
        permission_classes=[permissions.IsAuthenticated],
    )
    def participant_detail(self, request, pk=None, user_id=None):
        """
        PATCH  : Modifier le rôle d'un participant (réservé au propriétaire).
        DELETE : Retirer un participant du voyage (réservé au propriétaire).
        """
        trip = self.get_object()

        # Contrôle des droits : seul le propriétaire peut modifier ou retirer des participants
        if get_trip_role(request.user, trip) != Participation.Role.OWNER:
            raise PermissionDenied("Seul le propriétaire peut gérer les participants.")

        participation = trip.participations.filter(user_id=user_id).first()
        if not participation:
            return Response(
                {"detail": "Ce participant ne fait pas partie de ce voyage."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Le propriétaire ne peut être ni rétrogradé ni retiré
        if participation.role == Participation.Role.OWNER:
            return Response(
                {"detail": "Le propriétaire du voyage ne peut pas être modifié ni retiré."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if request.method == "DELETE":
            participation.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

        # PATCH : mise à jour du rôle
        serializer = ParticipantUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        participation.role = serializer.validated_data["role"]
        participation.save(update_fields=["role"])

        return Response(
            ParticipationSerializer(participation).data,
            status=status.HTTP_200_OK,
        )


class DestinationViewSet(viewsets.ModelViewSet):
    """
    Point d'accès pour les destinations (/api/destinations/).
    Accessible en lecture aux participants du voyage, en écriture aux propriétaires et éditeurs.
    """

    permission_classes = [permissions.IsAuthenticated, CanEditTripContent]
    serializer_class = DestinationSerializer
    filterset_class = DestinationFilter
    search_fields = ["city", "country", "notes"]
    ordering_fields = ["arrival_date", "departure_date", "city", "total_cost"]

    def create(self, request, *args, **kwargs):
        trip_id = request.data.get("trip")
        if trip_id:
            trip = Trip.objects.filter(id=trip_id).first()
            if trip and get_trip_role(request.user, trip) == Participation.Role.VIEWER:
                raise PermissionDenied("Les lecteurs ne peuvent pas ajouter de destination à ce voyage.")
        return super().create(request, *args, **kwargs)

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False) or not self.request.user.is_authenticated:
            return Destination.objects.none()

        accessible_trip_ids = Participation.objects.filter(
            user=self.request.user
        ).values("trip_id")
        return (
            Destination.objects.filter(trip_id__in=accessible_trip_ids)
            .select_related("trip")
            .annotate(
                activity_count=Count("activities", distinct=True),
                total_cost=Coalesce(
                    Sum("activities__cost"), Decimal("0.00")
                ),
            )
            .order_by("arrival_date", "id")
        )

    @swagger_auto_schema(
        operation_description="Retourne les données agrégées d'une destination : base interne, géolocalisation, météo (Open-Meteo) et pays (Countries GraphQL). Chaque service externe indique son propre statut.",
        responses={
            200: "Données agrégées complètes de la destination",
            401: "Authentification requise",
            404: "Destination introuvable",
        },
    )
    @action(detail=True, methods=["get"])
    def details(self, request, pk=None):
        """
        Agrégation complète pour la destination : données internes + géolocalisation + météo + pays.
        Toujours 200 si la destination est accessible ; chaque source externe indique son statut.
        """
        destination = self.get_object()
        data = build_destination_details(destination)
        return Response(data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_description="Retourne uniquement les prévisions météo Open-Meteo pour la destination sur la période du séjour.",
        responses={
            200: "Prévisions météo et conditions actuelles",
            401: "Authentification requise",
            404: "Ville introuvable par le service de géocodage",
            503: "Service Open-Meteo indisponible",
        },
    )
    @action(detail=True, methods=["get"])
    def weather(self, request, pk=None):
        """
        Prévisions météo seules (Open-Meteo).
        200 si succès, 404 si ville non localisée, 503 si service externe indisponible.
        """
        destination = self.get_object()
        if destination.latitude is None or destination.longitude is None:
            try:
                geo = geocode(
                    city=destination.city,
                    country=destination.country,
                    country_code=destination.country_code,
                )
                destination.latitude = geo["latitude"]
                destination.longitude = geo["longitude"]
                destination.country_code = geo["country_code"]
                destination.save(update_fields=["latitude", "longitude", "country_code"])
            except LocationNotFoundError as e:
                return Response({"detail": str(e)}, status=status.HTTP_404_NOT_FOUND)
            except ExternalServiceError as e:
                return Response({"detail": str(e)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        try:
            weather_data = get_weather_forecast(
                latitude=destination.latitude,
                longitude=destination.longitude,
                arrival_date=destination.arrival_date,
                departure_date=destination.departure_date,
            )
            return Response(weather_data, status=status.HTTP_200_OK)
        except ExternalServiceError as e:
            return Response({"detail": str(e)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    @swagger_auto_schema(
        operation_description="Retourne uniquement les informations culturelles et administratives du pays via Countries GraphQL.",
        responses={
            200: "Informations sur le pays",
            401: "Authentification requise",
            404: "Pays introuvable ou code de pays non identifié",
            503: "Service Countries GraphQL indisponible",
        },
    )
    @action(detail=True, methods=["get"])
    def country(self, request, pk=None):
        """
        Informations pays seules (Countries GraphQL).
        200 si succès, 404 si pays introuvable, 503 si service externe indisponible.
        """
        destination = self.get_object()
        if not destination.country_code:
            try:
                geo = geocode(
                    city=destination.city,
                    country=destination.country,
                    country_code=destination.country_code,
                )
                destination.latitude = geo["latitude"]
                destination.longitude = geo["longitude"]
                destination.country_code = geo["country_code"]
                destination.save(update_fields=["latitude", "longitude", "country_code"])
            except LocationNotFoundError:
                return Response(
                    {"detail": "Code de pays introuvable pour cette destination."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            except ExternalServiceError as e:
                return Response({"detail": str(e)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        if not destination.country_code:
            return Response(
                {"detail": "Code de pays introuvable pour cette destination."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            country_data = get_country_info(destination.country_code)
            return Response(country_data, status=status.HTTP_200_OK)
        except CountryNotFoundError as e:
            return Response({"detail": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except ExternalServiceError as e:
            return Response({"detail": str(e)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)


class ActivityViewSet(viewsets.ModelViewSet):
    """
    Point d'accès pour les activités (/api/activities/).
    Accessible en lecture aux participants du voyage, en écriture aux propriétaires et éditeurs.
    """

    permission_classes = [permissions.IsAuthenticated, CanEditTripContent]
    serializer_class = ActivitySerializer
    filterset_class = ActivityFilter
    search_fields = ["name", "description"]
    ordering_fields = ["date", "cost", "name"]

    def create(self, request, *args, **kwargs):
        dest_id = request.data.get("destination")
        if dest_id:
            dest = Destination.objects.filter(id=dest_id).select_related("trip").first()
            if dest and get_trip_role(request.user, dest.trip) == Participation.Role.VIEWER:
                raise PermissionDenied("Les lecteurs ne peuvent pas ajouter d'activité à ce voyage.")
        return super().create(request, *args, **kwargs)

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False) or not self.request.user.is_authenticated:
            return Activity.objects.none()

        accessible_trip_ids = Participation.objects.filter(
            user=self.request.user
        ).values("trip_id")
        return Activity.objects.filter(
            destination__trip_id__in=accessible_trip_ids
        ).select_related("destination", "destination__trip").order_by("date", "start_time", "id")
