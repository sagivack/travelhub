import Link from "next/link";

import { PageTitle } from "@/components/layout/page-title";
import { Button } from "@/components/ui/button";

export default function DestinationNotFound() {
  return (
    <>
      <PageTitle>Destination ou activité introuvable</PageTitle>
      <p className="mb-6">Elle a peut-être été supprimée, ou vous ne faites pas partie de ce voyage.</p>
      <Button asChild>
        <Link href="/voyages">Voir mes voyages</Link>
      </Button>
    </>
  );
}
