"""
Client pour les services de l'API REST Open-Meteo (géocodage et prévisions météo).
Conforme aux sections 10.2, 10.3 et 10.5 de TRAVELHUB_SPEC.md.
"""

from datetime import date, timedelta
from decimal import Decimal
import logging
import unicodedata
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone
import requests

from integrations.exceptions import ExternalServiceError, LocationNotFoundError
from integrations.weather_codes import get_weather_description

logger = logging.getLogger(__name__)

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# Abréviations courantes qu'Open-Meteo ne renvoie jamais comme nom de pays
COUNTRY_ALIASES = {"usa": "us", "etats unis d'amerique": "us", "uk": "gb", "angleterre": "gb", "england": "gb"}


def _normalize_string(text: str) -> str:
    """Normalise une chaîne en minuscules et sans accents pour faciliter la comparaison."""
    if not text:
        return ""
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(c for c in normalized if not unicodedata.combining(c)).strip().lower()


def _search_city(clean_city: str, language: str) -> list[dict]:
    """Appelle le géocodage Open-Meteo ; les noms de pays sont renvoyés dans la langue demandée."""
    params = {
        "name": clean_city,
        "count": 10,
        "language": language,
        "format": "json",
    }
    timeout = getattr(settings, "EXTERNAL_API_TIMEOUT", 5)

    try:
        response = requests.get(GEOCODING_URL, params=params, timeout=timeout)
        if response.status_code >= 500:
            raise ExternalServiceError(
                f"Le service de géocodage Open-Meteo a retourné une erreur serveur ({response.status_code})."
            )
        response.raise_for_status()
        data = response.json()
    except (requests.Timeout, requests.ConnectionError) as exc:
        logger.error("Délai ou erreur de connexion lors du géocodage pour %s: %s", clean_city, exc)
        raise ExternalServiceError("Le service de géocodage Open-Meteo est temporairement indisponible.") from exc
    except requests.RequestException as exc:
        logger.error("Erreur HTTP lors du géocodage pour %s: %s", clean_city, exc)
        raise ExternalServiceError("Erreur lors de la communication avec le service de géocodage.") from exc
    except ValueError as exc:
        logger.error("Réponse JSON invalide reçue d'Open-Meteo géocodage: %s", exc)
        raise ExternalServiceError("Données de géocodage reçues invalides.") from exc

    return data.get("results") or []


def _match_country(results: list[dict], country: str) -> dict | None:
    """Retourne le premier résultat situé dans le pays indiqué (nom ou code ISO-2)."""
    wanted = _normalize_string(country).replace("-", " ")
    wanted = COUNTRY_ALIASES.get(wanted, wanted)
    for r in results:
        name = _normalize_string(r.get("country", "")).replace("-", " ")
        if wanted in (name, (r.get("country_code") or "").lower()):
            return r
    return None


def geocode(city: str, country: str = "", country_code: str = "") -> dict:
    """
    Interroge l'API de géocodage Open-Meteo pour obtenir les coordonnées géographiques d'une ville.
    Résultat mis en cache 24 h (clé geo:<city>:<country>).
    """
    clean_city = (city or "").strip()
    clean_country = (country or "").strip()
    clean_country_code = (country_code or "").strip().upper()

    if not clean_city:
        raise LocationNotFoundError("Le nom de la ville est requis pour le géocodage.")

    cache_key = f"geo:{_normalize_string(clean_city)}:{_normalize_string(clean_country)}"
    cached_data = cache.get(cache_key)
    if cached_data is not None:
        return cached_data

    results = _search_city(clean_city, "fr")
    if not results:
        raise LocationNotFoundError(f"Aucune localisation trouvée pour la ville « {clean_city} ».")

    # 1. Correspondance par country_code (si fourni)
    selected_result = None
    if clean_country_code:
        for r in results:
            if (r.get("country_code") or "").upper() == clean_country_code:
                selected_result = r
                break

    # 2. Correspondance par nom de pays (insensible à la casse et aux accents)
    if not selected_result and clean_country:
        selected_result = _match_country(results, clean_country)
        if not selected_result:
            # Pays peut-être saisi en anglais (« Japan ») : seconde recherche dans cette langue
            selected_result = _match_country(_search_city(clean_city, "en"), clean_country)
        if not selected_result:
            raise LocationNotFoundError(
                f"La ville « {clean_city} » est introuvable dans le pays « {clean_country} »."
            )

    # 3. Sans pays précisé, choisir le résultat le plus peuplé
    if not selected_result:
        selected_result = max(results, key=lambda x: x.get("population") or 0)

    formatted_result = {
        "name": selected_result.get("name", clean_city),
        "latitude": Decimal(str(selected_result.get("latitude"))),
        "longitude": Decimal(str(selected_result.get("longitude"))),
        "country": selected_result.get("country", clean_country),
        "country_code": (selected_result.get("country_code") or clean_country_code).upper(),
        "region": selected_result.get("admin1", ""),
        "timezone": selected_result.get("timezone", ""),
    }

    # Mise en cache 24 heures (86400 secondes)
    cache.set(cache_key, formatted_result, timeout=86400)
    return formatted_result


