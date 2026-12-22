import type { Metadata } from "next";
import { Suspense } from "react";

import { ActivityForm } from "@/components/destinations/activity-form";
import { EditFrame } from "@/components/destinations/edit-frame";
import { PageSkeleton } from "@/components/layout/page-skeleton";
import { Alert } from "@/components/ui/alert";
import { loadDestination } from "@/lib/load-destination";

export const metadata: Metadata = { title: "Ajouter une activité" };

type Props = { params: Promise<{ id: string; destinationId: string }> };

async function NewActivity({ params }: Props) {
  const { data: destination, error } = await loadDestination(params);
  if (!destination) return <Alert variant="destructive">{error}</Alert>;
  const { id, trip, arrivalDate, departureDate } = destination;
  return (
    <EditFrame destination={destination} title="Ajouter une activité">
      <ActivityForm tripId={Number(trip.id)} destination={{ id: Number(id), arrivalDate, departureDate }} />
    </EditFrame>
  );
}

export default function NewActivityPage({ params }: Props) {
  return (
    <Suspense fallback={<PageSkeleton />}>
      <NewActivity params={params} />
    </Suspense>
  );
}
