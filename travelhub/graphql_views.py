"""
Vue GraphQL personnalisée avec authentification JWT SimpleJWT.
Conforme à la section 12.1 de TRAVELHUB_SPEC.md.
"""

from functools import wraps
from django.views.decorators.csrf import csrf_exempt
from graphene_django.views import GraphQLView
from graphql import GraphQLError
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import TokenError


class JWTGraphQLView(GraphQLView):
    """
    Vue GraphQL qui identifie l'utilisateur à partir du JWT de l'en-tête Authorization.
    Injecte request.user si le jeton est valide ; sinon l'utilisateur reste anonyme.
    """

    def dispatch(self, request, *args, **kwargs):
        try:
            result = JWTAuthentication().authenticate(request)
        except (AuthenticationFailed, TokenError):
            result = None
        if result is not None:
            request.user, _ = result
        return super().dispatch(request, *args, **kwargs)


def login_required(func):
    """
    Décorateur pour les résolveurs GraphQL exigeant une authentification active.
    Lève une GraphQLError en français si l'utilisateur est anonyme.
    """

    @wraps(func)
    def wrapper(root, info, *args, **kwargs):
        user = getattr(info.context, "user", None)
        if not user or not user.is_authenticated:
            raise GraphQLError("Authentification requise.")
        return func(root, info, *args, **kwargs)

    return wrapper
