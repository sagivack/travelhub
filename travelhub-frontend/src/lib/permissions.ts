import type { TripRole } from "@/types/api";

/** Propriétaire et éditeur peuvent gérer destinations et activités. Django revérifie toujours. */
export function canEdit(role: TripRole | null) {
  return role === "owner" || role === "editor";
}
