"""Tests de non-régression des corrections apportées au back-end pour le TP2."""

from datetime import date, datetime, timezone as dt_timezone
from decimal import Decimal
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from integrations.clients.open_meteo import geocode
from integrations.exceptions import LocationNotFoundError
from integrations.services import build_destination_details
from trips.models import Activity, Destination, Participation, Trip
from trips.services import create_trip

User = get_user_model()

KYOTO_FR = [
    {"name": "Kyoto", "latitude": 35, "longitude": 135, "country": "Japon", "country_code": "JP", "population": 10},
    {"name": "Kyoto", "latitude": 1, "longitude": 1, "country": "Autre", "country_code": "XX", "population": 99},
]
KYOTO_EN = [{**KYOTO_FR[0], "country": "Japan"}, {**KYOTO_FR[1], "country": "Other"}]


def fake_search(url, params, timeout):
    response = MagicMock(status_code=200)
    response.json.return_value = {"results": KYOTO_EN if params["language"] == "en" else KYOTO_FR}
    return response


class Tp2BaseTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user("alice", "a@a.co", "x")
        self.client = APIClient(raise_request_exception=False)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(self.user)}")
        self.trip = create_trip(
            owner=self.user, title="Japon", start_date=date(2027, 1, 1), end_date=date(2027, 1, 20)
        )
        self.tokyo = self._dest("Tokyo", 1, 5)
        self.kyoto = self._dest("Kyoto", 5, 9)

    def _dest(self, city, start, end):
        dest = Destination.objects.create(
            trip=self.trip, city=city, country="Japon", country_code="JP", latitude=1, longitude=1,
            region="R", timezone="Asia/Tokyo",
            arrival_date=date(2027, 1, start), departure_date=date(2027, 1, end),
        )
        Activity.objects.create(destination=dest, name="A", date=dest.arrival_date, cost=Decimal("9.00"))
        return dest


