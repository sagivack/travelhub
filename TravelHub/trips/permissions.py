"""
Permissions personnalisées pour le contrôle d'accès aux voyages, destinations et activités.
Conformes à la section 8 de TRAVELHUB_SPEC.md.
"""

from rest_framework.permissions import SAFE_METHODS, BasePermission

from trips.models import Activity, Destination, Participation, Trip


def get_trip_role(user, trip: Trip) -> str | None:
    """
    Retourne le rôle de l'utilisateur dans le voyage donné ('owner', 'editor', 'viewer')
    ou None s'il n'est pas participant ou non authentifié.
    Fonction utilitaire partagée entre l'API REST et l'API GraphQL.
    """
    if not user or not user.is_authenticated or not trip:
        return None
    return (
        Participation.objects.filter(trip=trip, user=user)
        .values_list("role", flat=True)
        .first()
    )


class IsTripOwner(BasePermission):
    """
    Permission pour les opérations sur un voyage (Trip).
    - Méthodes sûres (GET, HEAD, OPTIONS) : accordées à tout participant (owner, editor, viewer).
    - Méthodes de modification / suppression (PUT, PATCH, DELETE) : réservées au propriétaire ('owner').
    """

    def has_object_permission(self, request, view, obj):
        if not isinstance(obj, Trip):
            return False
        role = get_trip_role(request.user, obj)
        if role is None:
            return False
        if request.method in SAFE_METHODS:
            return True
        return role == Participation.Role.OWNER


class CanEditTripContent(BasePermission):
    """
    Permission pour les contenus d'un voyage (Destination ou Activity).
    - Méthodes sûres : accordées à tout participant au voyage.
    - Méthodes de modification / suppression : accordées au propriétaire ('owner') et aux éditeurs ('editor').
    """

    def has_object_permission(self, request, view, obj):
        if isinstance(obj, Destination):
            trip = obj.trip
        elif isinstance(obj, Activity):
            trip = obj.destination.trip
        else:
            return False

        role = get_trip_role(request.user, trip)
        if role is None:
            return False
        if request.method in SAFE_METHODS:
            return True
        return role in (Participation.Role.OWNER, Participation.Role.EDITOR)
