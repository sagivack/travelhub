import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { FreshOnVisit } from "@/components/fresh-on-visit";
import { PageTitle } from "@/components/layout/page-title";
import { TripForm } from "@/components/trips/trip-form";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { fetchTrip } from "@/lib/api/trips";
import { load } from "@/lib/load";
import { readIds } from "@/lib/route-params";

export const metadata: Metadata = { title: "Modifier le voyage" };

type Props = { params: Promise<{ id: string }> };

async function EditTrip({ params }: Props) {
  const { data: trip, error } = await load(fetchTrip((await readIds(params)).id));
  if (!trip) return <Alert variant="destructive">{error}</Alert>;
  if (trip.my_role !== "owner") {
    return (
      <div className="space-y-5">
        <Alert>Seul le propriétaire du voyage peut le modifier.</Alert>
        <Button asChild variant="outline">
          <Link href={`/voyages/${trip.id}`}>Retour au voyage</Link>
        </Button>
      </div>
    );
  }
  // On ne transmet au navigateur que les champs utiles au formulaire.
  const { id, title, description, start_date, end_date, status } = trip;
  return <FreshOnVisit><TripForm trip={{ id, title, description, start_date, end_date, status }} /></FreshOnVisit>;
}

export default function EditTripPage({ params }: Props) {
  return (
    <>
      <PageTitle>Modifier le voyage</PageTitle>
      <Suspense fallback={<Skeleton className="h-96 max-w-2xl" />}>
        <EditTrip params={params} />
      </Suspense>
    </>
  );
}
