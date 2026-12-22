"""
Tests automatisés pour la documentation interactive Swagger et OpenAPI (drf-yasg).
Conformes aux sections 9.6, 14 (Phase 5) et 16 de TRAVELHUB_SPEC.md.
"""

from django.test import TestCase
from django.urls import reverse
from rest_framework import status


class SwaggerDocumentationTests(TestCase):
    """Vérifie l'accessibilité et le contenu des schémas OpenAPI et interfaces Swagger."""

    def test_swagger_ui_accessible(self):
        """Vérifie que l'interface Swagger UI est accessible sur /swagger/."""
        response = self.client.get(reverse("schema-swagger-ui"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, "swagger-ui")

    def test_redoc_accessible(self):
        """Vérifie que l'interface ReDoc est accessible sur /redoc/."""
        response = self.client.get(reverse("schema-redoc"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, "redoc")

    def test_swagger_json_schema_validity_and_security(self):
        """
        Vérifie que le schéma OpenAPI /swagger.json est généré correctement,
        contient la définition de sécurité Bearer et recense les routes principales.
        """
        response = self.client.get(reverse("schema-json", kwargs={"format": ".json"}))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.json()
        self.assertIn("swagger", data)
        self.assertEqual(data["info"]["title"], "TravelHub API")

        # Vérification de la sécurité Bearer pour JWT
        self.assertIn("securityDefinitions", data)
        self.assertIn("Bearer", data["securityDefinitions"])
        self.assertEqual(data["securityDefinitions"]["Bearer"]["type"], "apiKey")
        self.assertEqual(data["securityDefinitions"]["Bearer"]["name"], "Authorization")
        self.assertEqual(data["securityDefinitions"]["Bearer"]["in"], "header")

        # Vérification des chemins principaux répertoriés
        paths = data.get("paths", {})
        self.assertIn("/auth/register/", paths)
        self.assertIn("/auth/token/", paths)
        self.assertIn("/auth/token/refresh/", paths)
        self.assertIn("/auth/me/", paths)
        self.assertIn("/users/", paths)
        self.assertIn("/trips/", paths)
        self.assertIn("/destinations/", paths)
        self.assertIn("/activities/", paths)
        self.assertIn("/trips/{id}/summary/", paths)
        self.assertIn("/trips/{id}/duplicate/", paths)
        self.assertIn("/trips/{id}/participants/", paths)
