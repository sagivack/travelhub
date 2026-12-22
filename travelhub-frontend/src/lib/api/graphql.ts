import "server-only";

import { redirect } from "next/navigation";

import { ApiError, type FieldErrors, networkError, toApiError } from "@/lib/api/errors";
import { getAccessToken } from "@/lib/auth/session";
import { getApiUrl } from "@/lib/config";

const TIMEOUT_MS = 30_000;

/** Messages du schéma Django, traduits en codes HTTP pour traiter REST et GraphQL de la même façon. */
const STATUS_BY_MESSAGE: Record<string, number> = {
  "Authentification requise.": 401,
  "Accès refusé.": 403,
  "Ressource introuvable.": 404,
};

interface GraphQLResponse<T> {
  data?: T | null;
  errors?: { message: string }[];
}

/**
 * Exécute une query ou une mutation. Contrairement à REST, GraphQL répond souvent 200 même en cas
 * d'échec : il faut donc lire « errors ». Les valeurs passent par des variables, jamais dans le texte.
 */
export async function graphqlFetch<T>(query: string, variables: Record<string, unknown> = {}): Promise<T> {
  const token = await getAccessToken();
  if (!token) redirect("/session/expiree");

  const url = `${getApiUrl()}/graphql/`;
  let response: Response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ query, variables }),
      cache: "no-store",
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
  } catch {
    throw networkError();
  }

  const body = (await response.json().catch(() => null)) as GraphQLResponse<T> | null;
  const message = body?.errors?.[0]?.message;
  if (message) {
    const status = STATUS_BY_MESSAGE[message] ?? (response.status === 200 ? 500 : response.status);
    if (status === 401) redirect("/session/expiree");
    throw toApiError(status, null);
  }
  if (!response.ok || !body?.data) throw toApiError(response.ok ? 500 : response.status, null);
  return body.data;
}

export interface MutationPayload {
  ok: boolean;
  errors: { field: string; messages: string[] }[] | null;
}

/** Vérifie le champ « ok » d'une mutation et convertit ses erreurs de validation en ApiError. */
export function assertOk<T extends MutationPayload>(payload: T): T {
  if (payload.ok) return payload;
  const { non_field_errors, ...fieldErrors }: FieldErrors = Object.fromEntries(
    (payload.errors ?? []).map(({ field, messages }) => [field, messages]),
  );
  const message = non_field_errors?.join(" ") ?? "Certaines informations sont invalides.";
  throw new ApiError(400, message, fieldErrors);
}
