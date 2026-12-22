"""
Tests automatisés complets pour l'API GraphQL de TravelHub (Graphene-Django).
Vérifie l'authentification JWT, les requêtes imbriquées, le filtrage, les mutations,
la validation DRF et le contrôle d'accès par rôle.
Conforme aux sections 12 et 14 (Phase 7) de TRAVELHUB_SPEC.md.
"""

from datetime import date, timedelta
from decimal import Decimal
import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from trips.models import Activity, Destination, Participation, Trip

User = get_user_model()


class GraphQLApiTests(APITestCase):
    """Suite de tests pour l'API GraphQL sur /graphql/."""

    def setUp(self):
        # Utilisateurs
        self.alice = User.objects.create_user(
            username="alice",
            email="alice@example.com",
            password="Password123!",
            first_name="Alice",
            last_name="Dupont",
        )
        self.bob = User.objects.create_user(
            username="bob",
            email="bob@example.com",
            password="Password123!",
            first_name="Bob",
            last_name="Martin",
        )
        self.charlie = User.objects.create_user(
            username="charlie",
            email="charlie@example.com",
            password="Password123!",
            first_name="Charlie",
            last_name="Durand",
        )

        # Jetons JWT
        self.alice_token = str(RefreshToken.for_user(self.alice).access_token)
        self.bob_token = str(RefreshToken.for_user(self.bob).access_token)
        self.charlie_token = str(RefreshToken.for_user(self.charlie).access_token)

        # Voyage 1 : Appartient à Alice (Bob est editor, Charlie est viewer)
        self.trip1 = Trip.objects.create(
            owner=self.alice,
            title="Voyage en France",
            description="Découverte de Paris",
            start_date=date(2026, 9, 1),
            end_date=date(2026, 9, 10),
            status=Trip.Status.PLANNED,
        )
        Participation.objects.create(trip=self.trip1, user=self.alice, role=Participation.Role.OWNER)
        Participation.objects.create(trip=self.trip1, user=self.bob, role=Participation.Role.EDITOR)
        Participation.objects.create(trip=self.trip1, user=self.charlie, role=Participation.Role.VIEWER)

        # Destination & Activité dans Voyage 1
        self.dest1 = Destination.objects.create(
            trip=self.trip1,
            city="Paris",
            country="France",
            country_code="FR",
            arrival_date=date(2026, 9, 1),
            departure_date=date(2026, 9, 5),
            latitude=Decimal("48.8534"),
            longitude=Decimal("2.3488"),
        )
        self.act1 = Activity.objects.create(
            destination=self.dest1,
            name="Musée du Louvre",
            category=Activity.Category.CULTURE,
            date=date(2026, 9, 2),
            cost=Decimal("22.00"),
        )

        # Voyage 2 : Appartient uniquement à Bob
        self.trip2 = Trip.objects.create(
            owner=self.bob,
            title="Randonnée Alpes",
            start_date=date(2026, 10, 1),
            end_date=date(2026, 10, 5),
            status=Trip.Status.CONFIRMED,
        )
        Participation.objects.create(trip=self.trip2, user=self.bob, role=Participation.Role.OWNER)

    def _execute_graphql(self, query: str, variables: dict | None = None, token: str | None = None):
        """Envoie une requête POST JSON au point de terminaison /graphql/."""
        payload = {"query": query}
        if variables:
            payload["variables"] = variables

        headers = {}
        if token:
            headers["HTTP_AUTHORIZATION"] = f"Bearer {token}"

        response = self.client.post(
            "/graphql/",
            data=json.dumps(payload),
            content_type="application/json",
            **headers,
        )
        return response.json()

    # ------------------------------------------------------------------
    # 1. Tests d'authentification
    # ------------------------------------------------------------------

    def test_unauthenticated_query_fails(self):
        """Une requête non authentifiée renvoie une erreur 'Authentification requise.'"""
        query = """
        query {
          me {
            id
            username
          }
        }
        """
        res = self._execute_graphql(query)
        self.assertIn("errors", res)
        self.assertEqual(res["errors"][0]["message"], "Authentification requise.")

    def test_authenticated_me_query(self):
        """La requête 'me' renvoie les données complètes de l'utilisateur avec son email."""
        query = """
        query {
          me {
            id
            username
            email
            firstName
            lastName
          }
        }
        """
        res = self._execute_graphql(query, token=self.alice_token)
        self.assertNotIn("errors", res)
        data = res["data"]["me"]
        self.assertEqual(data["username"], "alice")
        self.assertEqual(data["email"], "alice@example.com")
        self.assertEqual(data["firstName"], "Alice")

    # ------------------------------------------------------------------
    # 2. Tests de consultation (Queries)
    # ------------------------------------------------------------------

    def test_trips_query_isolation(self):
        """L'utilisateur ne voit que les voyages auxquels il participe."""
        query = """
        query {
          trips {
            id
            title
            myRole
          }
        }
        """
        # Alice est sur trip1 seulement
        res_alice = self._execute_graphql(query, token=self.alice_token)
        titles_alice = [t["title"] for t in res_alice["data"]["trips"]]
        self.assertIn("Voyage en France", titles_alice)
        self.assertNotIn("Randonnée Alpes", titles_alice)
        self.assertEqual(res_alice["data"]["trips"][0]["myRole"], "owner")

        # Bob est sur trip1 et trip2
        res_bob = self._execute_graphql(query, token=self.bob_token)
        titles_bob = [t["title"] for t in res_bob["data"]["trips"]]
        self.assertIn("Voyage en France", titles_bob)
        self.assertIn("Randonnée Alpes", titles_bob)

    def test_trips_query_filtering_and_sorting(self):
        """Filtrage par statut et tri selon la liste blanche."""
        query = """
        query GetTrips($status: String, $orderBy: String) {
          trips(status: $status, orderBy: $orderBy) {
            id
            title
            status
          }
        }
        """
        # Filtrage par statut "confirmed" pour Bob -> uniquement Trip 2
        res = self._execute_graphql(
            query,
            variables={"status": "confirmed", "orderBy": "start_date"},
            token=self.bob_token,
        )
        self.assertEqual(len(res["data"]["trips"]), 1)
        self.assertEqual(res["data"]["trips"][0]["title"], "Randonnée Alpes")

        # Tri invalide hors liste blanche -> erreur
        res_invalid = self._execute_graphql(
            query,
            variables={"orderBy": "unauthorized_column; DROP TABLE;"},
            token=self.bob_token,
        )
        self.assertIn("errors", res_invalid)
        self.assertEqual(res_invalid["errors"][0]["message"], "Critère de tri non valide.")

    def test_nested_trips_query(self):
        """Requête imbriquée complète montrant l'absence de sous-chargement."""
        query = """
        query {
          trips {
            title
            destinations {
              city
              activities {
                name
                cost
                categoryLabel
              }
            }
          }
        }
        """
        res = self._execute_graphql(query, token=self.alice_token)
        self.assertNotIn("errors", res)
        trip_data = res["data"]["trips"][0]
        self.assertEqual(trip_data["title"], "Voyage en France")
        self.assertEqual(trip_data["destinations"][0]["city"], "Paris")
        self.assertEqual(trip_data["destinations"][0]["activities"][0]["name"], "Musée du Louvre")
        self.assertEqual(trip_data["destinations"][0]["activities"][0]["categoryLabel"], "Culture")

    def test_single_trip_inaccessible_returns_error(self):
        """Tenter d'accéder à un voyage non autorisé renvoie 'Ressource introuvable.'"""
        query = """
        query GetTrip($id: ID!) {
          trip(id: $id) {
            id
            title
          }
        }
        """
        # Charlie n'a pas accès à trip2
        res = self._execute_graphql(query, variables={"id": str(self.trip2.id)}, token=self.charlie_token)
        self.assertIn("errors", res)
        self.assertEqual(res["errors"][0]["message"], "Ressource introuvable.")

    @patch("trips.schema.build_destination_details")
    def test_destination_details_query(self, mock_details):
        """La requête destinationDetails délègue au service d'agrégation."""
        mock_details.return_value = {
            "destination": {
                "id": str(self.dest1.id),
                "city": "Paris",
                "country": "France",
                "country_code": "FR",
                "arrival_date": "2026-09-01",
                "departure_date": "2026-09-05",
                "notes": "",
                "trip": {"id": str(self.trip1.id), "title": "Voyage en France"},
            },
            "activities": [],
            "budget": {"total_cost": "22.00", "by_category": []},
            "geolocation": {"status": "ok", "data": {"latitude": 48.85, "longitude": 2.35}, "message": None},
            "weather": {"status": "ok", "data": {"forecast_available": True}, "message": None},
            "country": {"status": "ok", "data": {"name": "France", "capital": "Paris"}, "message": None},
            "sources": {"internal": "PostgreSQL"},
            "generated_at": "2026-09-01T12:00:00Z",
        }

        query = """
        query GetDetails($id: ID!) {
          destinationDetails(id: $id) {
            destination {
              city
            }
            geolocation {
              status
            }
            weather {
              status
            }
            country {
              status
            }
          }
        }
        """
        res = self._execute_graphql(query, variables={"id": str(self.dest1.id)}, token=self.alice_token)
        self.assertNotIn("errors", res)
        details = res["data"]["destinationDetails"]
        self.assertEqual(details["destination"]["city"], "Paris")
        self.assertEqual(details["geolocation"]["status"], "ok")
        self.assertEqual(details["weather"]["status"], "ok")

    # ------------------------------------------------------------------
    # 3. Tests des Mutations
    # ------------------------------------------------------------------

    def test_create_trip_mutation_success(self):
        """Création réussie d'un voyage avec assignation automatique du propriétaire."""
        mutation = """
        mutation CreateTrip($input: TripInput!) {
          createTrip(input: $input) {
            ok
            trip {
              id
              title
              myRole
            }
            errors {
              field
              messages
            }
          }
        }
        """
        variables = {
          "input": {
            "title": "Nouveau Voyage GraphQL",
            "startDate": "2027-01-10",
            "endDate": "2027-01-20",
          }
        }
        res = self._execute_graphql(mutation, variables=variables, token=self.alice_token)
        self.assertNotIn("errors", res)
        payload = res["data"]["createTrip"]
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["trip"]["title"], "Nouveau Voyage GraphQL")
        self.assertEqual(payload["trip"]["myRole"], "owner")

        # Vérification en base
        new_trip = Trip.objects.get(title="Nouveau Voyage GraphQL")
        self.assertEqual(new_trip.owner, self.alice)

    def test_create_trip_mutation_validation_error(self):
        """Erreur de validation DRF : renvoie ok=False et la liste des erreurs sans exception."""
        mutation = """
        mutation CreateTrip($input: TripInput!) {
          createTrip(input: $input) {
            ok
            trip {
              id
            }
            errors {
              field
              messages
            }
          }
        }
        """
        variables = {
          "input": {
            "title": "Dates Invalides",
            "startDate": "2027-05-20",
            "endDate": "2027-05-10",  # Fin avant début !
          }
        }
        res = self._execute_graphql(mutation, variables=variables, token=self.alice_token)
        self.assertNotIn("errors", res)
        payload = res["data"]["createTrip"]
        self.assertFalse(payload["ok"])
        self.assertIsNone(payload["trip"])
        self.assertTrue(len(payload["errors"]) > 0)
        self.assertEqual(payload["errors"][0]["field"], "end_date")

    def test_update_trip_by_non_owner_forbidden(self):
        """Un participant non propriétaire (éditeur ou lecteur) ne peut pas modifier le voyage."""
        mutation = """
        mutation UpdateTrip($id: ID!, $input: TripUpdateInput!) {
          updateTrip(id: $id, input: $input) {
            ok
            errors {
              field
              messages
            }
          }
        }
        """
        # Bob est 'editor' sur trip1
        variables = {"id": str(self.trip1.id), "input": {"title": "Titre Piraté"}}
        res = self._execute_graphql(mutation, variables=variables, token=self.bob_token)
        self.assertIn("errors", res)
        self.assertEqual(res["errors"][0]["message"], "Accès refusé.")

    def test_delete_trip_by_owner_success(self):
        """Le propriétaire peut supprimer son voyage."""
        mutation = """
        mutation DeleteTrip($id: ID!) {
          deleteTrip(id: $id) {
            ok
            errors {
              field
              messages
            }
          }
        }
        """
        res = self._execute_graphql(mutation, variables={"id": str(self.trip1.id)}, token=self.alice_token)
        self.assertNotIn("errors", res)
        self.assertTrue(res["data"]["deleteTrip"]["ok"])
        self.assertFalse(Trip.objects.filter(id=self.trip1.id).exists())

    def test_duplicate_trip_mutation(self):
        """Duplication d'un voyage accessible."""
        mutation = """
        mutation DupTrip($id: ID!, $title: String, $startDate: Date) {
          duplicateTrip(id: $id, title: $title, startDate: $startDate) {
            ok
            trip {
              id
              title
              myRole
            }
          }
        }
        """
        variables = {
            "id": str(self.trip1.id),
            "title": "Copie du voyage en France",
            "startDate": "2027-09-01",
        }
        res = self._execute_graphql(mutation, variables=variables, token=self.charlie_token)
        self.assertNotIn("errors", res)
        payload = res["data"]["duplicateTrip"]
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["trip"]["title"], "Copie du voyage en France")
        self.assertEqual(payload["trip"]["myRole"], "owner")

    def test_create_destination_by_viewer_forbidden(self):
        """Un lecteur (viewer) ne peut pas ajouter de destination."""
        mutation = """
        mutation CreateDest($input: DestinationInput!) {
          createDestination(input: $input) {
            ok
            errors {
              field
              messages
            }
          }
        }
        """
        variables = {
            "input": {
                "tripId": str(self.trip1.id),
                "city": "Nice",
                "country": "France",
                "arrivalDate": "2026-09-06",
                "departureDate": "2026-09-08",
            }
        }
        # Charlie est 'viewer' sur trip1
        res = self._execute_graphql(mutation, variables=variables, token=self.charlie_token)
        self.assertIn("errors", res)
        self.assertEqual(res["errors"][0]["message"], "Accès refusé.")

    def test_create_activity_by_editor_success(self):
        """Un éditeur peut créer une activité."""
        mutation = """
        mutation CreateAct($input: ActivityInput!) {
          createActivity(input: $input) {
            ok
            activity {
              id
              name
              cost
            }
          }
        }
        """
        variables = {
            "input": {
                "destinationId": str(self.dest1.id),
                "name": "Croisière sur la Seine",
                "category": "leisure",
                "date": "2026-09-03",
                "cost": "15.00",
            }
        }
        # Bob est 'editor'
        res = self._execute_graphql(mutation, variables=variables, token=self.bob_token)
        self.assertNotIn("errors", res)
        payload = res["data"]["createActivity"]
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["activity"]["name"], "Croisière sur la Seine")

    def test_add_and_remove_participant_mutation(self):
        """Gestion des participants réservée au propriétaire."""
        # 1. Non-propriétaire essaie d'ajouter -> refusé
        add_mutation = """
        mutation AddPart($tripId: ID!, $userId: ID!, $role: String!) {
          addParticipant(tripId: $tripId, userId: $userId, role: $role) {
            ok
            participation {
              id
              role
            }
          }
        }
        """
        new_user = User.objects.create_user(username="david", email="david@example.com")
        res_forbidden = self._execute_graphql(
            add_mutation,
            variables={"tripId": str(self.trip1.id), "userId": str(new_user.id), "role": "editor"},
            token=self.bob_token,  # Bob n'est pas owner
        )
        self.assertIn("errors", res_forbidden)
        self.assertEqual(res_forbidden["errors"][0]["message"], "Accès refusé.")

        # 2. Propriétaire ajoute -> succès
        res_ok = self._execute_graphql(
            add_mutation,
            variables={"tripId": str(self.trip1.id), "userId": str(new_user.id), "role": "editor"},
            token=self.alice_token,
        )
        self.assertNotIn("errors", res_ok)
        self.assertTrue(res_ok["data"]["addParticipant"]["ok"])

        # 3. Retrait du propriétaire -> impossible (erreur métier)
        del_mutation = """
        mutation RemovePart($tripId: ID!, $userId: ID!) {
          removeParticipant(tripId: $tripId, userId: $userId) {
            ok
            errors {
              field
              messages
            }
          }
        }
        """
        res_del_owner = self._execute_graphql(
            del_mutation,
            variables={"tripId": str(self.trip1.id), "userId": str(self.alice.id)},
            token=self.alice_token,
        )
        self.assertNotIn("errors", res_del_owner)
        self.assertFalse(res_del_owner["data"]["removeParticipant"]["ok"])
        self.assertIn("propriétaire", res_del_owner["data"]["removeParticipant"]["errors"][0]["messages"][0])
