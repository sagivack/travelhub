"""
Routage DRF (DefaultRouter) pour les voyages, destinations et activités.
Conforme à la section 9 de TRAVELHUB_SPEC.md.
"""

from rest_framework.routers import DefaultRouter

from trips.views import ActivityViewSet, DestinationViewSet, TripViewSet

router = DefaultRouter()
router.register(r"trips", TripViewSet, basename="trip")
router.register(r"destinations", DestinationViewSet, basename="destination")
router.register(r"activities", ActivityViewSet, basename="activity")

urlpatterns = router.urls
