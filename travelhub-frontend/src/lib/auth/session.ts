import "server-only";

import { cookies } from "next/headers";

import { ACCESS_COOKIE, cookieOptions, REFRESH_COOKIE } from "@/lib/auth/tokens";
import type { TokenPair } from "@/types/api";

/** Ouvre la session. À appeler depuis une Server Action ou un Route Handler. */
export async function createSession({ access, refresh }: TokenPair) {
  const store = await cookies();
  store.set(ACCESS_COOKIE, access, cookieOptions(access));
  store.set(REFRESH_COOKIE, refresh, cookieOptions(refresh));
}

export async function destroySession() {
  const store = await cookies();
  store.delete(ACCESS_COOKIE);
  store.delete(REFRESH_COOKIE);
}

export async function getAccessToken() {
  return (await cookies()).get(ACCESS_COOKIE)?.value;
}
