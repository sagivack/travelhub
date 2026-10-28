"""
Tests unitaires des transactions atomiques et vérification du rollback en cas d'erreur.
Conformes aux sections 9.5 et 15 de TRAVELHUB_SPEC.md.
"""

from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.db import DatabaseError
from django.test import TestCase

from trips.models import Activity, Destination, Participation, Trip
from trips.services import create_trip, duplicate_trip

User = get_user_model()


class TransactionRollbackTests(TestCase):
    """Vérifie l'atomicité et le rollback effectif des opérations de services.py."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="alice_tx",
            email="alice_tx@travelhub.com",
            password="Password123!",
        )
        self.bob = User.objects.create_user(
            username="bob_tx",
            email="bob_tx@travelhub.com",
            password="Password123!",
        )
        today = date.today()
        self.trip = Trip.objects.create(
            owner=self.user,
            title="Voyage Initial",
            start_date=today,
            end_date=today + timedelta(days=7),
        )
        Participation.objects.create(trip=self.trip, user=self.user, role=Participation.Role.OWNER)
        self.dest = Destination.objects.create(
            trip=self.trip,
            city="Lyon",
            country="France",
            arrival_date=today,
            departure_date=today + timedelta(days=4),
        )
        self.act = Activity.objects.create(
            destination=self.dest,
            name="Visite Vieux Lyon",
            date=today + timedelta(days=1),
            cost=Decimal("12.00"),
        )

    def test_create_trip_rollback_on_participation_error(self):
        """Vérifie que create_trip effectue un rollback complet si la création de participation échoue."""
        initial_trip_count = Trip.objects.count()
        initial_part_count = Participation.objects.count()

        today = date.today()
        # Simuler un échec lors de la création de la participation
        with patch.object(Participation.objects, "create", side_effect=DatabaseError("Erreur simulée sur Participation")):
            with self.assertRaises(DatabaseError):
                create_trip(
                    owner=self.user,
                    title="Voyage Annulé",
                    start_date=today,
                    end_date=today + timedelta(days=3),
                )

        # Vérifier qu'aucun enregistrement n'a été conservé
        self.assertEqual(Trip.objects.count(), initial_trip_count)
        self.assertEqual(Participation.objects.count(), initial_part_count)

    def test_duplicate_trip_rollback_on_activity_error(self):
        """
        Vérifie que duplicate_trip annule l'intégralité de l'opération (Trip, Destination, Activity)
        si une exception survient pendant la copie des activités.
        """
        initial_trip_count = Trip.objects.count()
        initial_dest_count = Destination.objects.count()
        initial_act_count = Activity.objects.count()
        initial_part_count = Participation.objects.count()

        # Simuler une exception lors de la copie des activités
        with patch.object(Activity.objects, "create", side_effect=RuntimeError("Erreur simulée lors de la copie de l'activité")):
            with self.assertRaises(RuntimeError):
                duplicate_trip(
                    trip=self.trip,
                    new_owner=self.bob,
                    title="Tentative Duplication",
                )

        # Vérifier que le nombre total d'objets en base est strictement inchangé
        self.assertEqual(Trip.objects.count(), initial_trip_count)
        self.assertEqual(Destination.objects.count(), initial_dest_count)
        self.assertEqual(Activity.objects.count(), initial_act_count)
        self.assertEqual(Participation.objects.count(), initial_part_count)
