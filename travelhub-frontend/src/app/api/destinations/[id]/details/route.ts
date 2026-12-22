import { NextResponse } from "next/server";

import { fetchDestinationDetails } from "@/lib/api/destinations";
import { ApiError } from "@/lib/api/errors";

/**
 * Relais entre le navigateur et Django pour la météo et le pays : le navigateur
 * n'a pas accès au jeton, c'est donc le serveur Next.js qui l'ajoute.
 */
export async function GET(_request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!/^\d{1,18}$/.test(id)) return NextResponse.json({ message: "Identifiant invalide." }, { status: 404 });
  try {
    return NextResponse.json(await fetchDestinationDetails(id));
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    return NextResponse.json({ message: error.message }, { status: error.status || 503 });
  }
}
