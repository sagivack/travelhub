import { z } from "zod";

import { CATEGORY_LABELS } from "@/lib/format";
import type { ActivityCategory } from "@/types/api";

/**
 * Règles vérifiables sans connaître le reste du voyage. Django contrôle en plus que les dates
 * tiennent dans le voyage et que deux destinations ne se chevauchent pas.
 */
export const destinationSchema = z
  .object({
    city: z.string().trim().min(1, "Indiquez la ville.").max(100, "100 caractères au maximum."),
    country: z.string().trim().min(1, "Indiquez le pays.").max(100, "100 caractères au maximum."),
    arrival_date: z.iso.date("Choisissez une date d'arrivée."),
    departure_date: z.iso.date("Choisissez une date de départ."),
    notes: z.string().trim(),
  })
  .refine((destination) => destination.departure_date >= destination.arrival_date, {
    path: ["departure_date"],
    message: "Le départ doit être le même jour que l'arrivée, ou après.",
  });

export const activitySchema = z.object({
  name: z.string().trim().min(1, "Donnez un nom à l'activité.").max(150, "150 caractères au maximum."),
  category: z.enum(Object.keys(CATEGORY_LABELS) as ActivityCategory[], "Choisissez une catégorie."),
  date: z.iso.date("Choisissez une date."),
  start_time: z.string().regex(/^(\d{2}:\d{2}(:\d{2})?)?$/, "Indiquez une heure valide."),
  // Accepte la virgule ou le point ; un champ vide vaut 0.
  cost: z
    .string()
    .trim()
    .regex(/^(\d{1,8}([.,]\d{1,2})?)?$/, "Indiquez un montant positif, par exemple 24,50.")
    .transform((cost) => cost.replace(",", ".") || "0"),
  description: z.string().trim(),
});

export type DestinationInput = z.infer<typeof destinationSchema>;
export type ActivityInput = z.infer<typeof activitySchema>;
