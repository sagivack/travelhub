"""
Tests unitaires des modèles et des contraintes d'intégrité de l'application trips.
Couvre les règles de validation V1 à V10 et les contraintes PostgreSQL (CheckConstraint, UniqueConstraint).
"""

from datetime import date, timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from trips.models import Activity, Destination, Participation, Trip

User = get_user_model()


class TripModelTests(TestCase):
    """Tests du modèle Trip et de ses contraintes."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="alice",
            email="alice@example.com",
            password="Password123!",
        )

    def test_trip_creation_valid(self):
        """Vérifie la création réussie d'un voyage valide."""
        today = date.today()
        trip = Trip(
            owner=self.user,
            title="Voyage en Italie",
            start_date=today,
            end_date=today + timedelta(days=7),
            status=Trip.Status.PLANNED,
        )
        trip.full_clean()
        trip.save()

        self.assertEqual(trip.duration_days, 8)
        self.assertEqual(str(trip), "Voyage en Italie")

    def test_trip_title_cannot_be_blank_or_whitespace(self):
        """Règle V1 : Le titre d'un voyage ne peut pas être vide ou composé d'espaces."""
        today = date.today()
        trip = Trip(
            owner=self.user,
            title="   ",
            start_date=today,
            end_date=today + timedelta(days=5),
        )
        with self.assertRaises(ValidationError) as ctx:
            trip.full_clean()
        self.assertIn("title", ctx.exception.message_dict)

    def test_trip_end_date_before_start_date_validation_error(self):
        """Règle V2 : La validation clean() rejette end_date < start_date."""
        today = date.today()
        trip = Trip(
            owner=self.user,
            title="Voyage temporel",
            start_date=today,
            end_date=today - timedelta(days=1),
        )
        with self.assertRaises(ValidationError) as ctx:
            trip.full_clean()
        self.assertIn("end_date", ctx.exception.message_dict)

    def test_trip_end_date_before_start_date_integrity_error(self):
        """Contrainte BD : CheckConstraint rejette end_date < start_date."""
        today = date.today()
        trip = Trip(
            owner=self.user,
            title="Voyage temporel direct save",
            start_date=today,
            end_date=today - timedelta(days=1),
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                trip.save()

    def test_trip_date_reduction_excluding_destination(self):
        """Règle V8 : Réduire les dates d'un voyage excluant une destination existante doit échouer."""
        today = date.today()
        trip = Trip.objects.create(
            owner=self.user,
            title="Grand Tour",
            start_date=today,
            end_date=today + timedelta(days=15),
        )
        Destination.objects.create(
            trip=trip,
            city="Rome",
            country="Italie",
            arrival_date=today + timedelta(days=10),
            departure_date=today + timedelta(days=14),
        )

        # Réduction de la date de fin à J+8 (excluant Rome)
        trip.end_date = today + timedelta(days=8)
        with self.assertRaises(ValidationError) as ctx:
            trip.full_clean()
        self.assertIn(NON_FIELD_ERRORS, ctx.exception.message_dict)


class ParticipationModelTests(TestCase):
    """Tests des contraintes de la table de liaison Participation."""

    def setUp(self):
        self.owner = User.objects.create_user(
            username="owner_user",
            email="owner@example.com",
            password="Password123!",
        )
        self.guest = User.objects.create_user(
            username="guest_user",
            email="guest@example.com",
            password="Password123!",
        )
        today = date.today()
        self.trip = Trip.objects.create(
            owner=self.owner,
            title="Voyage entre amis",
            start_date=today,
            end_date=today + timedelta(days=10),
        )

    def test_unique_participation_constraint(self):
        """Un utilisateur ne peut participer qu'une seule fois à un même voyage."""
        Participation.objects.create(
            trip=self.trip,
            user=self.guest,
            role=Participation.Role.VIEWER,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Participation.objects.create(
                    trip=self.trip,
                    user=self.guest,
                    role=Participation.Role.EDITOR,
                )

    def test_one_owner_per_trip_constraint(self):
        """Un voyage ne peut avoir qu'une seule participation avec le rôle owner."""
        Participation.objects.create(
            trip=self.trip,
            user=self.owner,
            role=Participation.Role.OWNER,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Participation.objects.create(
                    trip=self.trip,
                    user=self.guest,
                    role=Participation.Role.OWNER,
                )


class DestinationModelTests(TestCase):
    """Tests des règles et contraintes du modèle Destination."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="bob",
            email="bob@example.com",
            password="Password123!",
        )
        self.today = date.today()
        self.trip = Trip.objects.create(
            owner=self.user,
            title="Séjour France",
            start_date=self.today,
            end_date=self.today + timedelta(days=10),
        )

    def test_destination_valid(self):
        """Création valide d'une destination."""
        dest = Destination(
            trip=self.trip,
            city="Paris",
            country="France",
            arrival_date=self.today + timedelta(days=1),
            departure_date=self.today + timedelta(days=5),
        )
        dest.full_clean()
        dest.save()
        self.assertEqual(str(dest), "Paris, France")

    def test_destination_city_country_blank(self):
        """Règle V1 : city et country non vides après strip()."""
        dest = Destination(
            trip=self.trip,
            city="  ",
            country="",
            arrival_date=self.today,
            departure_date=self.today + timedelta(days=2),
        )
        with self.assertRaises(ValidationError) as ctx:
            dest.full_clean()
        self.assertIn("city", ctx.exception.message_dict)
        self.assertIn("country", ctx.exception.message_dict)

    def test_destination_departure_before_arrival_validation_and_integrity(self):
        """Règle V3 : departure_date >= arrival_date vérifié par clean() et BD."""
        dest = Destination(
            trip=self.trip,
            city="Lyon",
            country="France",
            arrival_date=self.today + timedelta(days=3),
            departure_date=self.today + timedelta(days=1),
        )
        with self.assertRaises(ValidationError) as ctx:
            dest.full_clean()
        self.assertIn("departure_date", ctx.exception.message_dict)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                dest.save()

    def test_destination_dates_outside_trip(self):
        """Règle V4 : Les dates de destination doivent être dans celles du voyage."""
        dest = Destination(
            trip=self.trip,
            city="Marseille",
            country="France",
            arrival_date=self.today - timedelta(days=1),
            departure_date=self.today + timedelta(days=3),
        )
        with self.assertRaises(ValidationError) as ctx:
            dest.full_clean()
        self.assertIn("arrival_date", ctx.exception.message_dict)

    def test_destination_overlap_prevention(self):
        """Règle V5 : Deux destinations ne doivent pas se chevaucher (jour charnière permis)."""
        Destination.objects.create(
            trip=self.trip,
            city="Paris",
            country="France",
            arrival_date=self.today + timedelta(days=1),
            departure_date=self.today + timedelta(days=4),
        )

        # Jour charnière (arrivée à J+4, jour de départ de Paris) : permis !
        dest_transition = Destination(
            trip=self.trip,
            city="Bordeaux",
            country="France",
            arrival_date=self.today + timedelta(days=4),
            departure_date=self.today + timedelta(days=7),
        )
        dest_transition.full_clean()
        dest_transition.save()

        # Chevauchement avec Paris (du J+2 au J+5) : rejeté !
        dest_overlap = Destination(
            trip=self.trip,
            city="Nantes",
            country="France",
            arrival_date=self.today + timedelta(days=2),
            departure_date=self.today + timedelta(days=5),
        )
        with self.assertRaises(ValidationError) as ctx:
            dest_overlap.full_clean()
        self.assertIn("arrival_date", ctx.exception.message_dict)


class ActivityModelTests(TestCase):
    """Tests du modèle Activity et de ses validations."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="charlie",
            email="charlie@example.com",
            password="Password123!",
        )
        self.today = date.today()
        self.trip = Trip.objects.create(
            owner=self.user,
            title="Séjour Culture",
            start_date=self.today,
            end_date=self.today + timedelta(days=10),
        )
        self.dest = Destination.objects.create(
            trip=self.trip,
            city="Rome",
            country="Italie",
            arrival_date=self.today + timedelta(days=2),
            departure_date=self.today + timedelta(days=6),
        )

    def test_activity_valid(self):
        """Création valide d'une activité."""
        act = Activity(
            destination=self.dest,
            name="Visite du Colisée",
            category=Activity.Category.CULTURE,
            date=self.today + timedelta(days=3),
            cost=Decimal("25.50"),
        )
        act.full_clean()
        act.save()
        self.assertEqual(str(act), "Visite du Colisée (Culture)")

    def test_activity_date_outside_destination(self):
        """Règle V6 : Date d'activité hors du séjour de sa destination."""
        act = Activity(
            destination=self.dest,
            name="Activité précoce",
            category=Activity.Category.OTHER,
            date=self.today + timedelta(days=1),  # destination commence à J+2
            cost=Decimal("10.00"),
        )
        with self.assertRaises(ValidationError) as ctx:
            act.full_clean()
        self.assertIn("date", ctx.exception.message_dict)

    def test_activity_negative_cost_validation_and_integrity(self):
        """Règle V7 : Le coût ne peut pas être négatif (clean et CheckConstraint)."""
        act = Activity(
            destination=self.dest,
            name="Activité remboursée",
            category=Activity.Category.LEISURE,
            date=self.today + timedelta(days=3),
            cost=Decimal("-15.00"),
        )
        with self.assertRaises(ValidationError) as ctx:
            act.full_clean()
        self.assertIn("cost", ctx.exception.message_dict)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                act.save()

    def test_destination_date_reduction_excluding_activity(self):
        """Règle V9 : Réduire les dates de la destination excluant une activité doit échouer."""
        Activity.objects.create(
            destination=self.dest,
            name="Visite des Musées du Vatican",
            date=self.today + timedelta(days=5),
            cost=Decimal("30.00"),
        )

        # Réduction de la date de départ de la destination à J+4 (excluant l'activité à J+5)
        self.dest.departure_date = self.today + timedelta(days=4)
        with self.assertRaises(ValidationError) as ctx:
            self.dest.full_clean()
        self.assertIn(NON_FIELD_ERRORS, ctx.exception.message_dict)
