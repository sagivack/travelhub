"""
Schéma GraphQL pour l'application accounts (types et requêtes utilisateur).
Conforme aux sections 12.2 et 12.3 de TRAVELHUB_SPEC.md.
"""

from django.contrib.auth import get_user_model
import graphene
from graphene_django import DjangoObjectType

from travelhub.graphql_views import login_required

User = get_user_model()


class UserType(DjangoObjectType):
    """
    Type GraphQL représentant un utilisateur de TravelHub.
    Sécurité : n'expose jamais le mot de passe ; le courriel n'est visible que pour le profil personnel (me) ou un administrateur.
    """

    email = graphene.String()

    class Meta:
        model = User
        fields = ("id", "username", "first_name", "last_name", "date_joined")

    def resolve_email(self, info):
        user = getattr(info.context, "user", None)
        if user and user.is_authenticated and (user == self or user.is_staff):
            return self.email
        return None


class Query(graphene.ObjectType):
    """Requêtes GraphQL du domaine utilisateur."""

    me = graphene.Field(
        UserType,
        description="Profil complet de l'utilisateur actuellement authentifié.",
    )

    @login_required
    def resolve_me(self, info):
        return info.context.user
