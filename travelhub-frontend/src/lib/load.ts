import "server-only";

import { notFound } from "next/navigation";

import { ApiError } from "@/lib/api/errors";

type LoadResult<T> = { data: T; error?: undefined } | { data?: undefined; error: string };

/**
 * Attend une donnée de l'API pour l'afficher :
 * - 404 : page « introuvable » de Next.js, ou message si notFoundMessage est fourni ;
 * - autre erreur connue : message à montrer dans la page ;
 * - reste (redirections, bogues) : laissé à Next.js.
 */
export async function load<T>(promise: Promise<T>, notFoundMessage?: string): Promise<LoadResult<T>> {
  try {
    return { data: await promise };
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    if (error.status === 404) {
      if (!notFoundMessage) notFound();
      return { error: notFoundMessage };
    }
    return { error: error.message };
  }
}
