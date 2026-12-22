import { FreshOnVisit } from "@/components/fresh-on-visit";
import { BackLink } from "@/components/layout/back-link";
import { PageTitle } from "@/components/layout/page-title";
import { Alert } from "@/components/ui/alert";
import { canEdit } from "@/lib/permissions";
import type { GqlDestination } from "@/types/api";

/** Cadre des pages de formulaire rattachées à une destination ; un lecteur n'y voit pas le formulaire. */
export function EditFrame({
  destination,
  title,
  children,
}: {
  destination: GqlDestination;
  title: string;
  children: React.ReactNode;
}) {
  return (
    <>
      <BackLink href={`/voyages/${destination.trip.id}/destinations/${destination.id}`}>
        {destination.city}, {destination.country}
      </BackLink>
      <PageTitle>{title}</PageTitle>
      {canEdit(destination.trip.myRole) ? (
        <FreshOnVisit>{children}</FreshOnVisit>
      ) : (
        <Alert>Votre rôle de lecteur permet seulement de consulter ce voyage.</Alert>
      )}
    </>
  );
}
