from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Modèle utilisateur personnalisé avec adresse courriel unique.
    Utilisé comme AUTH_USER_MODEL conformément aux spécifications TravelHub.
    """
    email = models.EmailField("courriel", unique=True)

    def __str__(self):
        return self.username
