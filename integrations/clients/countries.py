"""
Client pour le service public Countries (API GraphQL).
Conforme aux sections 10.4 et 10.5 de TRAVELHUB_SPEC.md.
"""

import logging
from django.conf import settings
from django.core.cache import cache
import requests

from integrations.exceptions import CountryNotFoundError, ExternalServiceError

logger = logging.getLogger(__name__)

COUNTRIES_GRAPHQL_URL = "https://countries.trevorblades.com/graphql"

COUNTRY_QUERY = """
query PaysDestination($code: ID!) {
  country(code: $code) {
    code
    name
    native
    capital
    emoji
    currency
    continent {
      code
      name
    }
    languages {
      code
      name
      native
    }
  }
}
"""


def get_country_info(country_code: str) -> dict:
    """
    Récupère les informations géographiques et culturelles d'un pays via l'API GraphQL Countries.
    Résultat mis en cache 24 h (clé country:<code>).
    """
    clean_code = (country_code or "").strip().upper()
    if not clean_code:
        raise CountryNotFoundError("Code de pays non renseigné.")

    cache_key = f"country:{clean_code}"
    cached_data = cache.get(cache_key)
    if cached_data is not None:
        return cached_data

    payload = {
        "query": COUNTRY_QUERY,
        "variables": {"code": clean_code},
    }
    timeout = getattr(settings, "EXTERNAL_API_TIMEOUT", 5)

    try:
        response = requests.post(
            COUNTRIES_GRAPHQL_URL,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=timeout,
        )
        if response.status_code >= 500:
            raise ExternalServiceError(
                f"Le service Countries a retourné une erreur serveur ({response.status_code})."
            )
        response.raise_for_status()
        res_json = response.json()
    except (requests.Timeout, requests.ConnectionError) as exc:
        logger.error("Délai ou erreur de connexion à l'API Countries (%s): %s", clean_code, exc)
        raise ExternalServiceError("Le service Countries est temporairement inaccessible.") from exc
    except requests.RequestException as exc:
        logger.error("Erreur HTTP Countries pour %s: %s", clean_code, exc)
        raise ExternalServiceError("Erreur lors de la communication avec le service Countries.") from exc
    except ValueError as exc:
        logger.error("Réponse JSON invalide reçue de Countries API: %s", exc)
        raise ExternalServiceError("Données reçues de Countries invalides.") from exc

    if "errors" in res_json:
        logger.error("Erreurs GraphQL retournées par Countries: %s", res_json["errors"])
        raise ExternalServiceError("Erreur lors du traitement de la requête GraphQL par Countries.")

    data = res_json.get("data", {})
    country_data = data.get("country") if data else None

    if not country_data:
        raise CountryNotFoundError(f"Aucun pays trouvé pour le code « {clean_code} ».")

    # Transformation des monnaies (support de plusieurs devises séparées par des virgules)
    raw_currency = country_data.get("currency") or ""
    currencies = [c.strip() for c in raw_currency.split(",") if c.strip()]

    # Transformation des langues
    languages_list = [
        lang.get("name")
        for lang in country_data.get("languages", [])
        if lang.get("name")
    ]

    # Continent
    continent_name = (
        country_data.get("continent", {}).get("name")
        if country_data.get("continent")
        else ""
    )

    result = {
        "code": country_data.get("code", clean_code),
        "name": country_data.get("name", ""),
        "native": country_data.get("native", ""),
        "capital": country_data.get("capital", ""),
        "emoji": country_data.get("emoji", ""),
        "continent": continent_name,
        "currencies": currencies,
        "languages": languages_list,
    }

    # Mise en cache 24 heures (86400 secondes)
    cache.set(cache_key, result, timeout=86400)
    return result
