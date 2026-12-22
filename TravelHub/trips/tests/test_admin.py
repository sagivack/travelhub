"""
Tests automatisés pour l'interface Django Admin de TravelHub.
Conformes à la section 13 et Phase 2 de TRAVELHUB_SPEC.md.
"""

from datetime import date, timedelta
from decimal import Decimal
from django.contrib.admin.sites import site
from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase

from accounts.admin import UserAdmin
from trips.admin import (
    ActivityAdmin,
    DestinationAdmin,
    ParticipationAdmin,
    TripAdmin,
)
from trips.models import Activity, Destination, Participation, Trip

User = get_user_model()


class TravelHubAdminTests(TestCase):
    """Tests des configurations et actions personnalisées de l'administration."""

    def setUp(self):
        self.factory = RequestFactory()
        self.superuser = User.objects.create_superuser(
            username="admin_user",
            email="admin@travelhub.com",
            password="AdminPassword123!",
        )
        self.regular_user = User.objects.create_user(
            username="traveler",
            email="traveler@travelhub.com",
            password="UserPassword123!",
        )
        today = date.today()
        self.trip = Trip.objects.create(
            owner=self.regular_user,
            title="Voyage en Espagne",
            start_date=today,
            end_date=today + timedelta(days=7),
            status=Trip.Status.PLANNED,
        )
        self.dest1 = Destination.objects.create(
            trip=self.trip,
            city="Madrid",
            country="Espagne",
            arrival_date=today,
            departure_date=today + timedelta(days=3),
        )
        self.dest2 = Destination.objects.create(
            trip=self.trip,
            city="Barcelone",
            country="Espagne",
            arrival_date=today + timedelta(days=3),
            departure_date=today + timedelta(days=7),
        )

    def test_admin_site_custom_headers(self):
        """Vérifie la personnalisation des en-têtes de l'administration."""
        self.assertEqual(site.site_header, "Administration TravelHub")
        self.assertEqual(site.site_title, "TravelHub Admin")
        self.assertEqual(site.index_title, "Gestion de la plateforme TravelHub")

    def test_trip_admin_destination_count_annotation(self):
        """Vérifie que TripAdmin annote et affiche correctement le nombre de destinations."""
        trip_admin = TripAdmin(Trip, site)
        request = self.factory.get("/admin/trips/trip/")
        request.user = self.superuser

        qs = trip_admin.get_queryset(request)
        annotated_trip = qs.get(pk=self.trip.pk)
        self.assertEqual(annotated_trip.destination_count, 2)
        self.assertEqual(trip_admin.destination_count(annotated_trip), 2)

    def test_trip_admin_mark_as_completed_action(self):
        """Vérifie l'action 'mark_as_completed' de TripAdmin."""
        from unittest.mock import MagicMock

        trip_admin = TripAdmin(Trip, site)
        request = self.factory.get("/admin/trips/trip/")
        request.user = self.superuser
        request._messages = MagicMock()

        queryset = Trip.objects.filter(pk=self.trip.pk)
        trip_admin.mark_as_completed(request, queryset)

        self.trip.refresh_from_db()
        self.assertEqual(self.trip.status, Trip.Status.COMPLETED)
        request._messages.add.assert_called()

    def test_destination_admin_readonly_fields(self):
        """Vérifie que les champs géographiques sont en lecture seule dans DestinationAdmin."""
        dest_admin = DestinationAdmin(Destination, site)
        self.assertIn("latitude", dest_admin.readonly_fields)
        self.assertIn("longitude", dest_admin.readonly_fields)
        self.assertIn("country_code", dest_admin.readonly_fields)

    def test_activity_admin_list_editable(self):
        """Vérifie que le champ 'cost' est éditable en liste dans ActivityAdmin."""
        act_admin = ActivityAdmin(Activity, site)
        self.assertIn("cost", act_admin.list_editable)

    def test_all_models_registered_in_admin(self):
        """Vérifie que les 5 modèles imposés sont tous enregistrés dans l'administration."""
        self.assertIn(User, site._registry)
        self.assertIn(Trip, site._registry)
        self.assertIn(Destination, site._registry)
        self.assertIn(Activity, site._registry)
        self.assertIn(Participation, site._registry)
