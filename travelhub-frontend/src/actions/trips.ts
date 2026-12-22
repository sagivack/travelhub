"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";

import { createTrip, deleteTrip, fetchTrip, updateTrip } from "@/lib/api/trips";
import { discardImage } from "@/lib/storage";
import { type FormState, parseForm, toFormState, toMessageState } from "@/lib/validation/form-state";
import { tripSchema } from "@/lib/validation/trip";

/**
 * Crée le voyage, ou modifie celui dont l'identifiant est fourni.
 * Les droits ne sont pas vérifiés ici : Django les contrôle et répond 403 ou 404 au besoin.
 */
export async function saveTrip(id: number | null, formData: FormData): Promise<FormState> {
  const form = parseForm(tripSchema, formData);
  if (!form.ok) return form.state;

  let savedId: number;
  try {
    const trip = id === null ? await createTrip(form.data) : await updateTrip(id, form.data);
    savedId = trip.id;
  } catch (error) {
    return toFormState(error, formData);
  }
  // Les pages déjà visitées sont gardées par le navigateur : on les fait relire.
  revalidatePath("/", "layout");
  redirect(`/voyages/${savedId}`);
}

export async function removeTrip(id: number): Promise<FormState> {
  try {
    const { image_url } = await fetchTrip(String(id));
    await deleteTrip(id);
    await discardImage(image_url);
  } catch (error) {
    return toMessageState(error);
  }
  revalidatePath("/", "layout");
  redirect("/voyages");
}
