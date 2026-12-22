import { z } from "zod";

/** Le rôle de propriétaire ne se donne pas : il appartient à la personne qui a créé le voyage. */
export const INVITABLE_ROLES = { viewer: "Lecteur (consulte)", editor: "Éditeur (ajoute et modifie)" };

export const participantSchema = z.object({
  username: z.string().trim().min(1, "Entrez un nom d'utilisateur."),
  role: z.enum(["viewer", "editor"], "Choisissez un rôle."),
});

export type ParticipantInput = z.infer<typeof participantSchema>;
