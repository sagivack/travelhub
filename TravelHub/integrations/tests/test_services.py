"""
Tests unitaires pour le service d'agrégation build_destination_details.
Vérifie la combinaison des données PostgreSQL avec les services externes et l'isolation des pannes.
"""

from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from integrations.exceptions import (
    CountryNotFoundError,
    ExternalServiceError,
    LocationNotFoundError,
)
from integrations.services import build_destination_details
from trips.models import Activity, Destination, Participation, Trip

User = get_user_model()


class BuildDestinationDetailsTests(TestCase):
    """Tests d'agrégation des données d'une destination."""

    def setUp(self):
        self.user = User.objects.create_user(username="testuser", email="user@example.com")
        self.trip = Trip.objects.create(
            owner=self.user,
            title="Voyage en Italie",
            start_date=date(2026, 7, 1),
            end_date=date(2026, 7, 10),
        )
        Participation.objects.create(trip=self.trip, user=self.user, role=Participation.Role.OWNER)

        self.destination = Destination.objects.create(
            trip=self.trip,
            city="Rome",
            country="Italie",
            arrival_date=date(2026, 7, 1),
            departure_date=date(2026, 7, 5),
            latitude=Decimal("41.9028"),
            longitude=Decimal("12.4964"),
            country_code="IT",
        )
        self.act1 = Activity.objects.create(
            destination=self.destination,
            name="Colisée",
            category=Activity.Category.CULTURE,
            date=date(2026, 7, 2),
            cost=Decimal("25.00"),
        )
        self.act2 = Activity.objects.create(
            destination=self.destination,
            name="Pizzeria Da Michele",
            category=Activity.Category.FOOD,
            date=date(2026, 7, 2),
            cost=Decimal("30.00"),
        )

    @patch("integrations.services.get_country_info")
    @patch("integrations.services.get_weather_forecast")
    @patch("integrations.services.geocode")
    def test_aggregation_with_existing_coordinates(self, mock_geo, mock_weather, mock_country):
        """Si la destination a déjà latitude/longitude/country_code, geocode() n'est pas appelé."""
        mock_weather.return_value = {
            "current": {"temperature": 28.0, "description": "Ciel dégagé"},
            "forecast_available": True,
            "daily": [],
            "units": {"temperature": "°C"},
            "message": None,
        }
        mock_country.return_value = {
            "code": "IT",
            "name": "Italy",
            "capital": "Rome",
            "currencies": ["EUR"],
            "languages": ["Italian"],
        }

        res = build_destination_details(self.destination)

        mock_geo.assert_not_called()
        self.assertEqual(res["destination"]["city"], "Rome")
        self.assertEqual(len(res["activities"]), 2)
        self.assertEqual(res["budget"]["total_cost"], "55.00")
        self.assertEqual(len(res["budget"]["by_category"]), 2)
        self.assertEqual(res["geolocation"]["status"], "ok")
        self.assertEqual(res["weather"]["status"], "ok")
        self.assertEqual(res["country"]["status"], "ok")
        self.assertEqual(res["sources"]["internal"], "PostgreSQL")
        self.assertEqual(res["sources"]["weather"], "Open-Meteo Forecast (REST)")
        self.assertEqual(res["sources"]["country"], "Countries API (GraphQL)")

    @patch("integrations.services.get_country_info")
    @patch("integrations.services.get_weather_forecast")
    @patch("integrations.services.geocode")
    def test_aggregation_missing_coordinates_geocodes_and_persists(
        self, mock_geo, mock_weather, mock_country
    ):
        """Si les coordonnées manquent, geocode() est appelé et persisté en base de données."""
        dest_no_geo = Destination.objects.create(
            trip=self.trip,
            city="Florence",
            country="Italie",
            arrival_date=date(2026, 7, 6),
            departure_date=date(2026, 7, 9),
        )
        mock_geo.return_value = {
            "name": "Florence",
            "latitude": Decimal("43.7696"),
            "longitude": Decimal("11.2558"),
            "country_code": "IT",
            "country": "Italie",
            "region": "Toscane",
            "timezone": "Europe/Rome",
        }
        mock_weather.return_value = {"forecast_available": False, "daily": []}
        mock_country.return_value = {"code": "IT", "name": "Italy"}

        res = build_destination_details(dest_no_geo)

        mock_geo.assert_called_once_with(city="Florence", country="Italie", country_code="")
        # Vérification de la persistance en base
        dest_no_geo.refresh_from_db()
        self.assertEqual(dest_no_geo.latitude, Decimal("43.7696"))
        self.assertEqual(dest_no_geo.longitude, Decimal("11.2558"))
        self.assertEqual(dest_no_geo.country_code, "IT")
        self.assertEqual(res["geolocation"]["status"], "ok")

    @patch("integrations.services.get_country_info")
    @patch("integrations.services.get_weather_forecast")
    def test_aggregation_partial_failure_weather_unavailable(self, mock_weather, mock_country):
        """L'indisponibilité du service météo n'empêche pas le succès des autres sources."""
        mock_weather.side_effect = ExternalServiceError("Service Open-Meteo temporairement inaccessible.")
        mock_country.return_value = {"code": "IT", "name": "Italy"}

        res = build_destination_details(self.destination)

        self.assertEqual(res["geolocation"]["status"], "ok")
        self.assertEqual(res["weather"]["status"], "unavailable")
        self.assertIn("inaccessible", res["weather"]["message"])
        self.assertEqual(res["country"]["status"], "ok")

    @patch("integrations.services.get_country_info")
    @patch("integrations.services.geocode")
    def test_aggregation_geocoding_not_found(self, mock_geo, mock_country):
        """Si le géocodage échoue (ville introuvable), la météo est automatiquement not_found."""
        dest_unknown = Destination.objects.create(
            trip=self.trip,
            city="Atlantide",
            country="Océan",
            arrival_date=date(2026, 7, 6),
            departure_date=date(2026, 7, 9),
        )
        mock_geo.side_effect = LocationNotFoundError("Ville introuvable")
        mock_country.return_value = {"code": "OC", "name": "Ocean"}

        res = build_destination_details(dest_unknown)

        self.assertEqual(res["geolocation"]["status"], "not_found")
        self.assertEqual(res["weather"]["status"], "not_found")
        self.assertIn("localisée", res["weather"]["message"])
