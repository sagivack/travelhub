"""
Vues pour l'authentification et les utilisateurs de TravelHub.
Conformes à la section 9.1 de TRAVELHUB_SPEC.md.
"""

from django.contrib.auth import get_user_model
from rest_framework import filters, generics, permissions, status
from rest_framework.response import Response

from accounts.serializers import (
    RegisterSerializer,
    UserSearchSerializer,
    UserSerializer,
)

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    """
    Point d'accès public pour l'inscription d'un nouvel utilisateur.
    POST /api/auth/register/
    """

    permission_classes = [permissions.AllowAny]
    serializer_class = RegisterSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        output_serializer = UserSerializer(user, context={"request": request})
        return Response(output_serializer.data, status=status.HTTP_201_CREATED)


class MeView(generics.RetrieveUpdateAPIView):
    """
    Point d'accès authentifié pour consulter et modifier son propre profil.
    GET /api/auth/me/
    PATCH /api/auth/me/
    """

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class UserSearchView(generics.ListAPIView):
    """
    Point d'accès authentifié pour rechercher des utilisateurs par nom ou nom d'utilisateur.
    GET /api/users/?search=
    N'affiche jamais l'email des autres utilisateurs.
    """

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = UserSearchSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["username", "first_name", "last_name"]

    def get_queryset(self):
        return User.objects.all().order_by("username")
