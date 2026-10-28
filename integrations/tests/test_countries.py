"""
Tests unitaires pour le client Countries (API GraphQL).
Vérifie la transformation des données, la séparation des devises multiples, le cache et la gestion des erreurs.
"""

from unittest.mock import MagicMock, patch

from django.core.cache import cache
from django.test import SimpleTestCase
import requests

from integrations.clients.countries import get_country_info
from integrations.exceptions import CountryNotFoundError, ExternalServiceError


class CountriesGraphQLTests(SimpleTestCase):
    """Tests du client Countries GraphQL."""

    def setUp(self):
        cache.clear()

    @patch("integrations.clients.countries.requests.post")
    def test_get_country_info_success_single_currency(self, mock_post):
        """Récupère et formate les informations d'un pays avec une devise unique."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "country": {
                    "code": "FR",
                    "name": "France",
                    "native": "France",
                    "capital": "Paris",
                    "emoji": "🇫🇷",
                    "currency": "EUR",
                    "continent": {"code": "EU", "name": "Europe"},
                    "languages": [
                        {"code": "fr", "name": "French", "native": "Français"}
                    ],
                }
            }
        }
        mock_post.return_value = mock_response

        res = get_country_info("FR")
        self.assertEqual(res["code"], "FR")
        self.assertEqual(res["name"], "France")
        self.assertEqual(res["capital"], "Paris")
        self.assertEqual(res["emoji"], "🇫🇷")
        self.assertEqual(res["continent"], "Europe")
        self.assertEqual(res["currencies"], ["EUR"])
        self.assertEqual(res["languages"], ["French"])

    @patch("integrations.clients.countries.requests.post")
    def test_get_country_info_multiple_currencies(self, mock_post):
        """Scinde les devises multiples séparées par des virgules."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "country": {
                    "code": "US",
                    "name": "United States",
                    "native": "United States",
                    "capital": "Washington, D.C.",
                    "emoji": "🇺🇸",
                    "currency": "USD,USN,USS",
                    "continent": {"code": "NA", "name": "North America"},
                    "languages": [
                        {"code": "en", "name": "English", "native": "English"}
                    ],
                }
            }
        }
        mock_post.return_value = mock_response

        res = get_country_info("us")  # Devrait convertir en majuscules
        self.assertEqual(res["currencies"], ["USD", "USN", "USS"])

    @patch("integrations.clients.countries.requests.post")
    def test_get_country_info_not_found(self, mock_post):
        """Lève CountryNotFoundError si data.country est null."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": {"country": None}}
        mock_post.return_value = mock_response

        with self.assertRaises(CountryNotFoundError):
            get_country_info("XX")

    @patch("integrations.clients.countries.requests.post")
    def test_get_country_info_graphql_errors(self, mock_post):
        """Lève ExternalServiceError si la réponse contient une clé errors."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "errors": [{"message": "Syntax error in GraphQL query"}]
        }
        mock_post.return_value = mock_response

        with self.assertRaises(ExternalServiceError):
            get_country_info("IT")

    @patch("integrations.clients.countries.requests.post")
    def test_get_country_info_caching(self, mock_post):
        """Le résultat valide est mis en cache 24 h."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "country": {
                    "code": "ES",
                    "name": "Spain",
                    "native": "España",
                    "capital": "Madrid",
                    "emoji": "🇪🇸",
                    "currency": "EUR",
                    "continent": {"code": "EU", "name": "Europe"},
                    "languages": [{"code": "es", "name": "Spanish"}],
                }
            }
        }
        mock_post.return_value = mock_response

        res1 = get_country_info("ES")
        self.assertEqual(mock_post.call_count, 1)

        res2 = get_country_info("ES")
        self.assertEqual(mock_post.call_count, 1)
        self.assertEqual(res1["name"], res2["name"])

    @patch("integrations.clients.countries.requests.post")
    def test_get_country_info_network_error(self, mock_post):
        """Lève ExternalServiceError en cas de panne réseau."""
        mock_post.side_effect = requests.ConnectionError("Échec de connexion")
        with self.assertRaises(ExternalServiceError):
            get_country_info("DE")

    def test_get_country_info_empty_code(self):
        """Lève CountryNotFoundError sans appel réseau si le code est vide."""
        with self.assertRaises(CountryNotFoundError):
            get_country_info("")
