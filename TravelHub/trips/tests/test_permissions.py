"""
Tests automatisés du contrôle d'accès et de la matrice des droits.
Conformes à la section 8 de TRAVELHUB_SPEC.md (Broken Access Control prevention).
"""

from datetime import date, timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from trips.models import Activity, Destination, Participation, Trip

User = get_user_model()


class AccessControlMatrixTests(APITestCase):
    """
    Vérification systématique de la matrice des droits :
    owner, editor, viewer, non-participant, anonyme.
    """

    def setUp(self):
        self.owner = User.objects.create_user(
            username="owner_user",
            email="owner@travelhub.com",
            password="Password123!",
        )
        self.editor = User.objects.create_user(
            username="editor_user",
            email="editor@travelhub.com",
            password="Password123!",
        )
        self.viewer = User.objects.create_user(
            username="viewer_user",
            email="viewer@travelhub.com",
            password="Password123!",
        )
        self.stranger = User.objects.create_user(
            username="stranger_user",
            email="stranger@travelhub.com",
            password="Password123!",
        )

        today = date.today()
        # Création d'un voyage avec participations
        self.trip = Trip.objects.create(
            owner=self.owner,
            title="Voyage Autorisations",
            start_date=today,
            end_date=today + timedelta(days=10),
        )
        Participation.objects.create(trip=self.trip, user=self.owner, role=Participation.Role.OWNER)
        Participation.objects.create(trip=self.trip, user=self.editor, role=Participation.Role.EDITOR)
        Participation.objects.create(trip=self.trip, user=self.viewer, role=Participation.Role.VIEWER)

        self.dest = Destination.objects.create(
            trip=self.trip,
            city="Barcelone",
            country="Espagne",
            arrival_date=today,
            departure_date=today + timedelta(days=5),
        )
        self.act = Activity.objects.create(
            destination=self.dest,
            name="Sagrada Familia",
            date=today + timedelta(days=2),
            cost=Decimal("26.00"),
        )

        self.trip_detail_url = reverse("trip-detail", args=[self.trip.pk])
        self.dest_list_url = reverse("destination-list")
        self.dest_detail_url = reverse("destination-detail", args=[self.dest.pk])
        self.act_list_url = reverse("activity-list")
        self.act_detail_url = reverse("activity-detail", args=[self.act.pk])

    def test_read_trip_access_matrix(self):
        """Lister / consulter le voyage : owner, editor, viewer (200), non-participant (404), anonyme (401)."""
        # Anonyme -> 401
        res_anon = self.client.get(self.trip_detail_url)
        self.assertEqual(res_anon.status_code, status.HTTP_401_UNAUTHORIZED)

        # Non-participant -> 404 (ressource invisible)
        self.client.force_authenticate(user=self.stranger)
        res_stranger = self.client.get(self.trip_detail_url)
        self.assertEqual(res_stranger.status_code, status.HTTP_404_NOT_FOUND)

        # Viewer -> 200
        self.client.force_authenticate(user=self.viewer)
        res_viewer = self.client.get(self.trip_detail_url)
        self.assertEqual(res_viewer.status_code, status.HTTP_200_OK)

        # Editor -> 200
        self.client.force_authenticate(user=self.editor)
        res_editor = self.client.get(self.trip_detail_url)
        self.assertEqual(res_editor.status_code, status.HTTP_200_OK)

        # Owner -> 200
        self.client.force_authenticate(user=self.owner)
        res_owner = self.client.get(self.trip_detail_url)
        self.assertEqual(res_owner.status_code, status.HTTP_200_OK)

    def test_update_trip_access_matrix(self):
        """Modifier le voyage : owner (200), editor (403), viewer (403), non-participant (404), anonyme (401)."""
        payload = {"title": "Titre Modifié"}

        # Anonyme -> 401
        self.assertEqual(self.client.patch(self.trip_detail_url, payload).status_code, status.HTTP_401_UNAUTHORIZED)

        # Non-participant -> 404
        self.client.force_authenticate(user=self.stranger)
        self.assertEqual(self.client.patch(self.trip_detail_url, payload).status_code, status.HTTP_404_NOT_FOUND)

        # Viewer -> 403
        self.client.force_authenticate(user=self.viewer)
        self.assertEqual(self.client.patch(self.trip_detail_url, payload).status_code, status.HTTP_403_FORBIDDEN)

        # Editor -> 403
        self.client.force_authenticate(user=self.editor)
        self.assertEqual(self.client.patch(self.trip_detail_url, payload).status_code, status.HTTP_403_FORBIDDEN)

        # Owner -> 200
        self.client.force_authenticate(user=self.owner)
        res = self.client.patch(self.trip_detail_url, payload)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.trip.refresh_from_db()
        self.assertEqual(self.trip.title, "Titre Modifié")

    def test_delete_trip_access_matrix(self):
        """Supprimer le voyage : owner (204), editor (403), viewer (403), non-participant (404)."""
        # Viewer -> 403
        self.client.force_authenticate(user=self.viewer)
        self.assertEqual(self.client.delete(self.trip_detail_url).status_code, status.HTTP_403_FORBIDDEN)

        # Editor -> 403
        self.client.force_authenticate(user=self.editor)
        self.assertEqual(self.client.delete(self.trip_detail_url).status_code, status.HTTP_403_FORBIDDEN)

        # Stranger -> 404
        self.client.force_authenticate(user=self.stranger)
        self.assertEqual(self.client.delete(self.trip_detail_url).status_code, status.HTTP_404_NOT_FOUND)

        # Owner -> 204
        self.client.force_authenticate(user=self.owner)
        self.assertEqual(self.client.delete(self.trip_detail_url).status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Trip.objects.filter(pk=self.trip.pk).exists())

    def test_destination_permissions(self):
        """Créer et modifier destination : editor (201/200), viewer (403), stranger (400/404)."""
        today = self.trip.start_date
        dest_payload = {
            "trip": self.trip.id,
            "city": "Madrid",
            "country": "Espagne",
            "arrival_date": str(today + timedelta(days=6)),
            "departure_date": str(today + timedelta(days=9)),
        }

        # Viewer ne peut pas créer de destination -> 403
        self.client.force_authenticate(user=self.viewer)
        self.assertEqual(self.client.post(self.dest_list_url, dest_payload).status_code, status.HTTP_403_FORBIDDEN)

        # Stranger ne peut pas créer de destination sur ce voyage -> 400
        self.client.force_authenticate(user=self.stranger)
        self.assertEqual(self.client.post(self.dest_list_url, dest_payload).status_code, status.HTTP_400_BAD_REQUEST)

        # Editor peut créer une destination -> 201
        self.client.force_authenticate(user=self.editor)
        res_create = self.client.post(self.dest_list_url, dest_payload)
        self.assertEqual(res_create.status_code, status.HTTP_201_CREATED)

        # Editor peut modifier une destination -> 200
        res_patch = self.client.patch(self.dest_detail_url, {"city": "Barcelone Centre"})
        self.assertEqual(res_patch.status_code, status.HTTP_200_OK)

        # Viewer ne peut pas modifier la destination -> 403
        self.client.force_authenticate(user=self.viewer)
        self.assertEqual(
            self.client.patch(self.dest_detail_url, {"city": "Tentative Viewer"}).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_participant_management_permissions(self):
        """Gestion des participants : ajout, changement de rôle et retrait réservés au propriétaire."""
        parts_url = reverse("trip-participants", args=[self.trip.pk])
        new_user = User.objects.create_user(
            username="candidate_user",
            email="candidate@travelhub.com",
            password="Password123!",
        )

        # Editor ne peut pas ajouter de participant -> 403
        self.client.force_authenticate(user=self.editor)
        self.assertEqual(
            self.client.post(parts_url, {"user_id": new_user.id, "role": "viewer"}).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Owner peut ajouter un participant -> 201
        self.client.force_authenticate(user=self.owner)
        res_add = self.client.post(parts_url, {"user_id": new_user.id, "role": "viewer"})
        self.assertEqual(res_add.status_code, status.HTTP_201_CREATED)

        # Rôle owner refusé à l'ajout -> 400
        another_user = User.objects.create_user(
            username="second_candidate",
            email="second@travelhub.com",
            password="Password123!",
        )
        self.assertEqual(
            self.client.post(parts_url, {"user_id": another_user.id, "role": "owner"}).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Doublon refusé -> 400
        self.assertEqual(
            self.client.post(parts_url, {"user_id": new_user.id, "role": "editor"}).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Retrait du propriétaire refusé -> 400
        owner_part_url = reverse("trip-participant-detail", args=[self.trip.pk, self.owner.id])
        self.assertEqual(self.client.delete(owner_part_url).status_code, status.HTTP_400_BAD_REQUEST)

        # Retrait d'un participant par le propriétaire -> 204
        part_url = reverse("trip-participant-detail", args=[self.trip.pk, new_user.id])
        self.assertEqual(self.client.delete(part_url).status_code, status.HTTP_204_NO_CONTENT)
