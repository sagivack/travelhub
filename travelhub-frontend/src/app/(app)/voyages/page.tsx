import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { PageTitle } from "@/components/layout/page-title";
import { Pagination } from "@/components/pagination";
import { TripFilterForm } from "@/components/trips/trip-filter-form";
import { TripList, TripListSkeleton } from "@/components/trips/trip-list";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { fetchTrips } from "@/lib/api/trips";
import { plural } from "@/lib/format";
import { load } from "@/lib/load";
import { hasActiveFilters, parseTripFilters, type RawSearchParams, toQueryString, type TripFilters } from "@/lib/trip-filters";

export const metadata: Metadata = { title: "Voyages" };

type Props = { searchParams: Promise<RawSearchParams> };

async function Results({ filters }: { filters: TripFilters }) {
  const { data, error } = await load(fetchTrips(filters), "Cette page de résultats n'existe pas ou plus.");
  if (!data) {
    return (
      <div className="space-y-4">
        <Alert variant="destructive">{error}</Alert>
        {filters.page > 1 && (
          <Button asChild variant="outline">
            <Link href={`/voyages?${toQueryString({ ...filters, page: 1 })}`}>Revenir à la première page</Link>
          </Button>
        )}
      </div>
    );
  }
  if (data.count === 0) {
    return hasActiveFilters(filters) ? (
      <p>Aucun voyage ne correspond à ces filtres.</p>
    ) : (
      <p>Vous n&apos;avez pas encore de voyage. Créez le premier avec le bouton « Créer un voyage ».</p>
    );
  }
  return (
    <>
      <p className="text-sm text-muted-foreground">{plural(data.count, "voyage")}</p>
      <TripList trips={data.results} />
      <Pagination
        page={filters.page}
        hasNext={data.next !== null}
        hrefFor={(page) => `/voyages?${toQueryString({ ...filters, page })}`}
      />
    </>
  );
}

async function FilteredTrips({ searchParams }: Props) {
  const filters = parseTripFilters(await searchParams);
  const key = toQueryString(filters);
  return (
    <div className="space-y-8">
      {/* key : le formulaire reprend les valeurs de l'URL après « Effacer les filtres ». */}
      <TripFilterForm key={`filtres-${key}`} filters={filters} />
      <Suspense key={key} fallback={<TripListSkeleton />}>
        <Results filters={filters} />
      </Suspense>
    </div>
  );
}

export default function TripsPage({ searchParams }: Props) {
  return (
    <>
      <PageTitle
        actions={
          <Button asChild>
            <Link href="/voyages/nouveau">Créer un voyage</Link>
          </Button>
        }
      >
        Voyages
      </PageTitle>
      <Suspense fallback={<TripListSkeleton />}>
        <FilteredTrips searchParams={searchParams} />
      </Suspense>
    </>
  );
}
