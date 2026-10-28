import graphene


class Query(graphene.ObjectType):
    hello = graphene.String(default_value="TravelHub API")


schema = graphene.Schema(query=Query)
