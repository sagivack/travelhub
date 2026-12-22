import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { removeDestination } from "@/actions/destinations";
import { ConfirmDelete } from "@/components/confirm-delete";
import { ActivityList } from "@/components/destinations/activity-list";
import { EnrichedInfo } from "@/components/destinations/enriched-info";
import { Facts } from "@/components/facts";
import { BackLink } from "@/components/layout/back-link";
import { PageSkeleton } from "@/components/layout/page-skeleton";
import { PageTitle } from "@/components/layout/page-title";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { formatDate, formatMoney, plural } from "@/lib/format";
import { loadDestination } from "@/lib/load-destination";
import { canEdit } from "@/lib/permissions";

export const metadata: Metadata = { title: "Destination" };

type Props = { params: Promise<{ id: string; destinationId: string }> };

async function DestinationContent({ params }: Props) {
  const { data: destination, error } = await loadDestination(params);
  if (!destination) return <Alert variant="destructive">{error}</Alert>;

  const { trip, activities } = destination;
  const baseUrl = `/voyages/${trip.id}/destinations/${destination.id}`;
  const editable = canEdit(trip.myRole);

  return (
    <>
      <BackLink href={`/voyages/${trip.id}`}>{trip.title}</BackLink>
      <PageTitle
        actions={
          editable && (
            <>
              <Button asChild variant="outline">
                <Link href={`${baseUrl}/modifier`}>Modifier</Link>
              </Button>
              <ConfirmDelete
                action={removeDestination.bind(null, Number(trip.id), Number(destination.id))}
                title={`Supprimer « ${destination.city} » ?`}
                description={`La destination sera retirée du voyage, avec ${plural(activities.length, "activité")}. Cette action est définitive.`}
                confirmText="Supprimer la destination"
              />
            </>
          )
        }
      >
        {destination.city}, {destination.country}
      </PageTitle>
      <Facts
        items={[
          ["Arrivée", formatDate(destination.arrivalDate)],
          ["Départ", formatDate(destination.departureDate)],
          ["Budget", formatMoney(destination.totalCost)],
        ]}
      />
      {destination.notes && <p className="mb-10 max-w-prose break-words whitespace-pre-line">{destination.notes}</p>}
      <div className="grid gap-10 lg:grid-cols-[1fr_20rem]">
        <section aria-labelledby="activites" className="min-w-0">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <h2 id="activites" className="text-2xl font-extrabold tracking-tight">
              Activités
            </h2>
            {editable && (
              <Button asChild size="sm">
                <Link href={`${baseUrl}/activites/nouvelle`}>Ajouter une activité</Link>
              </Button>
            )}
          </div>
          <ActivityList activities={activities} baseUrl={baseUrl} editable={editable} />
        </section>
        {/* key : après un changement de ville, la météo est redemandée. */}
        <EnrichedInfo key={`${destination.city}-${destination.country}-${destination.arrivalDate}-${destination.departureDate}`} destinationId={destination.id} />
      </div>
    </>
  );
}

export default function DestinationPage({ params }: Props) {
  return (
    <Suspense fallback={<PageSkeleton />}>
      <DestinationContent params={params} />
    </Suspense>
  );
}
