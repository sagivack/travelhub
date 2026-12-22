import type { Metadata } from "next";

import { MessagePage } from "@/components/layout/message-page";
import { Button } from "@/components/ui/button";

export const metadata: Metadata = { title: "Service indisponible" };

/** Affichée par le proxy quand Django ne répond pas au renouvellement du jeton. */
export default function UnavailablePage() {
  return (
    <MessagePage title="TravelHub ne répond pas">
      <p>Le serveur est momentanément injoignable. Vous êtes toujours connecté : réessayez dans un instant.</p>
      <Button asChild>
        {/* Lien ordinaire : force un vrai rechargement de la page. */}
        <a href="/">Réessayer</a>
      </Button>
    </MessagePage>
  );
}
