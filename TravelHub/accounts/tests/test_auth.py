"""
Tests automatisés de l'authentification et des utilisateurs TravelHub.
Conformes aux sections 9.1 et 15 de TRAVELHUB_SPEC.md.
"""

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class AuthTests(APITestCase):
    """Tests des points d'accès d'authentification et de gestion de profil."""

    def setUp(self):
        self.register_url = reverse("auth-register")
        self.token_url = reverse("token-obtain-pair")
        self.token_refresh_url = reverse("token-refresh")
        self.me_url = reverse("auth-me")
        self.users_url = reverse("users-search")

        self.existing_user = User.objects.create_user(
            username="existing_user",
            email="existing@travelhub.com",
            password="StrongPassword123!",
            first_name="Jean",
            last_name="Dupont",
        )

    def test_registration_success(self):
        """Vérifie l'inscription réussie (201) et l'absence du mot de passe dans la réponse."""
        payload = {
            "username": "new_traveler",
            "email": "new_traveler@travelhub.com",
            "password": "ValidPassword123!",
            "password2": "ValidPassword123!",
            "first_name": "Claire",
            "last_name": "Lemoine",
        }
        response = self.client.post(self.register_url, payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("password", response.data)
        self.assertNotIn("password2", response.data)
        self.assertEqual(response.data["username"], "new_traveler")
        self.assertEqual(response.data["email"], "new_traveler@travelhub.com")

        # Vérification en base
        user = User.objects.filter(username="new_traveler").first()
        self.assertIsNotNone(user)
        self.assertTrue(user.check_password("ValidPassword123!"))

    def test_registration_duplicate_email(self):
        """Vérifie le rejet d'une inscription avec un courriel déjà existant (400)."""
        payload = {
            "username": "another_user",
            "email": "existing@travelhub.com",
            "password": "ValidPassword123!",
            "password2": "ValidPassword123!",
        }
        response = self.client.post(self.register_url, payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_registration_password_mismatch(self):
        """Vérifie le rejet d'une inscription si password != password2 (400)."""
        payload = {
            "username": "mismatch_user",
            "email": "mismatch@travelhub.com",
            "password": "ValidPassword123!",
            "password2": "DifferentPassword123!",
        }
        response = self.client.post(self.register_url, payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password2", response.data)

    def test_registration_weak_password(self):
        """Vérifie le rejet d'un mot de passe trop faible ou trop court (400)."""
        payload = {
            "username": "weak_user",
            "email": "weak@travelhub.com",
            "password": "123",
            "password2": "123",
        }
        response = self.client.post(self.register_url, payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_jwt_obtain_and_refresh(self):
        """Vérifie l'obtention et le rafraîchissement d'un jeton JWT."""
        login_payload = {
            "username": "existing_user",
            "password": "StrongPassword123!",
        }
        token_response = self.client.post(self.token_url, login_payload)
        self.assertEqual(token_response.status_code, status.HTTP_200_OK)
        self.assertIn("access", token_response.data)
        self.assertIn("refresh", token_response.data)

        refresh_token = token_response.data["refresh"]
        refresh_response = self.client.post(
            self.token_refresh_url, {"refresh": refresh_token}
        )
        self.assertEqual(refresh_response.status_code, status.HTTP_200_OK)
        self.assertIn("access", refresh_response.data)

    def test_me_endpoint_requires_auth(self):
        """Vérifie que l'accès à /api/auth/me/ sans jeton renvoie 401."""
        response = self.client.get(self.me_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_endpoint_authenticated_get_and_patch(self):
        """Vérifie la consultation et la modification de son profil avec authentification."""
        self.client.force_authenticate(user=self.existing_user)

        # GET
        get_res = self.client.get(self.me_url)
        self.assertEqual(get_res.status_code, status.HTTP_200_OK)
        self.assertEqual(get_res.data["username"], "existing_user")
        self.assertEqual(get_res.data["email"], "existing@travelhub.com")

        # PATCH
        patch_payload = {
            "first_name": "Jean-Pierre",
            "email": "jeanpierre@travelhub.com",
        }
        patch_res = self.client.patch(self.me_url, patch_payload)
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["first_name"], "Jean-Pierre")
        self.assertEqual(patch_res.data["email"], "jeanpierre@travelhub.com")

    def test_users_search_authenticated_and_no_email_leak(self):
        """Vérifie que la recherche d'utilisateurs ne fuite JAMAIS l'email des tiers."""
        self.client.force_authenticate(user=self.existing_user)
        User.objects.create_user(
            username="lucas_martin",
            email="secret_lucas@example.com",
            password="Password123!",
            first_name="Lucas",
            last_name="Martin",
        )

        response = self.client.get(self.users_url, {"search": "Lucas"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data.get("results", response.data)
        self.assertTrue(len(results) >= 1)

        for user_data in results:
            self.assertNotIn("email", user_data)
            self.assertNotIn("password", user_data)
            self.assertIn("id", user_data)
            self.assertIn("username", user_data)

    def test_users_search_unauthenticated_returns_401(self):
        """Vérifie que /api/users/ exige une authentification (401)."""
        response = self.client.get(self.users_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
