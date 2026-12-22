import { notFound } from "next/navigation";

/** Vérifie que les identifiants de l'URL sont des nombres avant de les envoyer à l'API. */
export async function readIds<T extends Record<string, string>>(params: Promise<T>): Promise<T> {
  const ids = await params;
  if (!Object.values(ids).every((id) => /^\d{1,18}$/.test(id))) notFound();
  return ids;
}
