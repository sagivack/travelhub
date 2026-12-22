"""
Validateurs métier partagés pour l'application trips.
Conformes aux règles V1 à V10 de la section 7 de TRAVELHUB_SPEC.md.
Ces fonctions lèvent django.core.exceptions.ValidationError avec un dictionnaire {champ: message}
et sont réutilisées par les modèles (clean), les serializers DRF et les mutations GraphQL.
"""

from decimal import Decimal
from django.core.exceptions import NON_FIELD_ERRORS, ValidationError


def validate_not_blank(value: str, field_name: str = "title"):
    """
    Règle V1 : title, city, country, name non vides après strip().
    """
    if value is None or not str(value).strip():
        raise ValidationError({field_name: "Ce champ ne peut pas être vide."})


def validate_trip_dates(start_date, end_date):
    """
    Règle V2 : trip.end_date >= trip.start_date.
    """
    if start_date and end_date and end_date < start_date:
        raise ValidationError({
            "end_date": "La date de fin doit être postérieure ou égale à la date de début."
        })


def validate_destination_dates(arrival_date, departure_date):
    """
    Règle V3 : destination.departure_date >= destination.arrival_date.
    """
    if arrival_date and departure_date and departure_date < arrival_date:
        raise ValidationError({
            "departure_date": "La date de départ doit être postérieure ou égale à la date d'arrivée."
        })


def validate_destination_within_trip(arrival_date, departure_date, trip):
    """
    Règle V4 : Les dates de la destination doivent être comprises dans celles du voyage.
    """
    if not trip or not arrival_date or not departure_date:
        return

    trip_start = trip.start_date
    trip_end = trip.end_date

    errors = {}
    if trip_start and arrival_date < trip_start:
        errors["arrival_date"] = (
            f"Les dates de la destination doivent être comprises entre le "
            f"{trip_start.strftime('%d/%m/%Y')} et le {trip_end.strftime('%d/%m/%Y')}."
        )
    if trip_end and departure_date > trip_end:
        errors["departure_date"] = (
            f"Les dates de la destination doivent être comprises entre le "
            f"{trip_start.strftime('%d/%m/%Y')} et le {trip_end.strftime('%d/%m/%Y')}."
        )

    if errors:
        raise ValidationError(errors)


def validate_destination_no_overlap(destination_instance, trip, arrival_date, departure_date):
    """
    Règle V5 : Deux destinations d'un même voyage ne se chevauchent pas.
    Le jour de transition est permis :
    chevauchement si a.arrival < b.departure ET a.departure > b.arrival.
    """
    if not trip or not arrival_date or not departure_date:
        return

    existing_destinations = trip.destinations.all()
    if destination_instance and destination_instance.pk:
        existing_destinations = existing_destinations.exclude(pk=destination_instance.pk)

    for other in existing_destinations:
        if arrival_date < other.departure_date and departure_date > other.arrival_date:
            raise ValidationError({
                "arrival_date": (
                    f"Cette destination chevauche « {other.city} » "
                    f"(du {other.arrival_date.strftime('%d/%m/%Y')} au {other.departure_date.strftime('%d/%m/%Y')})."
                )
            })


def validate_activity_within_destination(activity_date, destination):
    """
    Règle V6 : Date de l'activité comprise entre arrival_date et departure_date de sa destination.
    """
    if not destination or not activity_date:
        return

    dest_arrival = destination.arrival_date
    dest_departure = destination.departure_date

    if (dest_arrival and activity_date < dest_arrival) or (dest_departure and activity_date > dest_departure):
        raise ValidationError({
            "date": "La date de l'activité doit être comprise entre l'arrivée et le départ de la destination."
        })


def validate_positive_cost(cost):
    """
    Règle V7 : cost >= 0.
    """
    if cost is not None:
        try:
            val = Decimal(str(cost))
            if val < Decimal("0"):
                raise ValidationError({"cost": "Le coût ne peut pas être négatif."})
        except (ValueError, TypeError):
            raise ValidationError({"cost": "Le coût doit être un nombre valide."})


def validate_trip_date_reduction(trip_instance, new_start_date, new_end_date):
    """
    Règle V8 : Modifier les dates d'un voyage ne doit pas exclure ses destinations existantes.
    """
    if not trip_instance or not trip_instance.pk:
        return

    destinations = trip_instance.destinations.all()
    for dest in destinations:
        if (new_start_date and dest.arrival_date < new_start_date) or (new_end_date and dest.departure_date > new_end_date):
            raise ValidationError({
                NON_FIELD_ERRORS: f"Impossible : la destination « {dest.city} » sortirait des dates du voyage."
            })


def validate_destination_date_reduction(dest_instance, new_arrival_date, new_departure_date):
    """
    Règle V9 : Modifier les dates d'une destination ne doit pas exclure ses activités existantes.
    """
    if not dest_instance or not dest_instance.pk:
        return

    activities = dest_instance.activities.all()
    for act in activities:
        if (new_arrival_date and act.date < new_arrival_date) or (new_departure_date and act.date > new_departure_date):
            raise ValidationError({
                NON_FIELD_ERRORS: f"Impossible : l'activité « {act.name} » sortirait des dates de la destination."
            })


def validate_immutable_field(instance, field_name, new_value):
    """
    Règle V10 : Une destination ne peut pas changer de voyage ;
    une activité ne peut pas changer de destination.
    """
    if instance and instance.pk:
        current_val = getattr(instance, field_name)
        if current_val is not None and new_value is not None:
            # Gérer ForeignKey (comparaison d'identifiants ou d'instances)
            curr_id = getattr(current_val, "pk", current_val)
            new_id = getattr(new_value, "pk", new_value)
            if curr_id != new_id:
                raise ValidationError({field_name: "Ce champ ne peut pas être modifié."})
