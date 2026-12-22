import "server-only";

import { notFound } from "next/navigation";

import { fetchDestination } from "@/lib/api/destinations";
import { load } from "@/lib/load";
import { readIds } from "@/lib/route-params";

/** Charge la destination de l'URL et vérifie qu'elle appartient bien au voyage de l'URL. */
export async function loadDestination(params: Promise<{ id: string; destinationId: string }>) {
  const { id, destinationId } = await readIds(params);
  const result = await load(fetchDestination(destinationId));
  if (result.data && result.data.trip.id !== id) notFound();
  return result;
}
