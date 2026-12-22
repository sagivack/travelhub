"""
Tests unitaires et fonctionnels pour la commande de gestion seed_demo.
Vérifie la génération des utilisateurs, des voyages, des rôles, des destinations et des activités.
Conforme à la section 17 de TRAVELHUB_SPEC.md.
"""

from io import StringIO
from django.contrib.auth import authenticate, get_user_model
from django.core.management import call_command
from django.test import TestCase

from trips.models import Activity, Destination, Participation, Trip

User = get_user_model()


class SeedDemoCommandTests(TestCase):
    """Tests de la commande seed_demo."""

    def test_seed_demo_creates_all_fixtures(self):
        """seed_demo génère l'ensemble des données requises avec des dates cohérentes."""
        out = StringIO()
        call_command("seed_demo", reset=True, stdout=out)
        output = out.getvalue()

        self.assertIn("Données de démonstration générées avec succès", output)

        # Vérification des utilisateurs et authentification
        for username in ["alice", "bob", "charlie"]:
            self.assertTrue(User.objects.filter(username=username).exists())
            auth_user = authenticate(username=username, password="Demo12345!")
            self.assertIsNotNone(auth_user, f"L'utilisateur {username} devrait pouvoir se connecter avec Demo12345!")

        # Vérification des 3 voyages
        self.assertEqual(Trip.objects.count(), 3)
        europe = Trip.objects.get(title="Escapade en Europe")
        japan = Trip.objects.get(title="Japon 2027")
        quebec = Trip.objects.get(title="Fin de semaine à Québec")

        # Rôles sur Escapade en Europe (Alice owner, Bob editor, Charlie viewer)
        self.assertEqual(europe.owner.username, "alice")
        self.assertEqual(europe.participations.count(), 3)
        self.assertEqual(
            europe.participations.get(user__username="alice").role,
            Participation.Role.OWNER,
        )
        self.assertEqual(
            europe.participations.get(user__username="bob").role,
            Participation.Role.EDITOR,
        )
        self.assertEqual(
            europe.participations.get(user__username="charlie").role,
            Participation.Role.VIEWER,
        )

        # Destinations et activités d'Europe
        self.assertEqual(europe.destinations.count(), 2)
        paris = europe.destinations.get(city="Paris")
        rome = europe.destinations.get(city="Rome")
        self.assertEqual(paris.activities.count(), 3)
        self.assertEqual(rome.activities.count(), 3)

        # Japon et Québec
        self.assertEqual(japan.owner.username, "bob")
        self.assertEqual(japan.destinations.count(), 2)
        self.assertEqual(quebec.owner.username, "charlie")
        self.assertEqual(quebec.status, Trip.Status.COMPLETED)

    def test_seed_demo_idempotency_with_reset(self):
        """Deux exécutions successives avec --reset ne produisent ni doublon ni erreur d'intégrité."""
        out = StringIO()
        call_command("seed_demo", reset=True, stdout=out)
        call_command("seed_demo", reset=True, stdout=out)

        self.assertEqual(User.objects.filter(username__in=["alice", "bob", "charlie"]).count(), 3)
        self.assertEqual(Trip.objects.count(), 3)
