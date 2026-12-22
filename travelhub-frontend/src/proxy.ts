import { type NextRequest, NextResponse } from "next/server";

import { HOME_PATH } from "@/lib/auth/safe-path";
import { ACCESS_COOKIE, cookieOptions, isUsable, REFRESH_COOKIE, secondsLeft } from "@/lib/auth/tokens";

/**
 * Proxy Next.js (nouveau nom de « middleware » depuis Next.js 16).
 * Exécuté avant chaque page :
 *  1. sans session, une page protégée renvoie vers la connexion ;
 *  2. si le jeton d'accès (30 min) est expiré, il est renouvelé avec le jeton de renouvellement ;
 *  3. un utilisateur déjà connecté ne revoit pas les pages de connexion et d'inscription.
 *
 * C'est un premier filtre : Django vérifie toujours le jeton à chaque appel.
 */

const GUEST_PATHS = ["/connexion", "/inscription"];

type RefreshResult = { status: "ok"; access: string } | { status: "refused" | "unavailable" };

async function refreshAccess(refresh: string): Promise<RefreshResult> {
  try {
    const url = `${process.env.TRAVELHUB_API_URL?.replace(/\/+$/, "")}/api/auth/token/refresh/`;
    const response = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh }),
      cache: "no-store",
      signal: AbortSignal.timeout(20_000),
    });
    if (response.status === 401) return { status: "refused" };
    if (!response.ok) return { status: "unavailable" };
    const { access } = (await response.json()) as { access: string };
    return { status: "ok", access };
  } catch {
    return { status: "unavailable" };
  }
}

export async function proxy(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  const isGuestPage = GUEST_PATHS.includes(pathname);
  // Une Server Action gère elle-même l'absence de session (voir apiFetch).
  const isApi = pathname.startsWith("/api/");
  const isAction = request.headers.has("next-action");

  let access = request.cookies.get(ACCESS_COOKIE)?.value;
  const refresh = request.cookies.get(REFRESH_COOKIE)?.value;
  let renewed = false;

  if (!isUsable(access) && secondsLeft(refresh) > 0) {
    const result = await refreshAccess(refresh!);
    if (result.status === "ok") {
      access = result.access;
      renewed = true;
    } else if (result.status === "unavailable" && !isGuestPage) {
      // Django ne répond pas : on ne déconnecte pas l'utilisateur pour autant.
      if (isApi) return NextResponse.json({ message: "Le serveur TravelHub est injoignable." }, { status: 503 });
      return NextResponse.rewrite(new URL("/indisponible", request.url));
    }
  }

  const connected = isUsable(access);

  if (!connected && isApi) {
    return NextResponse.json({ message: "Votre session a expiré." }, { status: 401 });
  }

  if (!connected && !isGuestPage && !isAction) {
    const loginUrl = new URL("/connexion", request.url);
    if (pathname !== "/") loginUrl.searchParams.set("suite", pathname + search);
    if (refresh || request.cookies.has(ACCESS_COOKIE)) loginUrl.searchParams.set("expiree", "1");
    const response = NextResponse.redirect(loginUrl);
    response.cookies.delete(ACCESS_COOKIE);
    response.cookies.delete(REFRESH_COOKIE);
    return response;
  }

  let response: NextResponse;
  if (connected && !isAction && (isGuestPage || pathname === "/")) {
    response = NextResponse.redirect(new URL(HOME_PATH, request.url));
  } else {
    // La page en cours doit voir le nouveau jeton, pas seulement la requête suivante.
    if (renewed) request.cookies.set(ACCESS_COOKIE, access!);
    response = NextResponse.next({ request: { headers: request.headers } });
  }
  if (renewed) response.cookies.set(ACCESS_COOKIE, access!, cookieOptions(access!));
  return response;
}

export const config = {
  // Tout sauf les fichiers statiques, la fermeture de session et la page d'indisponibilité.
  matcher: ["/((?!_next/|session/|indisponible|.*\\.(?:ico|png|jpg|svg|webp|txt|xml)$).*)"],
};
