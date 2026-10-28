"""
Routage des points d'accès d'authentification et de gestion des utilisateurs.
Conforme à la section 9.1 de TRAVELHUB_SPEC.md.
"""

from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

from accounts.views import MeView, RegisterView, UserSearchView

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="auth-register"),
    path("auth/token/", TokenObtainPairView.as_view(), name="token-obtain-pair"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("auth/me/", MeView.as_view(), name="auth-me"),
    path("users/", UserSearchView.as_view(), name="users-search"),
]
