"use client";

import { saveActivity } from "@/actions/destinations";
import { FormField, SelectField, TextareaField } from "@/components/form-field";
import { FormLayout } from "@/components/form-layout";
import { useValidatedForm } from "@/hooks/use-validated-form";
import { CATEGORY_LABELS, formatDate } from "@/lib/format";
import { type ActivityInput, activitySchema } from "@/lib/validation/destination";

interface ActivityFormProps {
  tripId: number;
  destination: { id: number; arrivalDate: string; departureDate: string };
  activity?: ActivityInput & { id: number };
}

export function ActivityForm({ tripId, destination, activity }: ActivityFormProps) {
  const { message, action, field } = useValidatedForm(
    activitySchema,
    (formData) => saveActivity(tripId, destination.id, activity?.id ?? null, formData),
    activity,
  );
  const { arrivalDate, departureDate } = destination;

  return (
    <FormLayout
      action={action}
      message={message}
      submitText={activity ? "Enregistrer" : "Ajouter l'activité"}
      cancelHref={`/voyages/${tripId}/destinations/${destination.id}`}
    >
      <FormField {...field("name")} label="Nom" maxLength={150} />
      <div className="grid gap-6 sm:grid-cols-2">
        <SelectField {...field("category")} label="Catégorie" options={CATEGORY_LABELS} />
        <FormField {...field("cost")} label="Coût en dollars (facultatif)" inputMode="decimal" />
        <FormField
          {...field("date")}
          label="Date"
          type="date"
          min={arrivalDate}
          max={departureDate}
          hint={`Entre le ${formatDate(arrivalDate)} et le ${formatDate(departureDate)}.`}
        />
        <FormField {...field("start_time")} label="Heure (facultatif)" type="time" />
      </div>
      <TextareaField {...field("description")} label="Description (facultatif)" />
    </FormLayout>
  );
}
