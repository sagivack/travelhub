"use client";

import { useActionState } from "react";
import type { z } from "zod";

import { type FormState, parseForm } from "@/lib/validation/form-state";

/**
 * Logique commune à tous les formulaires : la saisie est validée dans le navigateur, puis
 * envoyée à la Server Action seulement si elle est correcte. En cas d'erreur, les valeurs restent.
 */
export function useValidatedForm<T extends object>(
  schema: z.ZodType<T>,
  send: (formData: FormData) => Promise<FormState>,
  initialValues: Partial<Record<keyof T & string, string>> = {},
) {
  const [state, action] = useActionState(async (_previous: FormState, formData: FormData) => {
    const form = parseForm(schema, formData);
    return form.ok ? send(formData) : form.state;
  }, {});

  const field = (name: keyof T & string) => ({
    name,
    defaultValue: state.values?.[name] ?? initialValues[name],
    errors: state.fieldErrors?.[name],
  });

  return { message: state.message, action, field };
}
