import { TripRow } from "@/components/trips/trip-row";
import { Skeleton } from "@/components/ui/skeleton";
import type { Trip } from "@/types/api";

export function TripList({ trips }: { trips: Trip[] }) {
  return (
    <ul className="divide-y divide-border">
      {trips.map((trip) => (
        <TripRow key={trip.id} trip={trip} />
      ))}
    </ul>
  );
}

export function TripListSkeleton() {
  return (
    <div role="status" aria-label="Chargement des voyages" className="space-y-4 py-4">
      <Skeleton className="h-12" />
      <Skeleton className="h-12" />
      <Skeleton className="h-12" />
    </div>
  );
}
