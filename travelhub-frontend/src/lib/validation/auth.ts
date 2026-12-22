import { z } from "zod";

export const loginSchema = z.object({
  username: z.string().trim().min(1, "Entrez votre nom d'utilisateur."),
  password: z.string().min(1, "Entrez votre mot de passe."),
});

/** Reprend les règles de Django ; le serveur reste le seul juge final. */
export const registerSchema = z
  .object({
    username: z
      .string()
      .trim()
      .min(1, "Choisissez un nom d'utilisateur.")
      .max(150, "150 caractères au maximum.")
      .regex(/^[\p{L}\p{N}_.@+-]*$/u, "Lettres, chiffres et @ . + - _ seulement, sans espace."),
    email: z.email("Entrez une adresse courriel valide, par exemple nom@exemple.com."),
    first_name: z.string().trim().max(150, "150 caractères au maximum."),
    last_name: z.string().trim().max(150, "150 caractères au maximum."),
    password: z
      .string()
      .min(8, "Utilisez au moins 8 caractères.")
      .regex(/\D/, "Ajoutez au moins une lettre ou un symbole."),
    password2: z.string().min(1, "Confirmez votre mot de passe."),
  })
  .refine((data) => data.password === data.password2, {
    path: ["password2"],
    message: "Les deux mots de passe ne correspondent pas.",
  });

export type LoginInput = z.infer<typeof loginSchema>;
export type RegisterInput = z.infer<typeof registerSchema>;
