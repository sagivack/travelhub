"use client";

import { login } from "@/actions/auth";
import { FormField } from "@/components/form-field";
import { SubmitButton } from "@/components/submit-button";
import { Alert } from "@/components/ui/alert";
import { useValidatedForm } from "@/hooks/use-validated-form";
import { loginSchema } from "@/lib/validation/auth";

export function LoginForm({ nextPath }: { nextPath?: string }) {
  const { message, action, field } = useValidatedForm(loginSchema, login);

  return (
    <form action={action} noValidate className="space-y-5">
      {message && <Alert variant="destructive">{message}</Alert>}
      {nextPath && <input type="hidden" name="suite" value={nextPath} />}
      <FormField
        {...field("username")}
        label="Nom d'utilisateur"
        autoComplete="username"
        autoCapitalize="none"
      />
      <FormField
        {...field("password")}
        label="Mot de passe"
        type="password"
        autoComplete="current-password"
      />
      <SubmitButton pendingText="Connexion…" className="w-full">
        Se connecter
      </SubmitButton>
    </form>
  );
}
