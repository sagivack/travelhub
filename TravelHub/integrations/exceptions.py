"""
Exceptions personnalisées pour les services externes de TravelHub.
Conformes à la section 10.1 de TRAVELHUB_SPEC.md.
"""


class ExternalServiceError(Exception):
    """Le service externe est inaccessible (délai dépassé, erreur réseau, réponse 5xx ou invalide)."""


class LocationNotFoundError(Exception):
    """Le géocodage ne trouve aucune ville correspondant à la destination."""


class CountryNotFoundError(Exception):
    """Le service Countries ne connaît pas le code de pays fourni."""
