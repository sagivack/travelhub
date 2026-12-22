import type { Metadata } from "next";
import { Suspense } from "react";

import { FreshOnVisit } from "@/components/fresh-on-visit";
import { PageTitle } from "@/components/layout/page-title";
import { TripForm } from "@/components/trips/trip-form";
import { Skeleton } from "@/components/ui/skeleton";

export const metadata: Metadata = { title: "Créer un voyage" };

export default function NewTripPage() {
  return (
    <>
      <PageTitle>Créer un voyage</PageTitle>
      <Suspense fallback={<Skeleton className="h-96 max-w-2xl" />}>
        <FreshOnVisit><TripForm /></FreshOnVisit>
      </Suspense>
    </>
  );
}
