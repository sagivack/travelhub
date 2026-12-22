import { z } from "zod";

import { ApiError, type FieldErrors } from "@/lib/api/errors";

/** Résultat d'un formulaire, partagé entre la Server Action et le composant client. */
export interface FormState {
  /** Message général, affiché en haut du formulaire. */
  message?: string;
  fieldErrors?: FieldErrors;
  /** Valeurs déjà saisies à réafficher (jamais les mots de passe). */
  values?: Record<string, string>;
}

/** Message unique pour une suppression refusée : il n'y a pas de champ où afficher l'erreur. */
export function toMessageState(error: unknown): FormState {
  if (!(error instanceof ApiError)) throw error;
  const details = Object.values(error.fieldErrors).flat();
  return { message: details.length > 0 ? details.join(" ") : error.message };
}

type ParseResult<T> = { ok: true; data: T } | { ok: false; state: FormState };

/** Valide un formulaire avec un schéma Zod, côté client comme côté serveur. */
export function parseForm<T>(schema: z.ZodType<T>, formData: FormData): ParseResult<T> {
  const result = schema.safeParse(Object.fromEntries(formData));
  if (result.success) return { ok: true, data: result.data };
  const fieldErrors = z.flattenError(result.error).fieldErrors as FieldErrors;
  return { ok: false, state: { fieldErrors, values: keepValues(formData) } };
}

export function keepValues(formData: FormData): Record<string, string> {
  const values: Record<string, string> = {};
  for (const [name, value] of formData) {
    if (typeof value === "string" && !name.startsWith("password") && !name.startsWith("$")) {
      values[name] = value;
    }
  }
  return values;
}

/** Transforme une erreur de l'API en état de formulaire ; les autres erreurs suivent leur cours. */
export function toFormState(error: unknown, formData: FormData): FormState {
  if (!(error instanceof ApiError)) throw error;
  return {
    message: error.message,
    fieldErrors: error.fieldErrors,
    values: keepValues(formData),
  };
}
