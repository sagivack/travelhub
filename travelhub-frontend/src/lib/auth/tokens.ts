/**
 * Règles communes aux jetons JWT et à leurs cookies.
 * Utilisé par la session (Server Actions) et par le proxy.
 */

export const ACCESS_COOKIE = "th_access";
export const REFRESH_COOKIE = "th_refresh";

/** On renouvelle un peu avant l'échéance pour éviter une expiration en pleine requête. */
const EXPIRY_MARGIN_SECONDS = 30;

/**
 * Secondes restantes avant l'expiration du jeton (0 s'il est expiré ou illisible).
 * La signature n'est pas vérifiée ici : seul Django possède la clé, et c'est lui
 * qui accepte ou refuse le jeton à chaque requête.
 */
export function secondsLeft(token: string | undefined): number {
  if (!token) return 0;
  try {
    const payload = token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
    const { exp } = JSON.parse(atob(payload)) as { exp?: unknown };
    if (typeof exp !== "number") return 0;
    return Math.max(0, Math.floor(exp - Date.now() / 1000));
  } catch {
    return 0;
  }
}

export function isUsable(token: string | undefined): token is string {
  return secondsLeft(token) > EXPIRY_MARGIN_SECONDS;
}

export function cookieOptions(token: string) {
  return {
    httpOnly: true, // illisible par JavaScript : protège contre le vol par XSS
    secure: process.env.NODE_ENV === "production", // HTTPS seulement en production
    sameSite: "lax" as const, // non envoyé par les formulaires d'autres sites (CSRF)
    path: "/",
    maxAge: secondsLeft(token), // le cookie disparaît en même temps que le jeton
  };
}
