/** Erreurs par champ, dans le format de Django REST Framework. */
export type FieldErrors = Record<string, string[]>;

/** Erreur renvoyée par le back-end, ou panne de communication (status = 0). */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
    readonly fieldErrors: FieldErrors = {},
  ) {
    super(message);
    this.name = "ApiError";
  }
}

const DEFAULT_MESSAGES: Record<number, string> = {
  0: "Le serveur TravelHub est injoignable. Réessayez dans un instant.",
  400: "Certaines informations sont invalides.",
  401: "Votre session a expiré. Reconnectez-vous.",
  403: "Vous n'avez pas la permission d'effectuer cette action.",
  404: "Cette ressource n'existe pas ou ne vous est pas accessible.",
  429: "Trop de tentatives. Patientez avant de réessayer.",
};

function toMessages(value: unknown): string[] {
  if (typeof value === "string") return [value];
  if (Array.isArray(value)) return value.filter((item) => typeof item === "string");
  return [];
}

/**
 * Traduit une réponse d'erreur de Django en ApiError.
 * Deux formats possibles : { "detail": "..." } ou { "champ": ["message", ...] }.
 */
export function toApiError(status: number, body: unknown): ApiError {
  const fallback = DEFAULT_MESSAGES[status] ?? "Une erreur est survenue sur le serveur.";
  // Une erreur 5xx peut contenir des détails techniques : on ne les affiche pas.
  if (status >= 500 || typeof body !== "object" || body === null || Array.isArray(body)) {
    return new ApiError(status, fallback);
  }

  const { detail, non_field_errors, ...fields } = body as Record<string, unknown>;
  const fieldErrors: FieldErrors = {};
  if (status === 400) {
    for (const [field, value] of Object.entries(fields)) {
      const messages = toMessages(value);
      if (messages.length > 0) fieldErrors[field] = messages;
    }
  }

  const general = toMessages(non_field_errors);
  // 404 et 429 : Django peut répondre en anglais, on garde donc nos propres messages.
  const useDetail = status !== 404 && status !== 429 && typeof detail === "string";
  const message = general.length > 0 ? general.join(" ") : useDetail ? detail : fallback;
  return new ApiError(status, message, fieldErrors);
}

export function networkError(): ApiError {
  return new ApiError(0, DEFAULT_MESSAGES[0]);
}
