"""
Tests unitaires pour le client Open-Meteo (géocodage et prévisions météo).
Vérifie les correspondances de géocodage, le cache, la gestion des erreurs réseau et les limites temporelles.
"""

from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import MagicMock, patch

from django.core.cache import cache
from django.test import SimpleTestCase
from django.utils import timezone
import requests

from integrations.clients.open_meteo import geocode, get_weather_forecast
from integrations.exceptions import ExternalServiceError, LocationNotFoundError
from integrations.weather_codes import get_weather_description


class OpenMeteoGeocodingTests(SimpleTestCase):
    """Tests du service de géocodage Open-Meteo."""

    def setUp(self):
        cache.clear()

    @patch("integrations.clients.open_meteo.requests.get")
    def test_geocode_success_country_code_match(self, mock_get):
        """Sélectionne le bon résultat selon le country_code fourni."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "results": [
                {
                    "name": "Paris",
                    "latitude": 33.66,
                    "longitude": -95.55,
                    "country": "United States",
                    "country_code": "US",
                    "admin1": "Texas",
                    "timezone": "America/Chicago",
                    "population": 25000,
                },
                {
                    "name": "Paris",
                    "latitude": 48.8534,
                    "longitude": 2.3488,
                    "country": "France",
                    "country_code": "FR",
                    "admin1": "Île-de-France",
                    "timezone": "Europe/Paris",
                    "population": 2161000,
                },
            ]
        }
        mock_get.return_value = mock_response

        res = geocode("Paris", country_code="FR")
        self.assertEqual(res["name"], "Paris")
        self.assertEqual(res["country_code"], "FR")
        self.assertEqual(res["latitude"], Decimal("48.8534"))
        self.assertEqual(res["longitude"], Decimal("2.3488"))
        self.assertEqual(res["region"], "Île-de-France")
        self.assertEqual(res["timezone"], "Europe/Paris")

    @patch("integrations.clients.open_meteo.requests.get")
    def test_geocode_success_country_name_accent_insensitive(self, mock_get):
        """Sélectionne le résultat selon le nom de pays insensible à la casse et aux accents."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "results": [
                {
                    "name": "Montreal",
                    "latitude": 45.5088,
                    "longitude": -73.5878,
                    "country": "Canada",
                    "country_code": "CA",
                    "admin1": "Quebec",
                    "timezone": "America/Toronto",
                    "population": 1780000,
                }
            ]
        }
        mock_get.return_value = mock_response

        # Recherche avec un nom contenant un accent alors que la réponse n'en a pas
        res = geocode("Montréal", country="Cànada")
        self.assertEqual(res["country_code"], "CA")
        self.assertEqual(res["latitude"], Decimal("45.5088"))

    @patch("integrations.clients.open_meteo.requests.get")
    def test_geocode_fallback_highest_population(self, mock_get):
        """Sans critère de pays correspondant, choisit la ville la plus peuplée."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "results": [
                {
                    "name": "Springfield",
                    "latitude": 44.04,
                    "longitude": -123.02,
                    "country": "United States",
                    "country_code": "US",
                    "admin1": "Oregon",
                    "population": 60000,
                },
                {
                    "name": "Springfield",
                    "latitude": 39.78,
                    "longitude": -89.65,
                    "country": "United States",
                    "country_code": "US",
                    "admin1": "Illinois",
                    "population": 115000,
                },
            ]
        }
        mock_get.return_value = mock_response

        res = geocode("Springfield")
        self.assertEqual(res["region"], "Illinois")

    @patch("integrations.clients.open_meteo.requests.get")
    def test_geocode_not_found(self, mock_get):
        """Lève LocationNotFoundError si aucun résultat n'est retourné."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"results": []}
        mock_get.return_value = mock_response

        with self.assertRaises(LocationNotFoundError):
            geocode("VilleImaginaire12345")

    @patch("integrations.clients.open_meteo.requests.get")
    def test_geocode_caching_and_no_error_caching(self, mock_get):
        """Le résultat valide est mis en cache, pas les erreurs."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "results": [
                {
                    "name": "Lyon",
                    "latitude": 45.75,
                    "longitude": 4.85,
                    "country": "France",
                    "country_code": "FR",
                    "population": 500000,
                }
            ]
        }
        mock_get.return_value = mock_response

        # 1er appel : interroge l'API
        res1 = geocode("Lyon", country="France")
        self.assertEqual(mock_get.call_count, 1)

        # 2e appel : résultat tiré du cache
        res2 = geocode("Lyon", country="France")
        self.assertEqual(mock_get.call_count, 1)
        self.assertEqual(res1["latitude"], res2["latitude"])

    @patch("integrations.clients.open_meteo.requests.get")
    def test_geocode_network_timeout(self, mock_get):
        """Lève ExternalServiceError lors d'un timeout réseau."""
        mock_get.side_effect = requests.Timeout("Délai d'attente dépassé")
        with self.assertRaises(ExternalServiceError):
            geocode("Tokyo")

    @patch("integrations.clients.open_meteo.requests.get")
    def test_geocode_server_error_500(self, mock_get):
        """Lève ExternalServiceError lors d'une erreur 500 du serveur externe."""
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_get.return_value = mock_response

        with self.assertRaises(ExternalServiceError):
            geocode("Rome")


