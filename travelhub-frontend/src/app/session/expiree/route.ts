import { redirect } from "next/navigation";

import { destroySession } from "@/lib/auth/session";

/**
 * Django a refusé le jeton. Un Server Component ne peut pas modifier les cookies :
 * il redirige donc ici, où la session est effacée avant le retour à la connexion.
 */
export async function GET() {
  await destroySession();
  redirect("/connexion?expiree=1");
}
