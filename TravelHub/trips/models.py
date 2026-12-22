"""
Modèles de données pour l'application trips : Trip, Participation, Destination, Activity.
Conformes aux sections 6 et 7 de TRAVELHUB_SPEC.md.
"""

from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q

from trips.validators import (
    validate_activity_within_destination,
    validate_destination_date_reduction,
    validate_destination_dates,
    validate_destination_no_overlap,
    validate_destination_within_trip,
    validate_immutable_field,
    validate_not_blank,
    validate_positive_cost,
    validate_trip_date_reduction,
    validate_trip_dates,
)


class Trip(models.Model):
    """
    Représente un voyage planifié ou réalisé par un utilisateur.
    Possède un propriétaire unique et des participants via la table intermédiaire Participation.
    """

    class Status(models.TextChoices):
        PLANNED = "planned", "Planifié"
        CONFIRMED = "confirmed", "Confirmé"
        IN_PROGRESS = "in_progress", "En cours"
        COMPLETED = "completed", "Terminé"
        CANCELLED = "cancelled", "Annulé"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="owned_trips",
        verbose_name="Propriétaire",
    )
    title = models.CharField("Titre", max_length=150)
    description = models.TextField("Description", blank=True)
    start_date = models.DateField("Date de début")
    end_date = models.DateField("Date de fin")
    status = models.CharField(
        "Statut",
        max_length=20,
        choices=Status.choices,
        default=Status.PLANNED,
    )
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through="Participation",
        related_name="trips",
        verbose_name="Participants",
    )
    image_url = models.URLField(
        "URL de l'image",
        max_length=500,
        blank=True,
        help_text="Adresse publique de l'image stockée dans Supabase Storage",
    )
    created_at = models.DateTimeField("Date de création", auto_now_add=True)
    updated_at = models.DateTimeField("Dernière mise à jour", auto_now=True)

    class Meta:
        verbose_name = "Voyage"
        verbose_name_plural = "Voyages"
        ordering = ["start_date"]
        constraints = [
            models.CheckConstraint(
                condition=Q(end_date__gte=F("start_date")),
                name="trip_end_after_start",
            )
        ]

    @property
    def duration_days(self) -> int:
        """Calcul de la durée totale du voyage en jours calendaires (inclusif)."""
        if self.start_date and self.end_date:
            return (self.end_date - self.start_date).days + 1
        return 0

    def clean(self):
        super().clean()
        validate_not_blank(self.title, "title")
        validate_trip_dates(self.start_date, self.end_date)
        validate_trip_date_reduction(self, self.start_date, self.end_date)

    def __str__(self):
        return self.title


class Participation(models.Model):
    """
    Table intermédiaire représentant la participation d'un utilisateur à un voyage avec un rôle précis.
    """

    class Role(models.TextChoices):
        OWNER = "owner", "Propriétaire"
        EDITOR = "editor", "Éditeur"
        VIEWER = "viewer", "Lecteur"

    trip = models.ForeignKey(
        Trip,
        on_delete=models.CASCADE,
        related_name="participations",
        verbose_name="Voyage",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="participations",
        verbose_name="Utilisateur",
    )
    role = models.CharField(
        "Rôle",
        max_length=20,
        choices=Role.choices,
        default=Role.VIEWER,
    )
    joined_at = models.DateTimeField("Date d'adhésion", auto_now_add=True)

    class Meta:
        verbose_name = "Participation"
        verbose_name_plural = "Participations"
        ordering = ["joined_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["trip", "user"],
                name="unique_participation",
            ),
            models.UniqueConstraint(
                fields=["trip"],
                condition=Q(role="owner"),
                name="one_owner_per_trip",
            ),
        ]

    def clean(self):
        super().clean()
        # Vérification d'unicité du rôle owner au niveau modèle (Django Admin)
        if self.role == self.Role.OWNER and self.trip_id:
            existing_owner = Participation.objects.filter(
                trip_id=self.trip_id, role=self.Role.OWNER
            )
            if self.pk:
                existing_owner = existing_owner.exclude(pk=self.pk)
            if existing_owner.exists():
                raise ValidationError({
                    "role": "Ce voyage possède déjà un propriétaire."
                })

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()}) - {self.trip.title}"


