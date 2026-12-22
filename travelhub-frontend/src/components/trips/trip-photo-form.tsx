"use client";

import { useActionState } from "react";

import { removeTripImage, uploadTripImage } from "@/actions/trip-image";
import { ConfirmDelete } from "@/components/confirm-delete";
import { FormField } from "@/components/form-field";
import { SubmitButton } from "@/components/submit-button";
import type { FormState } from "@/lib/validation/form-state";
import { checkImage, IMAGE_TYPES } from "@/lib/validation/image";

/** Ajout, remplacement et retrait de la photo d'un voyage (propriétaire seulement). */
export function TripPhotoForm({ tripId, hasPhoto }: { tripId: number; hasPhoto: boolean }) {
  const [state, action] = useActionState(async (_previous: FormState, formData: FormData): Promise<FormState> => {
    const problem = checkImage(formData.get("image"));
    return problem ? { message: problem } : uploadTripImage(tripId, formData);
  }, {});

  return (
    <section aria-labelledby="photo" className="mt-10">
      <h2 id="photo" className="mb-4 text-2xl font-extrabold tracking-tight">
        Photo
      </h2>
      <form action={action} noValidate className="space-y-4">
        <FormField
          name="image"
          label={hasPhoto ? "Remplacer la photo" : "Choisir une photo"}
          type="file"
          accept={Object.keys(IMAGE_TYPES).join(",")}
          hint="JPEG, PNG ou WebP, 4 Mo au maximum."
          errors={state.message ? [state.message] : undefined}
          className="h-auto cursor-pointer p-2 text-sm file:mr-3 file:cursor-pointer file:rounded-sm file:bg-muted file:px-3 file:py-1.5 file:font-semibold"
        />
        <SubmitButton size="sm" pendingText="Envoi de la photo…">
          Enregistrer la photo
        </SubmitButton>
      </form>
      {hasPhoto && (
        <div className="mt-2 -ml-3">
          <ConfirmDelete
            size="sm"
            action={removeTripImage.bind(null, tripId)}
            title="Retirer la photo ?"
            description="Le fichier sera supprimé. Vous pourrez en ajouter une autre."
            confirmText="Retirer"
            triggerText="Retirer la photo"
          />
        </div>
      )}
    </section>
  );
}
