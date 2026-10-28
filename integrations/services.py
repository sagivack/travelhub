"""
Service d'agrégation des données d'une destination.
Combine les données PostgreSQL internes avec Open-Meteo REST et Countries GraphQL.
Conforme à la section 11 de TRAVELHUB_SPEC.md.
"""

from decimal import Decimal
from django.db.models import Count, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone

from integrations.clients.countries import get_country_info
from integrations.clients.open_meteo import geocode, get_weather_forecast
from integrations.exceptions import (
    CountryNotFoundError,
    ExternalServiceError,
    LocationNotFoundError,
)
from trips.models import Activity, Destination


def build_destination_details(destination: Destination) -> dict:
    """
    Construit la réponse agrégée pour une destination donnée.
    - Données internes : destination, voyage parent, activités, budget par catégorie.
    - Géocodage : coordonne Open-Meteo et persiste latitude/longitude/country_code en base si absents.
    - Météo : conditions actuelles et prévisions sur la période du séjour.
    - Pays : données culturelles et administratives via Countries GraphQL.
    Chaque source externe est isolée avec son propre statut ('ok', 'not_found', 'unavailable').
    """
    trip = destination.trip

    # 1. Données internes et activités
    activities_qs = destination.activities.order_by("date", "start_time")
    activities_data = [
        {
            "id": act.id,
            "name": act.name,
            "description": act.description,
            "category": act.category,
            "category_label": act.get_category_display(),
            "date": act.date.isoformat(),
            "start_time": act.start_time.isoformat() if act.start_time else None,
            "cost": str(act.cost),
        }
        for act in activities_qs
    ]

    # Budget et répartition par catégorie
    by_category_qs = (
        destination.activities.values("category")
        .annotate(total=Sum("cost"), count=Count("id"))
        .order_by("-total")
    )
    category_dict = dict(Activity.Category.choices)
    by_category = [
        {
            "category": item["category"],
            "label": category_dict.get(item["category"], item["category"]),
            "total": str(item["total"] or Decimal("0.00")),
            "count": item["count"],
        }
        for item in by_category_qs
    ]

    total_cost_agg = destination.activities.aggregate(
        total=Coalesce(Sum("cost"), Decimal("0.00"))
    )["total"]

    # 2. Géocodage
    geo_status = "ok"
    geo_data = None
    geo_message = None

    needs_geocoding = (
        destination.latitude is None
        or destination.longitude is None
        or not destination.country_code
    )

    if needs_geocoding:
        try:
            geo_result = geocode(
                city=destination.city,
                country=destination.country,
                country_code=destination.country_code,
            )
            destination.latitude = geo_result["latitude"]
            destination.longitude = geo_result["longitude"]
            destination.country_code = geo_result["country_code"]
            destination.save(update_fields=["latitude", "longitude", "country_code"])

            geo_data = {
                "latitude": float(destination.latitude),
                "longitude": float(destination.longitude),
                "region": geo_result.get("region", ""),
                "timezone": geo_result.get("timezone", "UTC"),
            }
        except LocationNotFoundError as exc:
            geo_status = "not_found"
            geo_message = str(exc)
        except ExternalServiceError as exc:
            geo_status = "unavailable"
            geo_message = str(exc)
    else:
        geo_data = {
            "latitude": float(destination.latitude),
            "longitude": float(destination.longitude),
            "region": "",
            "timezone": "UTC",
        }

    # 3. Météo
    weather_status = "ok"
    weather_data = None
    weather_message = None

    if geo_status == "not_found":
        weather_status = "not_found"
        weather_message = "Météo indisponible : la destination n'a pas pu être localisée."
    elif geo_status == "unavailable":
        weather_status = "unavailable"
        weather_message = "Météo indisponible : le géocodage est temporairement inaccessible."
    else:
        try:
            w_res = get_weather_forecast(
                latitude=destination.latitude,
                longitude=destination.longitude,
                arrival_date=destination.arrival_date,
                departure_date=destination.departure_date,
            )
            weather_data = w_res
        except ExternalServiceError as exc:
            weather_status = "unavailable"
            weather_message = str(exc)

    # 4. Informations pays
    country_status = "ok"
    country_data = None
    country_message = None

    if not destination.country_code:
        country_status = "not_found"
        country_message = "Code de pays non renseigné ou non identifié."
    else:
        try:
            c_res = get_country_info(destination.country_code)
            country_data = c_res
        except CountryNotFoundError as exc:
            country_status = "not_found"
            country_message = str(exc)
        except ExternalServiceError as exc:
            country_status = "unavailable"
            country_message = str(exc)

    # Assemblage final
    return {
        "destination": {
            "id": destination.id,
            "city": destination.city,
            "country": destination.country,
            "country_code": destination.country_code,
            "arrival_date": destination.arrival_date.isoformat(),
            "departure_date": destination.departure_date.isoformat(),
            "notes": destination.notes,
            "trip": {
                "id": trip.id,
                "title": trip.title,
            },
        },
        "activities": activities_data,
        "budget": {
            "total_cost": str(total_cost_agg),
            "by_category": by_category,
        },
        "geolocation": {
            "status": geo_status,
            "data": geo_data,
            "message": geo_message,
        },
        "weather": {
            "status": weather_status,
            "data": weather_data,
            "message": weather_message,
        },
        "country": {
            "status": country_status,
            "data": country_data,
            "message": country_message,
        },
        "sources": {
            "internal": "PostgreSQL",
            "geolocation": "Open-Meteo Geocoding (REST)",
            "weather": "Open-Meteo Forecast (REST)",
            "country": "Countries API (GraphQL)",
        },
        "generated_at": timezone.now().isoformat(),
    }
