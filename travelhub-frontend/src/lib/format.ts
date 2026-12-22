import type { ActivityCategory, TripRole, TripStatus, UserSummary } from "@/types/api";

export const STATUS_LABELS: Record<TripStatus, string> = {
  planned: "Planifié",
  confirmed: "Confirmé",
  in_progress: "En cours",
  completed: "Terminé",
  cancelled: "Annulé",
};

export const ROLE_LABELS: Record<TripRole, string> = {
  owner: "Propriétaire",
  editor: "Éditeur",
  viewer: "Lecteur",
};

export const CATEGORY_LABELS: Record<ActivityCategory, string> = {
  culture: "Culture",
  nature: "Nature",
  food: "Gastronomie",
  sport: "Sport",
  leisure: "Loisirs",
  transport: "Transport",
  lodging: "Hébergement",
  other: "Autre",
};

// Une date « AAAA-MM-JJ » est lue comme minuit UTC : on l'affiche donc en UTC,
// sinon elle reculerait d'un jour au Québec.
const dateFormat = new Intl.DateTimeFormat("fr-CA", {
  day: "numeric",
  month: "short",
  year: "numeric",
  timeZone: "UTC",
});
const moneyFormat = new Intl.NumberFormat("fr-CA", { style: "currency", currency: "CAD" });

export function formatDate(isoDate: string) {
  return dateFormat.format(new Date(isoDate));
}

/** Nombre venant d'un service externe, qui peut manquer. */
export function formatMeasure(value: number | null, unit = "") {
  return value === null ? "–" : `${value.toLocaleString("fr-CA", { maximumFractionDigits: 1 })} ${unit}`.trim();
}

export function formatMoney(amount: string) {
  return moneyFormat.format(Number(amount));
}

/** « 09:30:00 » devient « 09 h 30 ». */
export function formatTime(time: string) {
  const [hours, minutes] = time.split(":");
  return `${hours} h ${minutes}`;
}

export function fullName(user: UserSummary) {
  return [user.first_name, user.last_name].filter(Boolean).join(" ") || user.username;
}

export function plural(count: number, singular: string, pluralForm = `${singular}s`) {
  return `${count} ${count > 1 ? pluralForm : singular}`;
}
