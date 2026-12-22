import "server-only";

import { cache } from "react";

import { apiFetch } from "@/lib/api/client";
import { type TripFilters, toQueryString } from "@/lib/trip-filters";
import type { TripInput } from "@/lib/validation/trip";
import type { Paginated, Trip, TripDetail } from "@/types/api";

/** Prochains voyages de l'utilisateur, du plus proche au plus lointain. */
export function fetchUpcomingTrips() {
  return apiFetch<Paginated<Trip>>("/trips/?upcoming=true&ordering=start_date");
}

export function fetchTrips(filters: TripFilters) {
  return apiFetch<Paginated<Trip>>(`/trips/?${toQueryString(filters)}`);
}

/** cache() : un seul appel, même si le titre et le contenu de la page en ont besoin. */
export const fetchTrip = cache((id: string) => apiFetch<TripDetail>(`/trips/${id}/`));

export function createTrip(data: TripInput) {
  return apiFetch<Trip>("/trips/", { method: "POST", body: data });
}

export function updateTrip(id: number, data: TripInput) {
  return apiFetch<Trip>(`/trips/${id}/`, { method: "PATCH", body: data });
}

/** Enregistre dans Django l'adresse de la photo stockée chez Supabase ; vide pour la retirer. */
export function setTripImage(id: number, imageUrl: string) {
  return apiFetch<Trip>(`/trips/${id}/`, { method: "PATCH", body: { image_url: imageUrl } });
}

export function deleteTrip(id: number) {
  return apiFetch<void>(`/trips/${id}/`, { method: "DELETE" });
}
