"""
Tests fonctionnels des endpoints d'enrichissement de DestinationViewSet :
- /api/destinations/{id}/details/
- /api/destinations/{id}/weather/
- /api/destinations/{id}/country/
Conforme aux sections 9.3 et 10-11 de TRAVELHUB_SPEC.md.
"""

from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from integrations.exceptions import (
    CountryNotFoundError,
    ExternalServiceError,
    LocationNotFoundError,
)
from trips.models import Destination, Participation, Trip

User = get_user_model()


class DestinationActionsApiTests(APITestCase):
    """Tests des endpoints details, weather et country."""

    def setUp(self):
        self.owner = User.objects.create_user(username="owner", email="owner@example.com", password="Password123!")
        self.stranger = User.objects.create_user(username="stranger", email="stranger@example.com", password="Password123!")

        self.trip = Trip.objects.create(
            owner=self.owner,
            title="Voyage en Espagne",
            start_date=date(2026, 8, 1),
            end_date=date(2026, 8, 10),
        )
        Participation.objects.create(trip=self.trip, user=self.owner, role=Participation.Role.OWNER)

        self.destination = Destination.objects.create(
            trip=self.trip,
            city="Madrid",
            country="Espagne",
            arrival_date=date(2026, 8, 1),
            departure_date=date(2026, 8, 5),
            latitude=Decimal("40.4168"),
            longitude=Decimal("-3.7038"),
            country_code="ES",
        )

    def test_unauthenticated_access_rejected(self):
        """Les requêtes non authentifiées sont refusées avec un code 401."""
        url = f"/api/destinations/{self.destination.id}/details/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_non_participant_cannot_access_destination(self):
        """Un utilisateur non participant ne peut pas accéder aux détails d'une destination (404)."""
        self.client.force_authenticate(user=self.stranger)
        url = f"/api/destinations/{self.destination.id}/details/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    @patch("trips.views.build_destination_details")
    def test_details_endpoint_success(self, mock_build):
        """L'action details retourne un code 200 avec les données agrégées."""
        mock_build.return_value = {
            "destination": {"id": self.destination.id, "city": "Madrid"},
            "budget": {"total_cost": "0.00"},
            "geolocation": {"status": "ok"},
            "weather": {"status": "ok"},
            "country": {"status": "ok"},
        }

        self.client.force_authenticate(user=self.owner)
        url = f"/api/destinations/{self.destination.id}/details/"
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["destination"]["city"], "Madrid")
        mock_build.assert_called_once_with(self.destination)

    @patch("trips.views.get_weather_forecast")
    def test_weather_endpoint_success(self, mock_weather):
        """L'action weather retourne un code 200 avec les prévisions météo."""
        mock_weather.return_value = {
            "current": {"temperature": 32.5, "description": "Ciel dégagé"},
            "forecast_available": True,
            "daily": [],
        }

        self.client.force_authenticate(user=self.owner)
        url = f"/api/destinations/{self.destination.id}/weather/"
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["current"]["temperature"], 32.5)

    @patch("trips.views.geocode")
    def test_weather_endpoint_geocoding_not_found_returns_404(self, mock_geo):
        """Si le géocodage échoue pour trouver la ville, l'endpoint weather retourne 404."""
        dest_no_geo = Destination.objects.create(
            trip=self.trip,
            city="VilleInexistante",
            country="Espagne",
            arrival_date=date(2026, 8, 1),
            departure_date=date(2026, 8, 5),
        )
        mock_geo.side_effect = LocationNotFoundError("Ville introuvable.")

        self.client.force_authenticate(user=self.owner)
        url = f"/api/destinations/{dest_no_geo.id}/weather/"
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("detail", response.data)

    @patch("trips.views.get_weather_forecast")
    def test_weather_endpoint_external_service_error_returns_503(self, mock_weather):
        """Si le service Open-Meteo échoue, l'endpoint weather retourne 503."""
        mock_weather.side_effect = ExternalServiceError("Service Open-Meteo indisponible.")

        self.client.force_authenticate(user=self.owner)
        url = f"/api/destinations/{self.destination.id}/weather/"
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertIn("detail", response.data)

    @patch("trips.views.get_country_info")
    def test_country_endpoint_success(self, mock_country):
        """L'action country retourne un code 200 avec les informations pays."""
        mock_country.return_value = {
            "code": "ES",
            "name": "Spain",
            "capital": "Madrid",
            "currencies": ["EUR"],
        }

        self.client.force_authenticate(user=self.owner)
        url = f"/api/destinations/{self.destination.id}/country/"
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Spain")

    @patch("trips.views.get_country_info")
    def test_country_endpoint_not_found_returns_404(self, mock_country):
        """Si le pays n'existe pas dans Countries API, l'endpoint country retourne 404."""
        mock_country.side_effect = CountryNotFoundError("Pays non trouvé.")

        self.client.force_authenticate(user=self.owner)
        url = f"/api/destinations/{self.destination.id}/country/"
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("detail", response.data)

    @patch("trips.views.get_country_info")
    def test_country_endpoint_external_service_error_returns_503(self, mock_country):
        """Si le service Countries API est indisponible, l'endpoint country retourne 503."""
        mock_country.side_effect = ExternalServiceError("Service Countries indisponible.")

        self.client.force_authenticate(user=self.owner)
        url = f"/api/destinations/{self.destination.id}/country/"
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertIn("detail", response.data)
