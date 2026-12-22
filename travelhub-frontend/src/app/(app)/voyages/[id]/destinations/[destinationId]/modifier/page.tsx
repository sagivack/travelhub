import type { Metadata } from "next";
import { Suspense } from "react";

import { DestinationForm } from "@/components/destinations/destination-form";
import { EditFrame } from "@/components/destinations/edit-frame";
import { PageSkeleton } from "@/components/layout/page-skeleton";
import { Alert } from "@/components/ui/alert";
import { loadDestination } from "@/lib/load-destination";

export const metadata: Metadata = { title: "Modifier la destination" };

type Props = { params: Promise<{ id: string; destinationId: string }> };

async function EditDestination({ params }: Props) {
  const { data: destination, error } = await loadDestination(params);
  if (!destination) return <Alert variant="destructive">{error}</Alert>;
  const { trip } = destination;
  return (
    <EditFrame destination={destination} title="Modifier la destination">
      <DestinationForm
        trip={{ id: Number(trip.id), startDate: trip.startDate, endDate: trip.endDate }}
        destination={{
          id: Number(destination.id),
          city: destination.city,
          country: destination.country,
          arrival_date: destination.arrivalDate,
          departure_date: destination.departureDate,
          notes: destination.notes,
        }}
      />
    </EditFrame>
  );
}

export default function EditDestinationPage({ params }: Props) {
  return (
    <Suspense fallback={<PageSkeleton />}>
      <EditDestination params={params} />
    </Suspense>
  );
}
