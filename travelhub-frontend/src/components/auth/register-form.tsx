"use client";

import { register } from "@/actions/auth";
import { FormField } from "@/components/form-field";
import { SubmitButton } from "@/components/submit-button";
import { Alert } from "@/components/ui/alert";
import { useValidatedForm } from "@/hooks/use-validated-form";
import { registerSchema } from "@/lib/validation/auth";

export function RegisterForm() {
  const { message, action, field } = useValidatedForm(registerSchema, register);

  return (
    <form action={action} noValidate className="space-y-5">
      {message && <Alert variant="destructive">{message}</Alert>}
      <div className="grid gap-5 sm:grid-cols-2">
        <FormField {...field("first_name")} label="Prénom (facultatif)" autoComplete="given-name" />
        <FormField {...field("last_name")} label="Nom (facultatif)" autoComplete="family-name" />
      </div>
      <FormField {...field("username")} label="Nom d'utilisateur" autoComplete="username" autoCapitalize="none" />
      <FormField {...field("email")} label="Courriel" type="email" autoComplete="email" />
      <FormField
        {...field("password")}
        label="Mot de passe"
        type="password"
        autoComplete="new-password"
        hint="Au moins 8 caractères, pas seulement des chiffres."
      />
      <FormField
        {...field("password2")}
        label="Confirmer le mot de passe"
        type="password"
        autoComplete="new-password"
      />
      <SubmitButton pendingText="Création du compte…" className="w-full">
        Créer mon compte
      </SubmitButton>
    </form>
  );
}