class RestCorrectionsTests(Tp2BaseTests):
    def test_country_filter_does_not_multiply_total(self):
        res = self.client.get("/api/trips/", {"country": "japon"})
        self.assertEqual(res.data["results"][0]["total_cost"], "18.00")

    def test_nested_destination_totals(self):
        dest = self.client.get(f"/api/trips/{self.trip.id}/").data["destinations"][0]
        self.assertEqual((dest["activity_count"], dest["total_cost"]), (1, "9.00"))

    def test_changing_city_clears_location(self):
        res = self.client.patch(f"/api/destinations/{self.tokyo.id}/", {"city": "Osaka"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertIsNone(res.data["latitude"])
        self.assertEqual(res.data["country_code"], "")

    def test_changing_notes_keeps_location(self):
        res = self.client.patch(f"/api/destinations/{self.tokyo.id}/", {"notes": "ok"}, format="json")
        self.assertEqual(res.data["country_code"], "JP")

    def test_very_large_total_is_displayed(self):
        Activity.objects.update(cost=Decimal("99999999.99"))
        for url in ("/api/trips/", f"/api/trips/{self.trip.id}/", "/api/destinations/"):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_duplicate_response_has_real_totals(self):
        res = self.client.post(f"/api/trips/{self.trip.id}/duplicate/", {}, format="json")
        self.assertEqual((res.data["destination_count"], res.data["total_cost"]), (2, "18.00"))

    def test_duplicate_long_title_and_far_date(self):
        Trip.objects.filter(pk=self.trip.pk).update(title="T" * 150)
        url = f"/api/trips/{self.trip.id}/duplicate/"
        self.assertEqual(self.client.post(url, {}, format="json").status_code, 201)
        res = self.client.post(url, {"start_date": "9999-12-30"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_invalid_parent_returns_400(self):
        for url, body in (
            ("/api/destinations/", {"trip": "abc"}), ("/api/destinations/", {"trip": [1]}),
            ("/api/destinations/", [1]), ("/api/activities/", {"destination": "abc"}),
        ):
            self.assertEqual(self.client.post(url, body, format="json").status_code, 400, body)

    def test_upcoming_uses_local_date(self):
        # 2 janvier 1 h 30 UTC = 1er janvier 20 h 30 à Toronto
        with patch("django.utils.timezone.now", return_value=datetime(2027, 1, 2, 1, 30, tzinfo=dt_timezone.utc)):
            self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(self.user)}")
            self.client.force_authenticate(self.user)
            res = self.client.get("/api/trips/", {"upcoming": "true"})
        self.assertEqual(res.data["count"], 1)

    def test_trip_image_url(self):
        url = f"/api/trips/{self.trip.id}/"
        ok = self.client.patch(url, {"image_url": "https://x.supabase.co/i.png"}, format="json")
        self.assertEqual(ok.data["image_url"], "https://x.supabase.co/i.png")
        bad = self.client.patch(url, {"image_url": "javascript:alert(1)"}, format="json")
        self.assertEqual(bad.status_code, 400)


class IntegrationCorrectionsTests(Tp2BaseTests):
    @patch("integrations.clients.open_meteo.requests.get", side_effect=fake_search)
    def test_country_in_english(self, _):
        self.assertEqual(geocode("Kyoto", "Japan")["country_code"], "JP")

    @patch("integrations.clients.open_meteo.requests.get", side_effect=fake_search)
    def test_unknown_country_is_not_guessed(self, _):
        with self.assertRaises(LocationNotFoundError):
            geocode("Kyoto", "Atlantide")

    @patch("integrations.services.get_country_info", return_value={})
    @patch("integrations.services.get_weather_forecast", return_value={})
    def test_region_and_timezone_are_kept(self, *_):
        data = build_destination_details(self.tokyo)["geolocation"]["data"]
        self.assertEqual((data["region"], data["timezone"]), ("R", "Asia/Tokyo"))


class GraphQLCorrectionsTests(Tp2BaseTests):
    def test_constant_number_of_queries(self):
        query = "{trips{myRole totalCost owner{username} destinations{totalCost activities{name}} participations{user{username}}}}"

        def count():
            with CaptureQueriesContext(connection) as ctx:
                res = self.client.post("/graphql/", {"query": query}, format="json")
            self.assertNotIn("errors", res.json())
            return len(ctx)

        before = count()
        for i in range(5):
            create_trip(owner=self.user, title=f"t{i}", start_date=date(2027, 2, 1), end_date=date(2027, 2, 2))
        self.assertEqual(count(), before)


class AdminCorrectionsTests(Tp2BaseTests):
    def setUp(self):
        super().setUp()
        self.admin = User.objects.create_superuser("root", "r@r.co", "x")
        self.client = self.client_class()
        self.client.force_login(self.admin)

    def _data(self, dests=(), **extra):
        data = {"title": "Admin", "owner": self.user.id, "start_date": "2027-01-01", "end_date": "2027-01-10",
                "status": "planned", "description": "", "image_url": ""}
        for prefix, total in (("participations", 0), ("destinations", len(dests))):
            data |= {f"{prefix}-TOTAL_FORMS": total, f"{prefix}-INITIAL_FORMS": 0}
        for i, (city, start, end) in enumerate(dests):
            data |= {f"destinations-{i}-city": city, f"destinations-{i}-country": "X",
                     f"destinations-{i}-arrival_date": start, f"destinations-{i}-departure_date": end}
        return data | extra

    def test_owner_participation_created_and_transferred(self):
        self.client.post("/admin/trips/trip/add/", self._data())
        trip = Trip.objects.get(title="Admin")
        self.assertEqual(trip.participations.get().role, Participation.Role.OWNER)
        self.client.post(f"/admin/trips/trip/{trip.id}/change/", self._data(owner=self.admin.id))
        roles = dict(trip.participations.values_list("user__username", "role"))
        self.assertEqual(roles, {"alice": "editor", "root": "owner"})

    def test_shrinking_trip_shows_error(self):
        res = self.client.post(f"/admin/trips/trip/{self.trip.id}/change/", self._data(end_date="2027-01-02"))
        self.assertContains(res, "sortirait des dates du voyage")

    def test_inline_destinations_validated_on_new_trip(self):
        for dests in ([("Lima", "2027-05-01", "2027-05-03")],
                      [("A", "2027-01-01", "2027-01-05"), ("B", "2027-01-03", "2027-01-06")]):
            self.assertEqual(self.client.post("/admin/trips/trip/add/", self._data(dests)).status_code, 200)
        self.assertFalse(Trip.objects.filter(title="Admin").exists())

    def test_extending_trip_with_new_destination(self):
        data = self._data([("Osaka", "2027-01-22", "2027-01-24")], end_date="2027-01-25")
        res = self.client.post(f"/admin/trips/trip/{self.trip.id}/change/", data)
        self.assertEqual(res.status_code, 302)
