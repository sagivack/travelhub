"use client";

import { saveTrip } from "@/actions/trips";
import { FormField, SelectField, TextareaField } from "@/components/form-field";
import { FormLayout } from "@/components/form-layout";
import { useValidatedForm } from "@/hooks/use-validated-form";
import { STATUS_LABELS } from "@/lib/format";
import { type TripInput, tripSchema } from "@/lib/validation/trip";

interface TripFormProps {
  /** Voyage à modifier ; absent pour une création. */
  trip?: TripInput & { id: number };
}

/** Un seul formulaire pour créer et modifier un voyage. */
export function TripForm({ trip }: TripFormProps) {
  const { message, action, field } = useValidatedForm(
    tripSchema,
    (formData) => saveTrip(trip?.id ?? null, formData),
    trip,
  );

  return (
    <FormLayout
      action={action}
      message={message}
      submitText={trip ? "Enregistrer" : "Créer le voyage"}
      cancelHref={trip ? `/voyages/${trip.id}` : "/voyages"}
    >
      <FormField {...field("title")} label="Titre" maxLength={150} />
      <TextareaField {...field("description")} label="Description (facultatif)" />
      <div className="grid gap-6 sm:grid-cols-2">
        <FormField {...field("start_date")} label="Début" type="date" />
        <FormField {...field("end_date")} label="Fin" type="date" />
      </div>
      <SelectField {...field("status")} label="Statut" options={STATUS_LABELS} />
    </FormLayout>
  );
}
