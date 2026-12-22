"use server";

import { revalidatePath } from "next/cache";

import { ApiError } from "@/lib/api/errors";
import { fetchTrip, setTripImage } from "@/lib/api/trips";
import { discardImage, storeTripImage } from "@/lib/storage";
import { type FormState, toMessageState } from "@/lib/validation/form-state";
import { checkImage, detectImageType } from "@/lib/validation/image";

/** Supabase ne connaît pas nos utilisateurs : on demande donc à Django qui est le propriétaire. */
async function requireOwnedTrip(tripId: number) {
  const trip = await fetchTrip(String(tripId));
  if (trip.my_role !== "owner") throw new ApiError(403, "Seul le propriétaire peut changer la photo.");
  return trip;
}

/** Envoie la photo dans Supabase Storage, puis enregistre son adresse dans Django. */
export async function uploadTripImage(tripId: number, formData: FormData): Promise<FormState> {
  const file = formData.get("image");
  const problem = checkImage(file);
  if (problem) return { message: problem };

  try {
    const trip = await requireOwnedTrip(tripId);
    const bytes = new Uint8Array(await (file as File).arrayBuffer());
    const type = detectImageType(bytes);
    if (!type) return { message: "Ce fichier n'est pas une image valide." };

    const imageUrl = await storeTripImage(tripId, bytes, type);
    try {
      await setTripImage(tripId, imageUrl);
    } catch (error) {
      await discardImage(imageUrl); // Django a refusé : on ne garde pas un fichier inutilisé
      throw error;
    }
    await discardImage(trip.image_url);
  } catch (error) {
    return toMessageState(error);
  }
  revalidatePath("/", "layout");
  return {};
}

export async function removeTripImage(tripId: number): Promise<FormState> {
  try {
    const trip = await requireOwnedTrip(tripId);
    await setTripImage(tripId, "");
    await discardImage(trip.image_url);
  } catch (error) {
    return toMessageState(error);
  }
  revalidatePath("/", "layout");
  return {};
}
