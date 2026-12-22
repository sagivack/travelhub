import { z } from "zod";

import { STATUS_LABELS } from "@/lib/format";
import type { TripStatus } from "@/types/api";

export const TRIP_STATUSES = Object.keys(STATUS_LABELS) as TripStatus[];

/** Mêmes règles que Django (V1 et V2) ; les dates « AAAA-MM-JJ » se comparent comme du texte. */
export const tripSchema = z
  .object({
    title: z.string().trim().min(1, "Donnez un titre à votre voyage.").max(150, "150 caractères au maximum."),
    description: z.string().trim(),
    start_date: z.iso.date("Choisissez une date de début."),
    end_date: z.iso.date("Choisissez une date de fin."),
    status: z.enum(TRIP_STATUSES, "Choisissez un statut."),
  })
  .refine((trip) => trip.end_date >= trip.start_date, {
    path: ["end_date"],
    message: "La date de fin doit être le même jour que le début, ou après.",
  });

export type TripInput = z.infer<typeof tripSchema>;
