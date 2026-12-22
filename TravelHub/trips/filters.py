"""
Filtres déclaratifs django-filter pour trips, destinations et activités.
Conformes aux sections 9.2, 9.3 et 9.4 de TRAVELHUB_SPEC.md.
"""

from django.utils import timezone
import django_filters

from trips.models import Activity, Destination, Participation, Trip


class TripFilter(django_filters.FilterSet):
    """
    Filtres pour l'API des voyages (/api/trips/).
    Prend en charge les filtres multi-valeurs de statut, les plages de dates,
    la recherche par pays visité, le rôle utilisateur et les voyages à venir.
    """

    status = django_filters.MultipleChoiceFilter(choices=Trip.Status.choices)
    start_after = django_filters.DateFilter(field_name="start_date", lookup_expr="gte")
    start_before = django_filters.DateFilter(field_name="start_date", lookup_expr="lte")
    end_after = django_filters.DateFilter(field_name="end_date", lookup_expr="gte")
    end_before = django_filters.DateFilter(field_name="end_date", lookup_expr="lte")
    country = django_filters.CharFilter(method="filter_country")
    role = django_filters.ChoiceFilter(
        choices=Participation.Role.choices,
        method="filter_by_role",
    )
    upcoming = django_filters.BooleanFilter(method="filter_upcoming")

    class Meta:
        model = Trip
        fields = [
            "status",
            "start_after",
            "start_before",
            "end_after",
            "end_before",
            "country",
            "role",
            "upcoming",
        ]

    def filter_country(self, queryset, name, value):
        """
        Filtre par pays visité avec une sous-requête : une jointure multiplierait
        les lignes et fausserait le total_cost annoté.
        """
        trip_ids = Destination.objects.filter(country__icontains=value).values("trip_id")
        return queryset.filter(id__in=trip_ids)

    def filter_by_role(self, queryset, name, value):
        """Filtre les voyages selon le rôle de l'utilisateur connecté."""
        user = getattr(self.request, "user", None)
        if user and user.is_authenticated and value:
            return queryset.filter(
                participations__user=user,
                participations__role=value,
            )
        return queryset

    def filter_upcoming(self, queryset, name, value):
        """Filtre les voyages dont la date de début est aujourd'hui ou dans le futur."""
        if value:
            today = timezone.localdate()
            return queryset.filter(start_date__gte=today)
        return queryset


class DestinationFilter(django_filters.FilterSet):
    """
    Filtres pour l'API des destinations (/api/destinations/).
    """

    trip = django_filters.NumberFilter(field_name="trip_id")
    country = django_filters.CharFilter(field_name="country", lookup_expr="icontains")
    city = django_filters.CharFilter(field_name="city", lookup_expr="icontains")
    arrival_after = django_filters.DateFilter(field_name="arrival_date", lookup_expr="gte")
    arrival_before = django_filters.DateFilter(field_name="arrival_date", lookup_expr="lte")

    class Meta:
        model = Destination
        fields = ["trip", "country", "city", "arrival_after", "arrival_before"]


class ActivityFilter(django_filters.FilterSet):
    """
    Filtres pour l'API des activités (/api/activities/).
    """

    destination = django_filters.NumberFilter(field_name="destination_id")
    trip = django_filters.NumberFilter(field_name="destination__trip_id")
    category = django_filters.MultipleChoiceFilter(choices=Activity.Category.choices)
    date_after = django_filters.DateFilter(field_name="date", lookup_expr="gte")
    date_before = django_filters.DateFilter(field_name="date", lookup_expr="lte")
    min_cost = django_filters.NumberFilter(field_name="cost", lookup_expr="gte")
    max_cost = django_filters.NumberFilter(field_name="cost", lookup_expr="lte")

    class Meta:
        model = Activity
        fields = [
            "destination",
            "trip",
            "category",
            "date_after",
            "date_before",
            "min_cost",
            "max_cost",
        ]
