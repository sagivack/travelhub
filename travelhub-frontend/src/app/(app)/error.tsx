"use client"; // une frontière d'erreur React est toujours un Client Component

import { useEffect } from "react";

import { Button } from "@/components/ui/button";

export default function AppError({ error, retry }: { error: unknown; retry: () => void }) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-extrabold tracking-tight">Cette page n&apos;a pas pu s&apos;afficher</h1>
      <p>Une erreur imprévue est survenue. Vos données n&apos;ont pas été touchées.</p>
      <Button onClick={() => retry()}>Réessayer</Button>
    </div>
  );
}