def get_weather_forecast(
    latitude: float | Decimal,
    longitude: float | Decimal,
    arrival_date: date | None = None,
    departure_date: date | None = None,
) -> dict:
    """
    Récupère les conditions actuelles et les prévisions météorologiques quotidiennes
    pour une destination via Open-Meteo.
    Résultat mis en cache 30 min (clé weather:<lat>:<lon>:<start>:<end>).
    """
    lat_f = float(latitude)
    lon_f = float(longitude)
    today = timezone.localdate()
    max_forecast_date = today + timedelta(days=15)  # 16 jours au total (J+0 à J+15)

    # Vérification de l'intersection du séjour avec la fenêtre de prévision
    forecast_available = False
    start_d = None
    end_d = None

    if arrival_date and departure_date:
        if departure_date >= today and arrival_date <= max_forecast_date:
            forecast_available = True
            start_d = max(arrival_date, today)
            end_d = min(departure_date, max_forecast_date)

    cache_key = f"weather:{lat_f:.4f}:{lon_f:.4f}:{start_d}:{end_d}"
    cached_data = cache.get(cache_key)
    if cached_data is not None:
        return cached_data

    params = {
        "latitude": lat_f,
        "longitude": lon_f,
        "timezone": "auto",
        "current": "temperature_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m",
    }

    if forecast_available and start_d and end_d:
        params["daily"] = "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max"
        params["start_date"] = start_d.isoformat()
        params["end_date"] = end_d.isoformat()

    timeout = getattr(settings, "EXTERNAL_API_TIMEOUT", 5)

    try:
        response = requests.get(FORECAST_URL, params=params, timeout=timeout)
        if response.status_code >= 500:
            raise ExternalServiceError(
                f"Le service météo Open-Meteo a retourné une erreur serveur ({response.status_code})."
            )
        response.raise_for_status()
        data = response.json()
    except (requests.Timeout, requests.ConnectionError) as exc:
        logger.error("Délai ou erreur de connexion Open-Meteo météo (%s, %s): %s", lat_f, lon_f, exc)
        raise ExternalServiceError("Le service météo Open-Meteo est temporairement inaccessible.") from exc
    except requests.RequestException as exc:
        logger.error("Erreur HTTP Open-Meteo météo: %s", exc)
        raise ExternalServiceError("Erreur lors de la communication avec le service météo.") from exc
    except ValueError as exc:
        logger.error("Réponse JSON invalide reçue d'Open-Meteo météo: %s", exc)
        raise ExternalServiceError("Données météo reçues invalides.") from exc

    # Extraction des conditions actuelles
    cur = data.get("current", {})
    w_code = cur.get("weather_code")
    current_data = {
        "temperature": cur.get("temperature_2m"),
        "apparent_temperature": cur.get("apparent_temperature"),
        "precipitation": cur.get("precipitation"),
        "wind_speed": cur.get("wind_speed_10m"),
        "weather_code": w_code,
        "description": get_weather_description(w_code),
    }

    # Extraction des prévisions quotidiennes
    daily_list = []
    if forecast_available and "daily" in data:
        daily_raw = data["daily"]
        times = daily_raw.get("time", [])
        w_codes = daily_raw.get("weather_code", [])
        t_mins = daily_raw.get("temperature_2m_min", [])
        t_maxs = daily_raw.get("temperature_2m_max", [])
        precips = daily_raw.get("precipitation_sum", [])
        winds = daily_raw.get("wind_speed_10m_max", [])

        for idx, day_str in enumerate(times):
            day_w_code = w_codes[idx] if idx < len(w_codes) else None
            daily_list.append({
                "date": day_str,
                "temperature_min": t_mins[idx] if idx < len(t_mins) else None,
                "temperature_max": t_maxs[idx] if idx < len(t_maxs) else None,
                "precipitation_sum": precips[idx] if idx < len(precips) else None,
                "wind_speed_max": winds[idx] if idx < len(winds) else None,
                "weather_code": day_w_code,
                "description": get_weather_description(day_w_code),
            })

    result = {
        "current": current_data,
        "forecast_available": forecast_available,
        "daily": daily_list,
        "units": {
            "temperature": "°C",
            "precipitation": "mm",
            "wind_speed": "km/h",
        },
        "message": (
            None
            if forecast_available
            else "Prévisions disponibles uniquement jusqu'à 16 jours à l'avance."
        ),
    }

    # Mise en cache 30 minutes (1800 secondes)
    cache.set(cache_key, result, timeout=1800)
    return result
