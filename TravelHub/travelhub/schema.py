"""
Schéma GraphQL racine du projet TravelHub.
Combine les requêtes et mutations des applications accounts et trips.
Conforme à la section 12 de TRAVELHUB_SPEC.md.
"""

import graphene

import accounts.schema
import trips.schema


class Query(accounts.schema.Query, trips.schema.Query, graphene.ObjectType):
    """Point d'entrée racine pour toutes les requêtes GraphQL."""

    pass


class Mutation(trips.schema.Mutation, graphene.ObjectType):
    """Point d'entrée racine pour toutes les mutations GraphQL."""

    pass


schema = graphene.Schema(query=Query, mutation=Mutation)
