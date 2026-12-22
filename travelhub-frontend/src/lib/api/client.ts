import "server-only";

import { redirect } from "next/navigation";

import { networkError, toApiError } from "@/lib/api/errors";
import { getAccessToken } from "@/lib/auth/session";
import { getApiUrl } from "@/lib/config";

/** Généreux, car un hébergement gratuit peut mettre du temps à se réveiller. */
const TIMEOUT_MS = 30_000;

interface ApiOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  /** false pour les points d'accès publics (connexion, inscription). */
  auth?: boolean;
}

/**
 * Point de passage unique vers l'API REST Django.
 * - ajoute le jeton JWT lu dans le cookie httpOnly ;
 * - renvoie le JSON typé, ou lève une ApiError au message affichable ;
 * - si le jeton est refusé (401), ferme la session et renvoie à la connexion.
 */
export async function apiFetch<T>(path: string, options: ApiOptions = {}): Promise<T> {
  const { method = "GET", body, auth = true } = options;
  const headers = new Headers({ Accept: "application/json" });
  if (body !== undefined) headers.set("Content-Type", "application/json");
  if (auth) {
    const token = await getAccessToken();
    if (!token) redirect("/session/expiree");
    headers.set("Authorization", `Bearer ${token}`);
  }

  const url = `${getApiUrl()}/api${path}`;
  let response: Response;
  try {
    response = await fetch(url, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      cache: "no-store",
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
  } catch {
    throw networkError();
  }

  if (response.status === 401 && auth) redirect("/session/expiree");
  if (response.status === 204) return undefined as T;

  const data: unknown = await response.json().catch(() => null);
  if (!response.ok) throw toApiError(response.status, data);
  return data as T;
}
