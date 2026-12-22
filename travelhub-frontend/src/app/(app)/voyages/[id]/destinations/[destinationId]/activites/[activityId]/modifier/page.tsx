import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { ActivityForm } from "@/components/destinations/activity-form";
import { EditFrame } from "@/components/destinations/edit-frame";
import { PageSkeleton } from "@/components/layout/page-skeleton";
import { Alert } from "@/components/ui/alert";
import { loadDestination } from "@/lib/load-destination";

export const metadata: Metadata = { title: "Modifier l'activité" };

type Props = { params: Promise<{ id: string; destinationId: string; activityId: string }> };

async function EditActivity({ params }: Props) {
  const { data: destination, error } = await loadDestination(params);
  if (!destination) return <Alert variant="destructive">{error}</Alert>;

  const { activityId } = await params;
  const activity = destination.activities.find(({ id }) => id === activityId);
  if (!activity) notFound();

  const { id, trip, arrivalDate, departureDate } = destination;
  return (
    <EditFrame destination={destination} title="Modifier l'activité">
      <ActivityForm
        tripId={Number(trip.id)}
        destination={{ id: Number(id), arrivalDate, departureDate }}
        activity={{
          id: Number(activity.id),
          name: activity.name,
          category: activity.category,
          date: activity.date,
          start_time: activity.startTime?.slice(0, 5) ?? "",
          cost: activity.cost.replace(".", ","),
          description: activity.description,
        }}
      />
    </EditFrame>
  );
}

export default function EditActivityPage({ params }: Props) {
  return (
    <Suspense fallback={<PageSkeleton />}>
      <EditActivity params={params} />
    </Suspense>
  );
}
