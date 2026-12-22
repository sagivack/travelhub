"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";

import {
  createActivity,
  createDestination,
  deleteActivity,
  deleteDestination,
  updateActivity,
  updateDestination,
} from "@/lib/api/destinations";
import { activitySchema, destinationSchema } from "@/lib/validation/destination";
import { type FormState, parseForm, toFormState, toMessageState } from "@/lib/validation/form-state";

/** Crée la destination, ou modifie celle dont l'identifiant est fourni. */
export async function saveDestination(tripId: number, id: number | null, formData: FormData): Promise<FormState> {
  const form = parseForm(destinationSchema, formData);
  if (!form.ok) return form.state;

  let savedId: string;
  try {
    const saved = id === null ? await createDestination(tripId, form.data) : await updateDestination(id, form.data);
    savedId = saved.id;
  } catch (error) {
    return toFormState(error, formData);
  }
  revalidatePath("/", "layout");
  redirect(`/voyages/${tripId}/destinations/${savedId}`);
}

export async function removeDestination(tripId: number, id: number): Promise<FormState> {
  try {
    await deleteDestination(id);
  } catch (error) {
    return toMessageState(error);
  }
  revalidatePath("/", "layout");
  redirect(`/voyages/${tripId}`);
}

export async function saveActivity(
  tripId: number,
  destinationId: number,
  id: number | null,
  formData: FormData,
): Promise<FormState> {
  const form = parseForm(activitySchema, formData);
  if (!form.ok) return form.state;

  try {
    if (id === null) await createActivity(destinationId, form.data);
    else await updateActivity(id, form.data);
  } catch (error) {
    return toFormState(error, formData);
  }
  revalidatePath("/", "layout");
  redirect(`/voyages/${tripId}/destinations/${destinationId}`);
}

export async function removeActivity(id: number): Promise<FormState> {
  try {
    await deleteActivity(id);
  } catch (error) {
    return toMessageState(error);
  }
  // Pas de redirection : la page affichée est simplement relue.
  revalidatePath("/", "layout");
  return {};
}
