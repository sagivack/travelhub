import { Skeleton } from "@/components/ui/skeleton";

export function PageSkeleton() {
  return (
    <div role="status" aria-label="Chargement de la page" className="space-y-6">
      <Skeleton className="h-12 max-w-md" />
      <Skeleton className="h-20" />
      <Skeleton className="h-64" />
    </div>
  );
}
