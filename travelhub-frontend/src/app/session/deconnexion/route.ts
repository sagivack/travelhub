import { redirect } from "next/navigation";

import { destroySession } from "@/lib/auth/session";

/**
 * Déconnexion par un formulaire HTML ordinaire : le navigateur recharge la page,
 * ce qui efface aussi les données que Next.js gardait en mémoire.
 */
export async function POST() {
  await destroySession();
  redirect("/connexion");
}
