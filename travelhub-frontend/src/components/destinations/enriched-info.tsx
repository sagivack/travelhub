"use client";

import { useCallback, useEffect, useState } from "react";

import { CountryPanel } from "@/components/destinations/country-panel";
import { WeatherPanel } from "@/components/destinations/weather-panel";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import type { DestinationDetails } from "@/types/api";

type State =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; details: DestinationDetails };

async function requestDetails(destinationId: string, signal?: AbortSignal): Promise<State> {
  const failure = { status: "error", message: "Les informations n'ont pas pu être chargées." } as const;
  try {
    const response = await fetch(`/api/destinations/${destinationId}/details`, { signal });
    // Session terminée : recharger la page laisse le proxy renvoyer vers la connexion.
    if (response.status === 401 || response.redirected) {
      window.location.reload();
      return { status: "loading" };
    }
    if (!response.ok) return failure;
    return { status: "ready", details: (await response.json()) as DestinationDetails };
  } catch {
    return failure;
  }
}

/**
 * Météo et pays, chargés par le navigateur (CSR). Ces services externes peuvent être lents ou en
 * panne : la page s'affiche sans les attendre, et on peut réessayer sans la recharger.
 */
export function EnrichedInfo({ destinationId }: { destinationId: string }) {
  const [state, setState] = useState<State>({ status: "loading" });

  useEffect(() => {
    const controller = new AbortController();
    requestDetails(destinationId, controller.signal).then((next) => {
      if (!controller.signal.aborted) setState(next);
    });
    return () => controller.abort();
  }, [destinationId]);

  const retry = useCallback(async () => {
    setState({ status: "loading" });
    setState(await requestDetails(destinationId));
  }, [destinationId]);

  if (state.status === "loading") {
    return (
      <div role="status" aria-label="Chargement de la météo et du pays" className="space-y-6">
        <Skeleton className="h-52" />
        <Skeleton className="h-40" />
      </div>
    );
  }

  const canRetry =
    state.status === "error" ||
    state.details.weather.status === "unavailable" ||
    state.details.country.status === "unavailable";

  return (
    <div className="space-y-8">
      {state.status === "error" ? (
        <Alert variant="destructive">{state.message}</Alert>
      ) : (
        <>
          <WeatherPanel weather={state.details.weather} />
          <CountryPanel country={state.details.country} />
        </>
      )}
      {canRetry && (
        <Button variant="outline" size="sm" onClick={retry}>
          Réessayer
        </Button>
      )}
    </div>
  );
}
