import Link from "next/link";

import { Button } from "@/components/ui/button";

interface PaginationProps {
  page: number;
  hasNext: boolean;
  hrefFor: (page: number) => string;
}

export function Pagination({ page, hasNext, hrefFor }: PaginationProps) {
  if (page === 1 && !hasNext) return null;
  return (
    <nav aria-label="Pagination" className="flex items-center justify-between gap-4 border-t pt-4">
      {page > 1 ? (
        <Button asChild variant="outline" size="sm">
          <Link href={hrefFor(page - 1)}>Précédent</Link>
        </Button>
      ) : (
        <span />
      )}
      <span className="text-sm">Page {page}</span>
      {hasNext ? (
        <Button asChild variant="outline" size="sm">
          <Link href={hrefFor(page + 1)}>Suivant</Link>
        </Button>
      ) : (
        <span />
      )}
    </nav>
  );
}
