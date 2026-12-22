"use client";

import { inviteParticipant } from "@/actions/participants";
import { FormField, SelectField } from "@/components/form-field";
import { SubmitButton } from "@/components/submit-button";
import { Alert } from "@/components/ui/alert";
import { useValidatedForm } from "@/hooks/use-validated-form";
import { INVITABLE_ROLES, participantSchema } from "@/lib/validation/participant";

export function InviteForm({ tripId }: { tripId: number }) {
  const { message, action, field } = useValidatedForm(participantSchema, (formData) =>
    inviteParticipant(tripId, formData),
  );
  const { errors: usernameErrors, ...username } = field("username");

  return (
    <form action={action} noValidate className="mt-6 space-y-4 border-t pt-5">
      <h3 className="font-bold">Inviter quelqu&apos;un</h3>
      {message && !usernameErrors && <Alert variant="destructive">{message}</Alert>}
      <FormField
        {...username}
        errors={usernameErrors}
        label="Nom d'utilisateur"
        autoComplete="off"
        autoCapitalize="none"
      />
      <SelectField {...field("role")} label="Rôle" options={INVITABLE_ROLES} />
      <SubmitButton size="sm" pendingText="Invitation…">
        Inviter
      </SubmitButton>
    </form>
  );
}
