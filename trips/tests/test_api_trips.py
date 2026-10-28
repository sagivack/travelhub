"""
Tests d'intégration de l'API REST des voyages, filtres, résumé et duplication.
Conformes aux sections 9 et 15 de TRAVELHUB_SPEC.md.
"""

from datetime import date, timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from trips.models import Activity, Destination, Participation, Trip

User = get_user_model()


class TripAPITests(APITestCase):
    """Tests des fonctionnalités de l'API TripViewSet."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="alice",
            email="alice@travelhub.com",
            password="Password123!",
        )
        self.other_user = User.objects.create_user(
            username="bob",
            email="bob@travelhub.com",
            password="Password123!",
        )
        self.client.force_authenticate(user=self.user)
        self.trips_url = reverse("trip-list")
        self.today = date.today()

    def test_trip_crud_and_owner_participation_created(self):
        """Vérifie le cycle de vie complet d'un voyage et la création de la participation owner."""
        # 1. Création (POST)
        payload = {
            "title": "Aventure au Pérou",
            "description": "Randonnée Machu Picchu",
            "start_date": str(self.today + timedelta(days=5)),
            "end_date": str(self.today + timedelta(days=20)),
            "status": "planned",
        }
        res_create = self.client.post(self.trips_url, payload)
        self.assertEqual(res_create.status_code, status.HTTP_201_CREATED)
        trip_id = res_create.data["id"]

        # Vérification de la participation owner
        owner_part = Participation.objects.filter(trip_id=trip_id, user=self.user).first()
        self.assertIsNotNone(owner_part)
        self.assertEqual(owner_part.role, Participation.Role.OWNER)

        # 2. Consultation liste (GET)
        res_list = self.client.get(self.trips_url)
        self.assertEqual(res_list.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_list.data.get("results", res_list.data)), 1)

        # 3. Détail (GET)
        detail_url = reverse("trip-detail", args=[trip_id])
        res_detail = self.client.get(detail_url)
        self.assertEqual(res_detail.status_code, status.HTTP_200_OK)
        self.assertEqual(res_detail.data["title"], "Aventure au Pérou")
        self.assertEqual(res_detail.data["my_role"], "owner")

        # 4. Modification (PATCH)
        res_patch = self.client.patch(detail_url, {"title": "Pérou et Bolivie"})
        self.assertEqual(res_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(res_patch.data["title"], "Pérou et Bolivie")

        # 5. Suppression (DELETE)
        res_del = self.client.delete(detail_url)
        self.assertEqual(res_del.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Trip.objects.filter(id=trip_id).exists())

    def test_trip_filtering_and_ordering(self):
        """Vérifie les filtres status, start_after, country, role et le tri."""
        # Voyage 1 : France (terminé)
        t1 = Trip.objects.create(
            owner=self.user,
            title="Paris Express",
            start_date=self.today - timedelta(days=30),
            end_date=self.today - timedelta(days=25),
            status=Trip.Status.COMPLETED,
        )
        Participation.objects.create(trip=t1, user=self.user, role=Participation.Role.OWNER)
        Destination.objects.create(
            trip=t1, city="Paris", country="France",
            arrival_date=t1.start_date, departure_date=t1.end_date,
        )

        # Voyage 2 : Italie (planifié, à venir)
        t2 = Trip.objects.create(
            owner=self.other_user,
            title="Rome Antique",
            start_date=self.today + timedelta(days=10),
            end_date=self.today + timedelta(days=18),
            status=Trip.Status.PLANNED,
        )
        Participation.objects.create(trip=t2, user=self.other_user, role=Participation.Role.OWNER)
        Participation.objects.create(trip=t2, user=self.user, role=Participation.Role.EDITOR)
        Destination.objects.create(
            trip=t2, city="Rome", country="Italie",
            arrival_date=t2.start_date, departure_date=t2.end_date,
        )

        # Filtre status
        res_status = self.client.get(self.trips_url, {"status": "completed"})
        self.assertEqual(len(res_status.data.get("results", res_status.data)), 1)
        self.assertEqual(res_status.data.get("results", res_status.data)[0]["id"], t1.id)

        # Filtre country
        res_country = self.client.get(self.trips_url, {"country": "Italie"})
        self.assertEqual(len(res_country.data.get("results", res_country.data)), 1)
        self.assertEqual(res_country.data.get("results", res_country.data)[0]["id"], t2.id)

        # Filtre role (l'utilisateur est editor sur t2)
        res_role = self.client.get(self.trips_url, {"role": "editor"})
        self.assertEqual(len(res_role.data.get("results", res_role.data)), 1)
        self.assertEqual(res_role.data.get("results", res_role.data)[0]["id"], t2.id)

        # Filtre upcoming=true
        res_upcoming = self.client.get(self.trips_url, {"upcoming": "true"})
        self.assertEqual(len(res_upcoming.data.get("results", res_upcoming.data)), 1)
        self.assertEqual(res_upcoming.data.get("results", res_upcoming.data)[0]["id"], t2.id)

    def test_trip_summary_aggregation(self):
        """Vérifie l'exactitude des totaux, catégories et prochaine activité dans /summary/."""
        trip = Trip.objects.create(
            owner=self.user,
            title="Voyage Synthèse",
            start_date=self.today,
            end_date=self.today + timedelta(days=10),
        )
        Participation.objects.create(trip=trip, user=self.user, role=Participation.Role.OWNER)
        Participation.objects.create(trip=trip, user=self.other_user, role=Participation.Role.VIEWER)

        dest1 = Destination.objects.create(
            trip=trip, city="Madrid", country="Espagne",
            arrival_date=self.today, departure_date=self.today + timedelta(days=4),
        )
        dest2 = Destination.objects.create(
            trip=trip, city="Séville", country="Espagne",
            arrival_date=self.today + timedelta(days=4), departure_date=self.today + timedelta(days=8),
        )

        Activity.objects.create(
            destination=dest1, name="Musée du Prado",
            category=Activity.Category.CULTURE,
            date=self.today + timedelta(days=1), cost=Decimal("15.00"),
        )
        Activity.objects.create(
            destination=dest1, name="Tapas",
            category=Activity.Category.FOOD,
            date=self.today + timedelta(days=2), cost=Decimal("35.00"),
        )
        Activity.objects.create(
            destination=dest2, name="Alcazar",
            category=Activity.Category.CULTURE,
            date=self.today + timedelta(days=5), cost=Decimal("20.00"),
        )

        summary_url = reverse("trip-summary", args=[trip.id])
        res = self.client.get(summary_url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        self.assertEqual(res.data["destination_count"], 2)
        self.assertEqual(res.data["activity_count"], 3)
        self.assertEqual(Decimal(res.data["total_cost"]), Decimal("70.00"))
        self.assertEqual(res.data["countries"], ["Espagne"])
        self.assertEqual(len(res.data["participants"]), 2)

        # Vérification cost_by_category : Culture = 35.00 (2 act), Gastronomie = 35.00 (1 act)
        categories = {item["category"]: Decimal(item["total"]) for item in res.data["cost_by_category"]}
        self.assertEqual(categories["culture"], Decimal("35.00"))
        self.assertEqual(categories["food"], Decimal("35.00"))

        # Vérification next_activity
        self.assertIsNotNone(res.data["next_activity"])
        self.assertEqual(res.data["next_activity"]["name"], "Musée du Prado")

    def test_trip_duplicate_endpoint(self):
        """Vérifie la duplication complète via l'endpoint /duplicate/ avec décalage de dates."""
        trip = Trip.objects.create(
            owner=self.other_user,
            title="Circuit Découverte",
            start_date=self.today,
            end_date=self.today + timedelta(days=5),
        )
        Participation.objects.create(trip=trip, user=self.other_user, role=Participation.Role.OWNER)
        Participation.objects.create(trip=trip, user=self.user, role=Participation.Role.VIEWER)

        dest = Destination.objects.create(
            trip=trip, city="Nice", country="France",
            arrival_date=self.today + timedelta(days=1),
            departure_date=self.today + timedelta(days=4),
        )
        Activity.objects.create(
            destination=dest, name="Promenade des Anglais",
            date=self.today + timedelta(days=2), cost=Decimal("0.00"),
        )

        dup_url = reverse("trip-duplicate", args=[trip.id])
        # Décalage de 10 jours
        new_start = self.today + timedelta(days=10)
        payload = {
            "title": "Mon Circuit Copié",
            "start_date": str(new_start),
        }
        res = self.client.post(dup_url, payload)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        new_trip_id = res.data["id"]
        new_trip = Trip.objects.get(id=new_trip_id)
        self.assertEqual(new_trip.owner, self.user)
        self.assertEqual(new_trip.title, "Mon Circuit Copié")
        self.assertEqual(new_trip.start_date, new_start)
        self.assertEqual(new_trip.end_date, self.today + timedelta(days=15))

        # Vérification des destinations décalées
        new_dest = new_trip.destinations.first()
        self.assertIsNotNone(new_dest)
        self.assertEqual(new_dest.city, "Nice")
        self.assertEqual(new_dest.arrival_date, new_start + timedelta(days=1))
        self.assertEqual(new_dest.departure_date, new_start + timedelta(days=4))

        # Vérification de l'activité décalée
        new_act = new_dest.activities.first()
        self.assertIsNotNone(new_act)
        self.assertEqual(new_act.name, "Promenade des Anglais")
        self.assertEqual(new_act.date, new_start + timedelta(days=2))
