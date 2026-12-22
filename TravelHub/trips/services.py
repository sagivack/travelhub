"""
Services métier et opérations transactionnelles pour l'application trips.
Conformes à la section 9.5 de TRAVELHUB_SPEC.md.
Toutes les opérations sensibles sont enveloppées dans @transaction.atomic pour garantir
la cohérence de la base de données (rollback automatique en cas d'erreur).
"""

from datetime import date, timedelta
from django.db import transaction

from trips.models import Activity, Destination, Participation, Trip


@transaction.atomic
def create_trip(owner, **data) -> Trip:
    """
    Crée un nouveau voyage et associe automatiquement le créateur comme propriétaire
    au sein de la même transaction.

    Si la création de la participation échoue (ex. violation de contrainte),
    le voyage n'est pas enregistré en base de données.
    """
    trip = Trip.objects.create(owner=owner, **data)
    Participation.objects.create(
        trip=trip,
        user=owner,
        role=Participation.Role.OWNER,
    )
    return trip


@transaction.atomic
def duplicate_trip(
    trip: Trip,
    new_owner,
    title: str | None = None,
    start_date: date | None = None,
) -> Trip:
    """
    Duplique un voyage existant, ses destinations et l'ensemble de leurs activités.

    - Le nouveau voyage appartient au demandeur (new_owner) avec une participation 'owner'.
    - Si une nouvelle start_date est spécifiée, toutes les dates du voyage, des destinations
      et des activités sont décalées du même intervalle calendaire.
    - Si une exception survient à n'importe quelle étape de la copie, TOUT est annulé (rollback).
    """
    # Calcul du décalage temporel si une nouvelle date de départ est fournie
    if start_date is not None and trip.start_date:
        delta = start_date - trip.start_date
        new_start = start_date
        new_end = trip.end_date + delta
    else:
        delta = timedelta(0)
        new_start = trip.start_date
        new_end = trip.end_date

    new_title = title.strip() if title and title.strip() else f"Copie de {trip.title}"[:150]

    # 1. Création de la copie du voyage
    new_trip = Trip.objects.create(
        owner=new_owner,
        title=new_title,
        description=trip.description,
        start_date=new_start,
        end_date=new_end,
        status=Trip.Status.PLANNED,
    )

    # 2. Création de la participation 'owner' pour le nouveau propriétaire
    Participation.objects.create(
        trip=new_trip,
        user=new_owner,
        role=Participation.Role.OWNER,
    )

    # 3. Duplication des destinations et de leurs activités associées
    for dest in trip.destinations.all():
        new_dest = Destination.objects.create(
            trip=new_trip,
            city=dest.city,
            country=dest.country,
            country_code=dest.country_code,
            latitude=dest.latitude,
            longitude=dest.longitude,
            region=dest.region,
            timezone=dest.timezone,
            arrival_date=dest.arrival_date + delta,
            departure_date=dest.departure_date + delta,
            notes=dest.notes,
        )

        for act in dest.activities.all():
            Activity.objects.create(
                destination=new_dest,
                name=act.name,
                description=act.description,
                category=act.category,
                date=act.date + delta,
                start_time=act.start_time,
                cost=act.cost,
            )

    return new_trip


@transaction.atomic
def sync_owner_participation(trip: Trip):
    """
    Aligne les participations sur trip.owner (utilisé par Django Admin).
    L'ancien propriétaire éventuel devient éditeur.
    """
    Participation.objects.filter(trip=trip, role=Participation.Role.OWNER).exclude(
        user_id=trip.owner_id
    ).update(role=Participation.Role.EDITOR)
    Participation.objects.update_or_create(
        trip=trip,
        user_id=trip.owner_id,
        defaults={"role": Participation.Role.OWNER},
    )