class Destination(models.Model):
    """
    Représente une étape / ville visitée au sein d'un voyage.
    """

    trip = models.ForeignKey(
        Trip,
        on_delete=models.CASCADE,
        related_name="destinations",
        verbose_name="Voyage",
    )
    city = models.CharField("Ville", max_length=100)
    country = models.CharField("Pays", max_length=100)
    country_code = models.CharField(
        "Code pays ISO-2",
        max_length=2,
        blank=True,
        help_text="Rempli automatiquement par le géocodage Open-Meteo",
    )
    latitude = models.DecimalField(
        "Latitude",
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    longitude = models.DecimalField(
        "Longitude",
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    region = models.CharField("Région", max_length=150, blank=True)
    timezone = models.CharField("Fuseau horaire", max_length=64, blank=True)
    arrival_date = models.DateField("Date d'arrivée")
    departure_date = models.DateField("Date de départ")
    notes = models.TextField("Notes", blank=True)
    created_at = models.DateTimeField("Date de création", auto_now_add=True)

    class Meta:
        verbose_name = "Destination"
        verbose_name_plural = "Destinations"
        ordering = ["arrival_date"]
        constraints = [
            models.CheckConstraint(
                condition=Q(departure_date__gte=F("arrival_date")),
                name="destination_departure_after_arrival",
            )
        ]

    def clean(self):
        super().clean()
        validate_not_blank(self.city, "city")
        validate_not_blank(self.country, "country")
        validate_destination_dates(self.arrival_date, self.departure_date)

        if self.trip_id:
            validate_destination_within_trip(self.arrival_date, self.departure_date, self.trip)
            validate_destination_no_overlap(self, self.trip, self.arrival_date, self.departure_date)

        validate_destination_date_reduction(self, self.arrival_date, self.departure_date)

        if self.pk:
            orig = Destination.objects.filter(pk=self.pk).values("trip_id").first()
            if orig and orig["trip_id"] != self.trip_id:
                validate_immutable_field(self, "trip", self.trip)

    def save(self, *args, **kwargs):
        """
        Si la ville ou le pays change, l'ancienne localisation ne vaut plus rien :
        on l'efface pour qu'un nouveau géocodage soit fait à la prochaine consultation.
        """
        if self.pk and kwargs.get("update_fields") is None:
            orig = Destination.objects.filter(pk=self.pk).values("city", "country").first()
            if orig and (orig["city"], orig["country"]) != (self.city, self.country):
                self.latitude = None
                self.longitude = None
                self.country_code = ""
                self.region = ""
                self.timezone = ""
        super().save(*args, **kwargs)

    def apply_geocoding(self, geo: dict):
        """Enregistre le résultat du géocodage Open-Meteo dans la destination."""
        self.latitude = geo["latitude"]
        self.longitude = geo["longitude"]
        self.country_code = geo["country_code"]
        self.region = (geo.get("region") or "")[:150]
        self.timezone = (geo.get("timezone") or "")[:64]
        self.save(
            update_fields=["latitude", "longitude", "country_code", "region", "timezone"]
        )

    def __str__(self):
        return f"{self.city}, {self.country}"


class Activity(models.Model):
    """
    Représente une activité planifiée au sein d'une destination.
    """

    class Category(models.TextChoices):
        CULTURE = "culture", "Culture"
        NATURE = "nature", "Nature"
        FOOD = "food", "Gastronomie"
        SPORT = "sport", "Sport"
        LEISURE = "leisure", "Loisirs"
        TRANSPORT = "transport", "Transport"
        LODGING = "lodging", "Hébergement"
        OTHER = "other", "Autre"

    destination = models.ForeignKey(
        Destination,
        on_delete=models.CASCADE,
        related_name="activities",
        verbose_name="Destination",
    )
    name = models.CharField("Nom", max_length=150)
    description = models.TextField("Description", blank=True)
    category = models.CharField(
        "Catégorie",
        max_length=20,
        choices=Category.choices,
        default=Category.OTHER,
    )
    date = models.DateField("Date")
    start_time = models.TimeField("Heure de début", null=True, blank=True)
    cost = models.DecimalField(
        "Coût",
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    created_at = models.DateTimeField("Date de création", auto_now_add=True)

    class Meta:
        verbose_name = "Activité"
        verbose_name_plural = "Activités"
        ordering = ["date", "start_time"]
        constraints = [
            models.CheckConstraint(
                condition=Q(cost__gte=0),
                name="activity_cost_positive",
            )
        ]

    def clean(self):
        super().clean()
        validate_not_blank(self.name, "name")
        if self.destination_id:
            validate_activity_within_destination(self.date, self.destination)
        validate_positive_cost(self.cost)

        if self.pk:
            orig = Activity.objects.filter(pk=self.pk).values("destination_id").first()
            if orig and orig["destination_id"] != self.destination_id:
                validate_immutable_field(self, "destination", self.destination)

    def __str__(self):
        return f"{self.name} ({self.get_category_display()})"
