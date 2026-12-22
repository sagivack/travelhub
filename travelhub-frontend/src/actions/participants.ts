"use server";

import { revalidatePath } from "next/cache";

import { addParticipant, removeParticipant } from "@/lib/api/participants";
import { type FormState, parseForm, toFormState, toMessageState } from "@/lib/validation/form-state";
import { participantSchema } from "@/lib/validation/participant";

export async function inviteParticipant(tripId: number, formData: FormData): Promise<FormState> {
  const form = parseForm(participantSchema, formData);
  if (!form.ok) return form.state;
  try {
    await addParticipant(tripId, form.data);
  } catch (error) {
    return toFormState(error, formData);
  }
  revalidatePath("/", "layout");
  return {};
}

export async function withdrawParticipant(tripId: number, userId: number): Promise<FormState> {
  try {
    await removeParticipant(tripId, userId);
  } catch (error) {
    return toMessageState(error);
  }
  revalidatePath("/", "layout");
  return {};
}
