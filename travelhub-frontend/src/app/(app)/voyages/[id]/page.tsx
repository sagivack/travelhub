import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { Suspense } from "react";

import { removeTrip } from "@/actions/trips";
import { ConfirmDelete } from "@/components/confirm-delete";
import { Facts } from "@/components/facts";
import { BackLink } from "@/components/layout/back-link";
import { PageSkeleton } from "@/components/layout/page-skeleton";
import { PageTitle } from "@/components/layout/page-title";
import { Participants } from "@/components/trips/participants";
import { TripPhotoForm } from "@/components/trips/trip-photo-form";
import { TripItinerary } from "@/components/trips/trip-itinerary";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { fetchTrip } from "@/lib/api/trips";
import { formatDate, formatMoney, plural, STATUS_LABELS } from "@/lib/format";
import { load } from "@/lib/load";
import { canEdit } from "@/lib/permissions";
import { readIds } from "@/lib/route-params";
import { toDisplayableImage } from "@/lib/storage";

type Props = { params: Promise<{ id: string }> };

export const metadata: Metadata = { title: "Détail du voyage" };

async function TripDetails({ params }: Props) {
  const { data: trip, error } = await load(fetchTrip((await readIds(params)).id));
  if (!trip) return <Alert variant="destructive">{error}</Alert>;

  const photo = toDisplayableImage(trip.image_url);
  const content = `${plural(trip.destination_count, "destination")} et ${plural(trip.activity_count, "activité")}`;
  return (
    <>
      <PageTitle
        actions={
          // Simple confort d'affichage : c'est Django qui interdit réellement la modification.
          trip.my_role === "owner" && (
            <>
              <Button asChild variant="outline">
                <Link href={`/voyages/${trip.id}/modifier`}>Modifier</Link>
              </Button>
              <ConfirmDelete
                action={removeTrip.bind(null, trip.id)}
                title={`Supprimer « ${trip.title} » ?`}
                description={`Le voyage sera supprimé pour tous les participants, avec ${content}. Cette action est définitive.`}
                confirmText="Supprimer le voyage"
              />
            </>
          )
        }
      >
        {trip.title}
      </PageTitle>
      {photo && (
        <div className="relative mb-6 aspect-[4/3] overflow-hidden rounded-lg bg-muted sm:aspect-[5/2]">
          <Image
            src={photo}
            alt={`Photo du voyage « ${trip.title} »`}
            fill
            preload
            sizes="(min-width: 1024px) 976px, 100vw"
            className="object-cover"
          />
        </div>
      )}
      <Facts
        items={[
          ["Dates", `${formatDate(trip.start_date)} au ${formatDate(trip.end_date)}`],
          ["Durée", plural(trip.duration_days, "jour")],
          ["Statut", STATUS_LABELS[trip.status]],
          ["Budget", formatMoney(trip.total_cost)],
        ]}
      />
      {trip.description && <p className="mb-10 max-w-prose break-words whitespace-pre-line">{trip.description}</p>}
      <div className="grid gap-10 lg:grid-cols-[1fr_16rem]">
        <section aria-labelledby="itineraire" className="min-w-0">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <h2 id="itineraire" className="text-2xl font-extrabold tracking-tight">
              Itinéraire
            </h2>
            {canEdit(trip.my_role) && (
              <Button asChild size="sm">
                <Link href={`/voyages/${trip.id}/destinations/nouvelle`}>Ajouter une destination</Link>
              </Button>
            )}
          </div>
          <TripItinerary trip={trip} />
        </section>
        <div>
          <Participants trip={trip} />
          {trip.my_role === "owner" && <TripPhotoForm tripId={trip.id} hasPhoto={photo !== null} />}
        </div>
      </div>
    </>
  );
}

export default function TripPage({ params }: Props) {
  return (
    <>
      <BackLink href="/voyages">Voyages</BackLink>
      <Suspense fallback={<PageSkeleton />}>
        <TripDetails params={params} />
      </Suspense>
    </>
  );
}
