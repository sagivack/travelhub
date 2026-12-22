import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { PageTitle } from "@/components/layout/page-title";
import { TripList, TripListSkeleton } from "@/components/trips/trip-list";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { fetchTrips, fetchUpcomingTrips } from "@/lib/api/trips";
import { plural } from "@/lib/format";
import { load } from "@/lib/load";
import { parseTripFilters } from "@/lib/trip-filters";

export const metadata: Metadata = { title: "Tableau de bord" };

async function UpcomingTrips() {
  const { data, error } = await load(fetchUpcomingTrips());
  if (!data) return <Alert variant="destructive" className="my-4">{error}</Alert>;
  if (data.results.length === 0) {
    return <p className="py-4 text-muted-foreground">Aucun départ prévu pour le moment.</p>;
  }
  return <TripList trips={data.results} />;
}

/** Les cinq voyages les plus récents ; la liste complète est sur /voyages. */
async function RecentTrips() {
  const { data, error } = await load(fetchTrips(parseTripFilters({})));
  if (!data) return <Alert variant="destructive" className="my-4">{error}</Alert>;
  if (data.count === 0) {
    return <p className="py-4 text-muted-foreground">Vous n&apos;avez pas encore de voyage.</p>;
  }
  return (
    <>
      <TripList trips={data.results.slice(0, 5)} />
      <Button asChild variant="outline" size="sm" className="mt-2">
        <Link href="/voyages">{data.count > 1 ? `Voir les ${plural(data.count, "voyage")}` : "Voir la liste"}</Link>
      </Button>
    </>
  );
}

/**
 * Rendu hybride : les titres sont prérendus, puis chaque liste arrive du serveur
 * dès qu'elle est prête grâce à Suspense.
 */
export default function DashboardPage() {
  return (
    <>
      <PageTitle
        actions={
          <Button asChild>
            <Link href="/voyages/nouveau">Créer un voyage</Link>
          </Button>
        }
      >
        Tableau de bord
      </PageTitle>
      <div className="space-y-8">
        <section aria-labelledby="a-venir" className="rounded-lg border bg-card px-5 pt-5 pb-1 sm:px-6">
          <h2 id="a-venir" className="text-xl font-bold">
            Prochains départs
          </h2>
          <Suspense fallback={<TripListSkeleton />}>
            <UpcomingTrips />
          </Suspense>
        </section>
        <section aria-labelledby="recents" className="px-5 sm:px-6">
          <h2 id="recents" className="text-xl font-bold">
            Mes voyages
          </h2>
          <Suspense fallback={<TripListSkeleton />}>
            <RecentTrips />
          </Suspense>
        </section>
      </div>
    </>
  );
}
