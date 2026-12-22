import Link from "next/link";

import { PageTitle } from "@/components/layout/page-title";
import { Button } from "@/components/ui/button";

/** Django répond 404 aussi pour un voyage privé : on ne révèle pas s'il existe. */
export default function TripNotFound() {
  return (
    <>
      <PageTitle>Voyage introuvable</PageTitle>
      <p className="mb-6">Ce voyage n&apos;existe pas, ou vous n&apos;en faites pas partie.</p>
      <Button asChild>
        <Link href="/voyages">Voir mes voyages</Link>
      </Button>
    </>
  );
}
