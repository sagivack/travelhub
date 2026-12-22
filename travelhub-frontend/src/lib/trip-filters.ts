import { TRIP_STATUSES } from "@/lib/validation/trip";

/** Tris proposés : la clé est la valeur attendue par l'API Django. */
export const TRIP_ORDERINGS = {
  "-start_date": "Départ le plus récent",
  start_date: "Départ le plus ancien",
  title: "Titre, de A à Z",
  "-total_cost": "Budget le plus élevé",
} as const;

export interface TripFilters {
  search: string;
  country: string;
  status: string;
  ordering: string;
  page: number;
}

export type RawSearchParams = Record<string, string | string[] | undefined>;

const DEFAULT_ORDERING = "-start_date";

/** Lit les filtres dans l'URL ; une valeur inconnue est ignorée plutôt que transmise à Django. */
export function parseTripFilters(params: RawSearchParams): TripFilters {
  const text = (name: string) => {
    const value = params[name];
    return typeof value === "string" ? value.trim() : "";
  };
  const oneOf = (value: string, allowed: readonly string[], fallback: string) =>
    allowed.includes(value) ? value : fallback;
  const page = Number(text("page"));
  return {
    search: text("search"),
    country: text("country"),
    status: oneOf(text("status"), TRIP_STATUSES, ""),
    ordering: oneOf(text("ordering"), Object.keys(TRIP_ORDERINGS), DEFAULT_ORDERING),
    page: Number.isSafeInteger(page) && page > 0 ? page : 1,
  };
}

/** Construit la chaîne de requête, pour l'API comme pour les liens de pagination. */
export function toQueryString(filters: TripFilters): string {
  const query = new URLSearchParams();
  for (const [name, value] of Object.entries(filters)) {
    if (value && !(name === "page" && value === 1)) query.set(name, String(value));
  }
  return query.toString();
}

export function hasActiveFilters({ search, country, status }: TripFilters) {
  return Boolean(search || country || status);
}
