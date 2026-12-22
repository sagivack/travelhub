import { ArrowRight } from "lucide-react";
import Link from "next/link";

import { formatDate, formatMoney, formatTime } from "@/lib/format";
import type { TripDetail } from "@/types/api";

/** Étapes du voyage dans l'ordre, chacune avec ses activités. */
export function TripItinerary({ trip }: { trip: TripDetail }) {
  if (trip.destinations.length === 0) {
    return <p className="text-muted-foreground">Aucune destination pour le moment.</p>;
  }
  return (
    <ol className="space-y-6">
      {trip.destinations.map((destination) => (
        <li key={destination.id} className="rounded-lg border bg-card p-5 sm:p-6">
          <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
            <h3 className="min-w-0 text-xl font-bold break-words">
              <Link
                href={`/voyages/${trip.id}/destinations/${destination.id}`}
                className="rounded-sm underline decoration-signal decoration-3 underline-offset-4 outline-none hover:decoration-ink focus-visible:ring-[3px] focus-visible:ring-ring"
              >
                {destination.city}, {destination.country}
              </Link>
            </h3>
            <p className="font-semibold tabular-nums">{formatMoney(destination.total_cost)}</p>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">
            Du {formatDate(destination.arrival_date)} au {formatDate(destination.departure_date)}
          </p>
          {destination.notes && <p className="mt-3 break-words whitespace-pre-line">{destination.notes}</p>}
          {destination.activities.length === 0 ? (
            <p className="mt-4 text-sm text-muted-foreground">Aucune activité prévue.</p>
          ) : (
            <ul className="mt-4 divide-y divide-border border-t">
              {destination.activities.map((activity) => (
                <li key={activity.id} className="grid gap-x-6 py-3 sm:grid-cols-[9rem_1fr_auto] sm:items-baseline">
                  <span className="text-sm tabular-nums">
                    {formatDate(activity.date)}
                    {activity.start_time && `, ${formatTime(activity.start_time)}`}
                  </span>
                  <span className="min-w-0 break-words">
                    <span className="font-semibold">{activity.name}</span>{" "}
                    <span className="text-sm text-muted-foreground">({activity.category_label})</span>
                  </span>
                  <span className="text-sm tabular-nums">{formatMoney(activity.cost)}</span>
                </li>
              ))}
            </ul>
          )}
          <Link
            href={`/voyages/${trip.id}/destinations/${destination.id}`}
            className="mt-4 inline-flex items-center gap-2 rounded-sm text-sm font-semibold underline-offset-4 outline-none hover:underline focus-visible:ring-[3px] focus-visible:ring-ring"
          >
            {/* sr-only : distingue les liens quand le voyage a plusieurs villes. */}
            Voir la météo et les activités<span className="sr-only"> de {destination.city}</span>
            <ArrowRight aria-hidden className="size-4" />
          </Link>
        </li>
      ))}
    </ol>
  );
}
