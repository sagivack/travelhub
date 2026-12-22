"""
Commande de gestion Django pour alimenter la base de données avec des données de démonstration.
Conforme à la section 17 de TRAVELHUB_SPEC.md.
"""

from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from trips.models import Activity, Destination, Participation, Trip

User = get_user_model()

DEMO_USERNAMES = ["alice", "bob", "charlie"]
DEMO_PASSWORD = "Demo12345!"
DEMO_TRIP_TITLES = ["Escapade en Europe", "Japon 2027", "Fin de semaine à Québec"]


class Command(BaseCommand):
    help = "Initialise ou réinitialise les données de démonstration (utilisateurs, voyages, destinations, activités)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Supprime au préalable les données de démonstration existantes.",
        )
        parser.add_argument(
            "--si-absent",
            action="store_true",
            help="Ne fait rien si les voyages de démonstration existent déjà (déploiement).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        reset = options.get("reset", False)

        if options.get("si_absent") and Trip.objects.filter(title__in=DEMO_TRIP_TITLES).exists():
            self.stdout.write("Données de démonstration déjà présentes.")
            return

        if reset:
            self.stdout.write(self.style.WARNING("Suppression des données de démonstration existantes..."))
            Trip.objects.filter(title__in=DEMO_TRIP_TITLES).delete()
            User.objects.filter(username__in=DEMO_USERNAMES).delete()
            self.stdout.write(self.style.SUCCESS("Nettoyage préalable terminé avec succès."))

        self.stdout.write("Création des utilisateurs de démonstration (mot de passe : Demo12345!)...")
        alice, _ = User.objects.get_or_create(
            username="alice",
            defaults={
                "email": "alice@travelhub.local",
                "first_name": "Alice",
                "last_name": "Lemoine",
            },
        )
        alice.set_password(DEMO_PASSWORD)
        alice.save()

        bob, _ = User.objects.get_or_create(
            username="bob",
            defaults={
                "email": "bob@travelhub.local",
                "first_name": "Bob",
                "last_name": "Tremblay",
            },
        )
        bob.set_password(DEMO_PASSWORD)
        bob.save()

        charlie, _ = User.objects.get_or_create(
            username="charlie",
            defaults={
                "email": "charlie@travelhub.local",
                "first_name": "Charlie",
                "last_name": "Bouchard",
            },
        )
        charlie.set_password(DEMO_PASSWORD)
        charlie.save()

        today = timezone.localdate()

        # -------------------------------------------------------------
        # 1. Voyage : Escapade en Europe (Alice = owner, Bob = editor, Charlie = viewer)
        # -------------------------------------------------------------
        self.stdout.write("Création du voyage « Escapade en Europe » (J+3 à J+12)...")
        trip_europe = Trip.objects.create(
            owner=alice,
            title="Escapade en Europe",
            description="Voyage culturel et gastronomique à travers Paris et Rome.",
            start_date=today + timedelta(days=3),
            end_date=today + timedelta(days=12),
            status=Trip.Status.CONFIRMED,
        )
        Participation.objects.create(trip=trip_europe, user=alice, role=Participation.Role.OWNER)
        Participation.objects.create(trip=trip_europe, user=bob, role=Participation.Role.EDITOR)
        Participation.objects.create(trip=trip_europe, user=charlie, role=Participation.Role.VIEWER)

        # Destination 1.1 : Paris (France)
        dest_paris = Destination.objects.create(
            trip=trip_europe,
            city="Paris",
            country="France",
            country_code="FR",
            latitude=Decimal("48.8534"),
            longitude=Decimal("2.3488"),
            arrival_date=today + timedelta(days=3),
            departure_date=today + timedelta(days=7),
            notes="Hôtel réservé dans le Marais.",
        )
        Activity.objects.create(
            destination=dest_paris,
            name="Visite du Musée du Louvre",
            description="Découverte des chefs-d'œuvre et de la Joconde.",
            category=Activity.Category.CULTURE,
            date=today + timedelta(days=4),
            cost=Decimal("22.00"),
        )
        Activity.objects.create(
            destination=dest_paris,
            name="Croisière sur la Seine",
            description="Balade panoramique en bateau-mouche au coucher du soleil.",
            category=Activity.Category.LEISURE,
            date=today + timedelta(days=5),
            cost=Decimal("35.00"),
        )
        Activity.objects.create(
            destination=dest_paris,
            name="Dîner au Marais",
            description="Repas bistronomique dans un restaurant typique.",
            category=Activity.Category.FOOD,
            date=today + timedelta(days=6),
            cost=Decimal("60.00"),
        )

        # Destination 1.2 : Rome (Italie)
        dest_rome = Destination.objects.create(
            trip=trip_europe,
            city="Rome",
            country="Italie",
            country_code="IT",
            latitude=Decimal("41.9028"),
            longitude=Decimal("12.4964"),
            arrival_date=today + timedelta(days=7),
            departure_date=today + timedelta(days=12),
            notes="Vol Paris-Rome le matin du J+7.",
        )
        Activity.objects.create(
            destination=dest_rome,
            name="Visite guidée du Colisée",
            description="Exploration de l'amphithéâtre Flavien et du Forum Romain.",
            category=Activity.Category.CULTURE,
            date=today + timedelta(days=8),
            cost=Decimal("25.00"),
        )
        Activity.objects.create(
            destination=dest_rome,
            name="Musées du Vatican et Chapelle Sixtine",
            description="Fresques de Michel-Ange et basilique Saint-Pierre.",
            category=Activity.Category.CULTURE,
            date=today + timedelta(days=9),
            cost=Decimal("30.00"),
        )
        Activity.objects.create(
            destination=dest_rome,
            name="Cours de cuisine italienne",
            description="Atelier fabrication de pâtes fraîches et tiramisu.",
            category=Activity.Category.FOOD,
            date=today + timedelta(days=10),
            cost=Decimal("80.00"),
        )

        # -------------------------------------------------------------
        # 2. Voyage : Japon 2027 (Bob = owner, dans 6 mois -> prévisions indisponibles)
        # -------------------------------------------------------------
        self.stdout.write("Création du voyage « Japon 2027 » (J+180 à J+195)...")
        trip_japan = Trip.objects.create(
            owner=bob,
            title="Japon 2027",
            description="Grand tour du Japon traditionnel et moderne.",
            start_date=today + timedelta(days=180),
            end_date=today + timedelta(days=195),
            status=Trip.Status.PLANNED,
        )
        Participation.objects.create(trip=trip_japan, user=bob, role=Participation.Role.OWNER)

        dest_tokyo = Destination.objects.create(
            trip=trip_japan,
            city="Tokyo",
            country="Japon",
            country_code="JP",
            latitude=Decimal("35.6895"),
            longitude=Decimal("139.6917"),
            arrival_date=today + timedelta(days=180),
            departure_date=today + timedelta(days=188),
            notes="Quartiers Shinjuku et Shibuya.",
        )
        Activity.objects.create(
            destination=dest_tokyo,
            name="Sanctuaire Meiji",
            category=Activity.Category.CULTURE,
            date=today + timedelta(days=181),
            cost=Decimal("0.00"),
        )
        Activity.objects.create(
            destination=dest_tokyo,
            name="Traversée de Shibuya",
            category=Activity.Category.LEISURE,
            date=today + timedelta(days=182),
            cost=Decimal("0.00"),
        )
        Activity.objects.create(
            destination=dest_tokyo,
            name="Dégustation de ramen",
            category=Activity.Category.FOOD,
            date=today + timedelta(days=183),
            cost=Decimal("18.00"),
        )

        dest_kyoto = Destination.objects.create(
            trip=trip_japan,
            city="Kyoto",
            country="Japon",
            country_code="JP",
            latitude=Decimal("35.0116"),
            longitude=Decimal("135.7681"),
            arrival_date=today + timedelta(days=188),
            departure_date=today + timedelta(days=195),
            notes="Trajet en Shinkansen depuis Tokyo.",
        )
        Activity.objects.create(
            destination=dest_kyoto,
            name="Fushimi Inari-taisha",
            category=Activity.Category.CULTURE,
            date=today + timedelta(days=189),
            cost=Decimal("0.00"),
        )
        Activity.objects.create(
            destination=dest_kyoto,
            name="Forêt de bambous d'Arashiyama",
            category=Activity.Category.LEISURE,
            date=today + timedelta(days=190),
            cost=Decimal("0.00"),
        )

        # -------------------------------------------------------------
        # 3. Voyage : Fin de semaine à Québec (Charlie = owner, passé, completed)
        # -------------------------------------------------------------
        self.stdout.write("Création du voyage « Fin de semaine à Québec » (passé, terminé)...")
        trip_quebec = Trip.objects.create(
            owner=charlie,
            title="Fin de semaine à Québec",
            description="Escapade historique dans la vieille capitale.",
            start_date=today - timedelta(days=60),
            end_date=today - timedelta(days=57),
            status=Trip.Status.COMPLETED,
        )
        Participation.objects.create(trip=trip_quebec, user=charlie, role=Participation.Role.OWNER)

        dest_quebec = Destination.objects.create(
            trip=trip_quebec,
            city="Québec",
            country="Canada",
            country_code="CA",
            latitude=Decimal("46.8139"),
            longitude=Decimal("-71.2080"),
            arrival_date=today - timedelta(days=60),
            departure_date=today - timedelta(days=57),
            notes="Hôtel dans le Vieux-Québec.",
        )
        Activity.objects.create(
            destination=dest_quebec,
            name="Visite du Château Frontenac",
            category=Activity.Category.CULTURE,
            date=today - timedelta(days=59),
            cost=Decimal("20.00"),
        )
        Activity.objects.create(
            destination=dest_quebec,
            name="Promenade du Petit-Champlain",
            category=Activity.Category.LEISURE,
            date=today - timedelta(days=58),
            cost=Decimal("0.00"),
        )

        self.stdout.write(self.style.SUCCESS("\nDonnées de démonstration générées avec succès !"))
        self.stdout.write(self.style.SUCCESS("Utilisateurs créés : alice, bob, charlie (mot de passe : Demo12345!)"))
        self.stdout.write(self.style.SUCCESS("Voyages créés : 3 (Escapade en Europe, Japon 2027, Fin de semaine à Québec)"))
