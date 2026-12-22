import { withdrawParticipant } from "@/actions/participants";
import { ConfirmDelete } from "@/components/confirm-delete";
import { InviteForm } from "@/components/trips/invite-form";
import { fullName, ROLE_LABELS } from "@/lib/format";
import type { TripDetail } from "@/types/api";

/** Personnes du voyage ; le propriétaire peut en inviter et en retirer. */
export function Participants({ trip }: { trip: TripDetail }) {
  const isOwner = trip.my_role === "owner";
  return (
    <section aria-labelledby="participants">
      <h2 id="participants" className="mb-4 text-2xl font-extrabold tracking-tight">
        Participants
      </h2>
      <ul className="space-y-3">
        {trip.participants.map(({ id, user, role }) => (
          <li key={id} className="flex items-start justify-between gap-2">
            <div className="min-w-0">
              <p className="font-semibold break-words">{fullName(user)}</p>
              <p className="text-sm text-muted-foreground">{ROLE_LABELS[role]}</p>
            </div>
            {isOwner && role !== "owner" && (
              <ConfirmDelete
                size="sm"
                action={withdrawParticipant.bind(null, trip.id, user.id)}
                title={`Retirer ${fullName(user)} ?`}
                description="Cette personne ne verra plus le voyage. Vous pourrez l'inviter de nouveau."
                confirmText="Retirer du voyage"
                triggerText="Retirer"
                triggerLabel={`Retirer ${fullName(user)}`}
              />
            )}
          </li>
        ))}
      </ul>
      {isOwner && <InviteForm tripId={trip.id} />}
    </section>
  );
}
