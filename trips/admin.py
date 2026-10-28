"""
Interface d'administration Django pour l'application trips.
Conforme à la section 13 de TRAVELHUB_SPEC.md.
"""

from django.contrib import admin
from django.db.models import Count

from trips.models import Activity, Destination, Participation, Trip

# Personnalisation des titres de l'interface d'administration
admin.site.site_header = "Administration TravelHub"
admin.site.site_title = "TravelHub Admin"
admin.site.index_title = "Gestion de la plateforme TravelHub"


class ParticipationInline(admin.TabularInline):
    """Inline pour afficher et gérer les participants au sein du voyage."""
    model = Participation
    extra = 0
    autocomplete_fields = ["user"]


class DestinationInline(admin.TabularInline):
    """Inline pour afficher et gérer les destinations au sein du voyage."""
    model = Destination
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
    readonly_fields = ("latitude", "longitude", "country_code")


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
