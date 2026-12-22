import Image from "next/image";
import Link from "next/link";

import { formatDate, formatMoney, plural, ROLE_LABELS, STATUS_LABELS } from "@/lib/format";
import { toDisplayableImage } from "@/lib/storage";
import type { Trip } from "@/types/api";

/** Ligne de voyage, à la manière d'un tableau des départs. Toute la ligne est cliquable. */
export function TripRow({ trip }: { trip: Trip }) {
  const photo = toDisplayableImage(trip.image_url);
  return (
    <li className="group relative grid gap-x-6 gap-y-1 py-4 sm:grid-cols-[9rem_1fr_auto] sm:items-center">
      <time dateTime={trip.start_date} className="font-semibold tabular-nums">
        {formatDate(trip.start_date)}
      </time>
      <div className="flex min-w-0 items-center gap-4">
        {photo && (
          // alt vide : le titre du voyage est juste à côté.
          <Image src={photo} alt="" width={96} height={64} className="h-16 w-24 shrink-0 rounded-md object-cover" />
        )}
        <div className="min-w-0">
          <Link
            href={`/voyages/${trip.id}`}
            className="text-lg leading-snug font-bold break-words decoration-signal decoration-3 underline-offset-4 outline-none group-hover:underline after:absolute after:inset-0 after:rounded-sm focus-visible:after:ring-[3px] focus-visible:after:ring-ring"
          >
            {trip.title}
          </Link>
          <p className="text-sm text-muted-foreground">
            {plural(trip.duration_days, "jour")}, {plural(trip.destination_count, "destination")},{" "}
            {plural(trip.activity_count, "activité")}
            {trip.my_role && ` (${ROLE_LABELS[trip.my_role].toLowerCase()})`}
          </p>
        </div>
      </div>
      <div className="flex items-baseline gap-4 sm:block sm:text-right">
        <p className="font-semibold tabular-nums">{formatMoney(trip.total_cost)}</p>
        <p className="text-sm text-muted-foreground">{STATUS_LABELS[trip.status]}</p>
      </div>
    </li>
  );
}
