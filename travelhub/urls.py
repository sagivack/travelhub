"""
Configuration d'URL principale du projet TravelHub.
Conforme à la section 9.6 de TRAVELHUB_SPEC.md.
"""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("accounts.urls")),
    path("api/", include("trips.urls")),
]
