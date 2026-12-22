"use client";

import { saveDestination } from "@/actions/destinations";
import { FormField, TextareaField } from "@/components/form-field";
import { FormLayout } from "@/components/form-layout";
import { useValidatedForm } from "@/hooks/use-validated-form";
import { formatDate } from "@/lib/format";
import { type DestinationInput, destinationSchema } from "@/lib/validation/destination";

interface DestinationFormProps {
  trip: { id: number; startDate: string; endDate: string };
  destination?: DestinationInput & { id: number };
}

export function DestinationForm({ trip, destination }: DestinationFormProps) {
  const { message, action, field } = useValidatedForm(
    destinationSchema,
    (formData) => saveDestination(trip.id, destination?.id ?? null, formData),
    destination,
  );
  const tripUrl = `/voyages/${trip.id}`;
  const limits = { type: "date", min: trip.startDate, max: trip.endDate };

  return (
    <FormLayout
      action={action}
      message={message}
      submitText={destination ? "Enregistrer" : "Ajouter la destination"}
      cancelHref={destination ? `${tripUrl}/destinations/${destination.id}` : tripUrl}
    >
      <div className="grid gap-6 sm:grid-cols-2">
        <FormField {...field("city")} label="Ville" maxLength={100} />
        <FormField {...field("country")} label="Pays" maxLength={100} hint="Sert à trouver la météo de la bonne ville." />
      </div>
      <div className="grid gap-6 sm:grid-cols-2">
        <FormField
          {...field("arrival_date")}
          {...limits}
          label="Arrivée"
          hint={`Le voyage commence le ${formatDate(trip.startDate)}.`}
        />
        <FormField
          {...field("departure_date")}
          {...limits}
          label="Départ"
          hint={`Le voyage finit le ${formatDate(trip.endDate)}.`}
        />
      </div>
      <TextareaField {...field("notes")} label="Notes (facultatif)" />
    </FormLayout>
  );
}
