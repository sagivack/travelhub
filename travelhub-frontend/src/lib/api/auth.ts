import "server-only";

import { apiFetch } from "@/lib/api/client";
import type { LoginInput, RegisterInput } from "@/lib/validation/auth";
import type { TokenPair, User } from "@/types/api";

export function requestTokens(credentials: LoginInput) {
  return apiFetch<TokenPair>("/auth/token/", { method: "POST", body: credentials, auth: false });
}

export function registerUser(data: RegisterInput) {
  return apiFetch<User>("/auth/register/", { method: "POST", body: data, auth: false });
}

export function fetchMe() {
  return apiFetch<User>("/auth/me/");
}
