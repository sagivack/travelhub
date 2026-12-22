"""
Interface d'administration Django pour l'application trips.
Conforme à la section 13 de TRAVELHUB_SPEC.md.
"""

from django.contrib import admin
from django.core.exceptions import ValidationError
from django.db.models import Count
from django.forms.models import BaseInlineFormSet

from trips.models import Activity, Destination, Participation, Trip
from trips.services import sync_owner_participation
from trips.validators import validate_destination_within_trip

# Personnalisation des titres de l'interface d'administration
admin.site.site_header = "Administration TravelHub"
admin.site.site_title = "TravelHub Admin"
admin.site.index_title = "Gestion de la plateforme TravelHub"


class ParticipationInline(admin.TabularInline):
    """Inline pour afficher et gérer les participants au sein du voyage."""
    model = Participation
    extra = 0
    autocomplete_fields = ["user"]


class DestinationFormSet(BaseInlineFormSet):
    """
    Valide les destinations saisies avec leur voyage, même si celui-ci n'est pas encore
    enregistré : dates comprises dans le voyage et absence de chevauchement.
    """

    def _construct_form(self, i, **kwargs):
        form = super()._construct_form(i, **kwargs)
        if self.instance.pk:
            # Le clean() du modèle doit voir les nouvelles dates du voyage, pas celles en base.
            form.instance.trip = self.instance
        return form

    def clean(self):
        super().clean()
        stays = []
        for form in self.forms:
            data = getattr(form, "cleaned_data", None) or {}
            arrival, departure = data.get("arrival_date"), data.get("departure_date")
            if data.get("DELETE") or not arrival or not departure:
                continue
            if self.instance.start_date and self.instance.end_date:
                try:
                    validate_destination_within_trip(arrival, departure, self.instance)
                except ValidationError as exc:
                    # Un formset n'accepte qu'une liste d'erreurs, pas un dictionnaire par champ
                    raise ValidationError(sorted(set(exc.messages))) from exc
            for city, other_arrival, other_departure in stays:
                if arrival < other_departure and departure > other_arrival:
                    raise ValidationError(f"« {data.get('city')} » chevauche « {city} ».")
            stays.append((data.get("city"), arrival, departure))


class DestinationInline(admin.TabularInline):
    """Inline pour afficher et gérer les destinations au sein du voyage."""
    model = Destination
    formset = DestinationFormSet
    extra = 0
    fields = ("city", "country", "arrival_date", "departure_date")


class ActivityInline(admin.TabularInline):
    """Inline pour afficher et gérer les activités au sein d'une destination."""
    model = Activity
    extra = 0
    fields = ("name", "category", "date", "start_time", "cost")


@admin.register(Trip)
class TripAdmin(admin.ModelAdmin):
    """
    Administration des voyages avec annotation du nombre de destinations,
    filtres avancés, inlines et action personnalisée.
    """
    list_display = (
        "title",
        "owner",
        "start_date",
        "end_date",
        "status",
        "destination_count",
    )
    list_filter = ("status", "start_date")
    search_fields = ("title", "owner__username", "destinations__city")
    date_hierarchy = "start_date"
    list_select_related = ("owner",)
    inlines = [ParticipationInline, DestinationInline]
    actions = ["mark_as_completed"]

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(destination_count=Count("destinations", distinct=True))

    @admin.display(description="Nb destinations", ordering="destination_count")
    def destination_count(self, obj):
        return getattr(obj, "destination_count", 0)

    def save_related(self, request, form, formsets, change):
        """Garantit que le propriétaire du voyage a toujours sa participation « owner »."""
        super().save_related(request, form, formsets, change)
        sync_owner_participation(form.instance)

    @admin.action(description="Marquer comme terminé")
    def mark_as_completed(self, request, queryset):
        """Passe le statut des voyages sélectionnés à COMPLETED."""
        updated = queryset.update(status=Trip.Status.COMPLETED)
        self.message_user(
            request,
            f"{updated} voyage(s) marqué(s) comme terminé(s)."
        )


@admin.register(Destination)
class DestinationAdmin(admin.ModelAdmin):
    """
    Administration des destinations avec inlines pour les activités
    et champs de géolocalisation en lecture seule.
    """
    list_display = ("city", "country", "trip", "arrival_date", "departure_date")
    list_filter = ("country",)
    search_fields = ("city", "country", "trip__title")
    inlines = [ActivityInline]
    readonly_fields = ("latitude", "longitude", "country_code", "region", "timezone")


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    """
    Administration des activités avec coût modifiable directement en liste.
    """
    list_display = ("name", "category", "date", "cost", "destination")
    list_filter = ("category", "date")
    search_fields = ("name", "description", "destination__city")
    list_editable = ("cost",)


@admin.register(Participation)
class ParticipationAdmin(admin.ModelAdmin):
    """
    Administration des participations aux voyages.
    """
    list_display = ("trip", "user", "role", "joined_at")
    list_filter = ("role",)
    search_fields = ("trip__title", "user__username")