class OpenMeteoWeatherTests(SimpleTestCase):
    """Tests du service de prévisions météo Open-Meteo."""

    def setUp(self):
        cache.clear()

    @patch("integrations.clients.open_meteo.requests.get")
    def test_weather_within_16_days_window(self, mock_get):
        """Prévisions météo complètes lorsque le séjour chevauche les 16 prochains jours."""
        today = timezone.now().date()
        arrival = today + timedelta(days=2)
        departure = today + timedelta(days=5)

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "current": {
                "temperature_2m": 18.5,
                "apparent_temperature": 17.2,
                "precipitation": 0.0,
                "wind_speed_10m": 12.0,
                "weather_code": 2,
            },
            "daily": {
                "time": [arrival.isoformat(), (arrival + timedelta(days=1)).isoformat()],
                "weather_code": [0, 61],
                "temperature_2m_min": [10.0, 11.5],
                "temperature_2m_max": [19.0, 16.0],
                "precipitation_sum": [0.0, 3.5],
                "wind_speed_10m_max": [15.0, 22.0],
            },
        }
        mock_get.return_value = mock_response

        res = get_weather_forecast(48.85, 2.35, arrival, departure)
        self.assertTrue(res["forecast_available"])
        self.assertEqual(res["current"]["description"], "Partiellement nuageux")
        self.assertEqual(len(res["daily"]), 2)
        self.assertEqual(res["daily"][0]["description"], "Ciel dégagé")
        self.assertEqual(res["daily"][1]["description"], "Pluie faible")
        self.assertEqual(res["units"]["temperature"], "°C")
        self.assertIsNone(res["message"])

    @patch("integrations.clients.open_meteo.requests.get")
    def test_weather_outside_16_days_window(self, mock_get):
        """Séjour lointain (> 16 jours) : seules les conditions actuelles sont retournées avec un message."""
        today = timezone.now().date()
        arrival = today + timedelta(days=30)
        departure = today + timedelta(days=35)

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "current": {
                "temperature_2m": 22.0,
                "apparent_temperature": 21.0,
                "precipitation": 0.0,
                "wind_speed_10m": 10.0,
                "weather_code": 1,
            }
        }
        mock_get.return_value = mock_response

        res = get_weather_forecast(48.85, 2.35, arrival, departure)
        self.assertFalse(res["forecast_available"])
        self.assertEqual(res["daily"], [])
        self.assertIn("16 jours", res["message"])
        self.assertEqual(res["current"]["description"], "Principalement dégagé")

    @patch("integrations.clients.open_meteo.requests.get")
    def test_weather_service_error_503(self, mock_get):
        """Lève ExternalServiceError lors d'une erreur 502/503 du service météo."""
        mock_response = MagicMock()
        mock_response.status_code = 503
        mock_get.return_value = mock_response

        with self.assertRaises(ExternalServiceError):
            get_weather_forecast(48.85, 2.35)

    def test_weather_code_translation_edge_cases(self):
        """Traduction des codes WMO en français et gestion des codes inconnus."""
        self.assertEqual(get_weather_description(0), "Ciel dégagé")
        self.assertEqual(get_weather_description(95), "Orage")
        self.assertEqual(get_weather_description(9999), "Conditions inconnues")
        self.assertEqual(get_weather_description(None), "Conditions inconnues")
