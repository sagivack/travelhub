"use server";

import { redirect } from "next/navigation";

import { registerUser, requestTokens } from "@/lib/api/auth";
import { ApiError } from "@/lib/api/errors";
import { safePath } from "@/lib/auth/safe-path";
import { createSession } from "@/lib/auth/session";
import { loginSchema, registerSchema } from "@/lib/validation/auth";
import { type FormState, keepValues, parseForm, toFormState } from "@/lib/validation/form-state";

export async function login(formData: FormData): Promise<FormState> {
  const form = parseForm(loginSchema, formData);
  if (!form.ok) return form.state;

  try {
    await createSession(await requestTokens(form.data));
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      return {
        message: "Nom d'utilisateur ou mot de passe incorrect.",
        values: keepValues(formData),
      };
    }
    return toFormState(error, formData);
  }
  // Hors du try : redirect() fonctionne en levant une exception.
  redirect(safePath(formData.get("suite")));
}

export async function register(formData: FormData): Promise<FormState> {
  const form = parseForm(registerSchema, formData);
  if (!form.ok) return form.state;

  try {
    await registerUser(form.data);
  } catch (error) {
    return toFormState(error, formData);
  }

  try {
    const { username, password } = form.data;
    await createSession(await requestTokens({ username, password }));
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    // Le compte existe déjà à ce stade : on invite simplement à se connecter.
    redirect("/connexion?inscrit=1");
  }
  redirect(safePath(null));
}
