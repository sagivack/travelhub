/** Types des données renvoyées par l'API REST de TravelHub (Django). */

export type TripStatus = "planned" | "confirmed" | "in_progress" | "completed" | "cancelled";
export type TripRole = "owner" | "editor" | "viewer";

export type ActivityCategory =
  | "culture"
  | "nature"
  | "food"
  | "sport"
  | "leisure"
  | "transport"
  | "lodging"
  | "other";

export interface UserSummary {
  id: number;
  username: string;
  first_name: string;
  last_name: string;
}

export interface User extends UserSummary {
  email: string;
  date_joined: string;
}

export interface Trip {
  id: number;
  title: string;
  description: string;
  /** Date ISO « AAAA-MM-JJ ». */
  start_date: string;
  end_date: string;
  status: TripStatus;
  image_url: string;
  duration_days: number;
  owner: UserSummary;
  my_role: TripRole | null;
  destination_count: number;
  activity_count: number;
  /** Montant décimal transmis en texte par Django, ex. « 252.00 ». */
  total_cost: string;
  created_at: string;
  updated_at: string;
}

export interface Participant {
  id: number;
  user: UserSummary;
  role: TripRole;
  role_display: string;
  joined_at: string;
}

export interface Activity {
  id: number;
  destination: number;
  name: string;
  description: string;
  category: string;
  category_label: string;
  date: string;
  /** « HH:MM:SS », ou null si l'heure n'est pas fixée. */
  start_time: string | null;
  cost: string;
  created_at: string;
}

export interface Destination {
  id: number;
  trip: number;
  city: string;
  country: string;
  country_code: string;
  latitude: string | null;
  longitude: string | null;
  arrival_date: string;
  departure_date: string;
  notes: string;
  activity_count: number;
  total_cost: string;
  created_at: string;
}

/** Détail d'un voyage : GET /api/trips/<id>/ */
export interface TripDetail extends Trip {
  participants: Participant[];
  destinations: (Destination & { activities: Activity[] })[];
}

/** Activité et destination lues avec GraphQL (noms en camelCase, identifiants en texte). */
export interface GqlActivity {
  id: string;
  name: string;
  description: string;
  category: ActivityCategory;
  date: string;
  startTime: string | null;
  cost: string;
}

export interface GqlDestination {
  id: string;
  city: string;
  country: string;
  arrivalDate: string;
  departureDate: string;
  notes: string;
  totalCost: string;
  trip: { id: string; title: string; startDate: string; endDate: string; myRole: TripRole | null };
  activities: GqlActivity[];
}

/** Bloc provenant d'un service externe : chacun peut échouer sans bloquer les autres. */
export interface ExternalBlock<T> {
  status: "ok" | "not_found" | "unavailable";
  data: T | null;
  message: string | null;
}

export interface Weather {
  current: {
    temperature: number | null;
    apparentTemperature: number | null;
    windSpeed: number | null;
    description: string;
  };
  daily: {
    date: string;
    temperatureMin: number | null;
    temperatureMax: number | null;
    precipitationSum: number | null;
    description: string;
  }[];
  /** Explique l'absence de prévisions (séjour trop lointain ou passé). */
  message: string | null;
}

export interface CountryInfo {
  name: string;
  native: string | null;
  capital: string | null;
  emoji: string | null;
  continent: string | null;
  currencies: string[] | null;
  languages: string[] | null;
}

export interface DestinationDetails {
  weather: ExternalBlock<Weather>;
  country: ExternalBlock<CountryInfo>;
}

/** Réponse paginée de Django REST Framework (10 éléments par page). */
export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface TokenPair {
  access: string;
  refresh: string;
}
