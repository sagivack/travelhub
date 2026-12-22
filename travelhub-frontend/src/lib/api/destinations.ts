import "server-only";

import { cache } from "react";

import { assertOk, graphqlFetch, type MutationPayload } from "@/lib/api/graphql";
import type { ActivityInput, DestinationInput } from "@/lib/validation/destination";
import type { ActivityCategory, DestinationDetails, GqlDestination } from "@/types/api";

const DESTINATION_QUERY = /* GraphQL */ `
  query Destination($id: ID!) {
    destination(id: $id) {
      id
      city
      country
      arrivalDate
      departureDate
      notes
      totalCost
      trip { id title startDate endDate myRole }
      activities { id name description category date startTime cost }
    }
  }
`;

export const fetchDestination = cache(async (id: string): Promise<GqlDestination> => {
  const { destination } = await graphqlFetch<{ destination: GqlDestination }>(DESTINATION_QUERY, { id });
  return {
    ...destination,
    // Graphene transforme les choix Django en énumération : « CULTURE » au lieu de « culture ».
    activities: destination.activities.map((activity) => ({
      ...activity,
      category: activity.category.toLowerCase() as ActivityCategory,
    })),
  };
});

/** Ne demande que les blocs affichés : c'est l'intérêt de GraphQL ici. */
const DETAILS_QUERY = /* GraphQL */ `
  query DestinationDetails($id: ID!) {
    destinationDetails(id: $id) {
      weather {
        status
        message
        data {
          message
          current { temperature apparentTemperature windSpeed description }
          daily { date temperatureMin temperatureMax precipitationSum description }
        }
      }
      country {
        status
        message
        data { name native capital emoji continent currencies languages }
      }
    }
  }
`;

export async function fetchDestinationDetails(id: string) {
  const data = await graphqlFetch<{ destinationDetails: DestinationDetails }>(DETAILS_QUERY, { id });
  return data.destinationDetails;
}

function toDestinationVariables(data: DestinationInput) {
  return {
    city: data.city,
    country: data.country,
    arrivalDate: data.arrival_date,
    departureDate: data.departure_date,
    notes: data.notes,
  };
}

type SavedDestination = MutationPayload & { destination: { id: string } };

export async function createDestination(tripId: number, data: DestinationInput) {
  const { createDestination: payload } = await graphqlFetch<{ createDestination: SavedDestination }>(
    /* GraphQL */ `
      mutation CreateDestination($input: DestinationInput!) {
        createDestination(input: $input) { ok destination { id } errors { field messages } }
      }
    `,
    { input: { tripId, ...toDestinationVariables(data) } },
  );
  return assertOk(payload).destination;
}

export async function updateDestination(id: number, data: DestinationInput) {
  const { updateDestination: payload } = await graphqlFetch<{ updateDestination: SavedDestination }>(
    /* GraphQL */ `
      mutation UpdateDestination($id: ID!, $input: DestinationUpdateInput!) {
        updateDestination(id: $id, input: $input) { ok destination { id } errors { field messages } }
      }
    `,
    { id, input: toDestinationVariables(data) },
  );
  return assertOk(payload).destination;
}

export async function deleteDestination(id: number) {
  const data = await graphqlFetch<{ deleteDestination: MutationPayload }>(
    /* GraphQL */ `
      mutation DeleteDestination($id: ID!) {
        deleteDestination(id: $id) { ok errors { field messages } }
      }
    `,
    { id },
  );
  assertOk(data.deleteDestination);
}

function toActivityVariables(data: ActivityInput) {
  return {
    name: data.name,
    category: data.category,
    date: data.date,
    startTime: data.start_time || null,
    cost: data.cost,
    description: data.description,
  };
}

export async function createActivity(destinationId: number, data: ActivityInput) {
  const { createActivity: payload } = await graphqlFetch<{ createActivity: MutationPayload }>(
    /* GraphQL */ `
      mutation CreateActivity($input: ActivityInput!) {
        createActivity(input: $input) { ok errors { field messages } }
      }
    `,
    { input: { destinationId, ...toActivityVariables(data) } },
  );
  assertOk(payload);
}

export async function updateActivity(id: number, data: ActivityInput) {
  const { updateActivity: payload } = await graphqlFetch<{ updateActivity: MutationPayload }>(
    /* GraphQL */ `
      mutation UpdateActivity($id: ID!, $input: ActivityUpdateInput!) {
        updateActivity(id: $id, input: $input) { ok errors { field messages } }
      }
    `,
    { id, input: toActivityVariables(data) },
  );
  assertOk(payload);
}

export async function deleteActivity(id: number) {
  const data = await graphqlFetch<{ deleteActivity: MutationPayload }>(
    /* GraphQL */ `
      mutation DeleteActivity($id: ID!) {
        deleteActivity(id: $id) { ok errors { field messages } }
      }
    `,
    { id },
  );
  assertOk(data.deleteActivity);
}
