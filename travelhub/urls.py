"""
Configuration d'URL principale du projet TravelHub.
Conforme aux sections 9.6 et 14 (Phase 5) de TRAVELHUB_SPEC.md.
"""

from django.contrib import admin
from django.urls import include, path, re_path
from drf_yasg import openapi
from drf_yasg.views import get_schema_view
from rest_framework import permissions

from django.views.decorators.csrf import csrf_exempt
from travelhub.graphql_views import JWTGraphQLView

schema_view = get_schema_view(
    openapi.Info(
        title="TravelHub API",
        default_version="v1",
        description="Documentation interactive de l'API REST de TravelHub — Plateforme de planification et de gestion de voyages (INF37407).",
        contact=openapi.Contact(email="contact@travelhub.local"),
        license=openapi.License(name="BSD License"),
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("accounts.urls")),
    path("api/", include("trips.urls")),
    # Point d'accès GraphQL avec interface interactive GraphiQL
    path("graphql/", csrf_exempt(JWTGraphQLView.as_view(graphiql=True))),
    # Documentation interactive Swagger / OpenAPI (drf-yasg)
    re_path(
        r"^swagger(?P<format>\.json|\.yaml)$",
        schema_view.without_ui(cache_timeout=0),
        name="schema-json",
    ),
    path(
        "swagger/",
        schema_view.with_ui("swagger", cache_timeout=0),
        name="schema-swagger-ui",
    ),
    path(
        "redoc/",
        schema_view.with_ui("redoc", cache_timeout=0),
        name="schema-redoc",
    ),
]
