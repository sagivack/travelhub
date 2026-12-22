import "server-only";

import { apiFetch } from "@/lib/api/client";
import { ApiError } from "@/lib/api/errors";
import { assertOk, graphqlFetch, type MutationPayload } from "@/lib/api/graphql";
import type { ParticipantInput } from "@/lib/validation/participant";
import type { Paginated, UserSummary } from "@/types/api";

/** Invite un utilisateur désigné par son nom d'utilisateur exact. */
export async function addParticipant(tripId: number, { username, role }: ParticipantInput) {
  const query = new URLSearchParams({ search: username });
  const { results } = await apiFetch<Paginated<UserSummary>>(`/users/?${query}`);
  const user = results.find((result) => result.username.toLowerCase() === username.toLowerCase());
  if (!user) {
    throw new ApiError(400, "Certaines informations sont invalides.", {
      username: [`Aucun compte ne porte le nom « ${username} ».`],
    });
  }

  const data = await graphqlFetch<{ addParticipant: MutationPayload }>(
    /* GraphQL */ `
      mutation AddParticipant($tripId: ID!, $userId: ID!, $role: String!) {
        addParticipant(tripId: $tripId, userId: $userId, role: $role) { ok errors { field messages } }
      }
    `,
    { tripId, userId: user.id, role },
  );
  try {
    assertOk(data.addParticipant);
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    // L'erreur de Django porte sur « user_id », mais le formulaire affiche « username ».
    const { user_id, ...others } = error.fieldErrors;
    throw new ApiError(error.status, error.message, user_id ? { ...others, username: user_id } : others);
  }
}

export async function removeParticipant(tripId: number, userId: number) {
  const data = await graphqlFetch<{ removeParticipant: MutationPayload }>(
    /* GraphQL */ `
      mutation RemoveParticipant($tripId: ID!, $userId: ID!) {
        removeParticipant(tripId: $tripId, userId: $userId) { ok errors { field messages } }
      }
    `,
    { tripId, userId },
  );
  assertOk(data.removeParticipant);
}
