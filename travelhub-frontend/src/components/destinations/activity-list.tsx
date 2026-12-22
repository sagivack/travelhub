import Link from "next/link";

import { removeActivity } from "@/actions/destinations";
import { ConfirmDelete } from "@/components/confirm-delete";
import { Button } from "@/components/ui/button";
import { CATEGORY_LABELS, formatDate, formatMoney, formatTime } from "@/lib/format";
import type { GqlActivity } from "@/types/api";

interface ActivityListProps {
  activities: GqlActivity[];
  /** Adresse de la destination, base des liens de modification. */
  baseUrl: string;
  editable: boolean;
}

export function ActivityList({ activities, baseUrl, editable }: ActivityListProps) {
  if (activities.length === 0) return <p className="text-muted-foreground">Aucune activité pour le moment.</p>;
  return (
    <ul className="divide-y divide-border rounded-lg border bg-card px-5 sm:px-6">
      {activities.map((activity) => (
        <li key={activity.id} className="py-4">
          <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
            <h3 className="min-w-0 text-lg font-bold break-words">{activity.name}</h3>
            <p className="font-semibold tabular-nums">{formatMoney(activity.cost)}</p>
          </div>
          <p className="text-sm text-muted-foreground tabular-nums">
            {formatDate(activity.date)}
            {activity.startTime && `, ${formatTime(activity.startTime)}`} ({CATEGORY_LABELS[activity.category]})
          </p>
          {activity.description && (
            <p className="mt-2 max-w-prose break-words whitespace-pre-line">{activity.description}</p>
          )}
          {editable && (
            <div className="mt-2 -ml-3 flex gap-1">
              <Button asChild variant="ghost" size="sm">
                <Link href={`${baseUrl}/activites/${activity.id}/modifier`} aria-label={`Modifier ${activity.name}`}>
                  Modifier
                </Link>
              </Button>
              <ConfirmDelete
                size="sm"
                action={removeActivity.bind(null, Number(activity.id))}
                title={`Supprimer « ${activity.name} » ?`}
                description="L'activité sera retirée du voyage et du budget. Cette action est définitive."
                confirmText="Supprimer l'activité"
                triggerLabel={`Supprimer ${activity.name}`}
              />
            </div>
          )}
        </li>
      ))}
    </ul>
  );
}
