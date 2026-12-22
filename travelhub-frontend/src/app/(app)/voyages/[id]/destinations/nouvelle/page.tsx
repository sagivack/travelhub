import type { Metadata } from "next";
import { Suspense } from "react";

import { DestinationForm } from "@/components/destinations/destination-form";
import { FreshOnVisit } from "@/components/fresh-on-visit";
import { BackLink } from "@/components/layout/back-link";
import { PageSkeleton } from "@/components/layout/page-skeleton";
import { PageTitle } from "@/components/layout/page-title";
import { Alert } from "@/components/ui/alert";
import { fetchTrip } from "@/lib/api/trips";
import { load } from "@/lib/load";
import { canEdit } from "@/lib/permissions";
import { readIds } from "@/lib/route-params";

export const metadata: Metadata = { title: "Ajouter une destination" };

type Props = { params: Promise<{ id: string }> };

async function NewDestination({ params }: Props) {
  const { data: trip, error } = await load(fetchTrip((await readIds(params)).id));
  if (!trip) return <Alert variant="destructive">{error}</Alert>;
  return (
    <>
      <BackLink href={`/voyages/${trip.id}`}>{trip.title}</BackLink>
      <PageTitle>Ajouter une destination</PageTitle>
      {canEdit(trip.my_role) ? (
        <FreshOnVisit>
          <DestinationForm trip={{ id: trip.id, startDate: trip.start_date, endDate: trip.end_date }} />
        </FreshOnVisit>
      ) : (
        <Alert>Votre rôle de lecteur permet seulement de consulter ce voyage.</Alert>
      )}
    </>
  );
}

export default function NewDestinationPage({ params }: Props) {
  return (
    <Suspense fallback={<PageSkeleton />}>
      <NewDestination params={params} />
    </Suspense>
  );
}
