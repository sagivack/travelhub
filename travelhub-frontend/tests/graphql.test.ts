import { redirect } from "next/navigation";
import { beforeEach, describe, expect, test, vi } from "vitest";

import { createActivity, fetchDestination } from "@/lib/api/destinations";
import { getAccessToken } from "@/lib/auth/session";

import { jsonResponse } from "./helpers";

vi.mock("@/lib/auth/session", () => ({ getAccessToken: vi.fn() }));
vi.mock("next/navigation", () => ({ redirect: vi.fn() }));

const fetchMock = vi.fn();
const activity = {
  name: "Musée",
  category: "culture" as const,
  date: "2027-01-02",
  start_time: "",
  cost: "24.50",
  description: "",
};

beforeEach(() => {
  fetchMock.mockReset();
  vi.stubGlobal("fetch", fetchMock);
  vi.mocked(getAccessToken).mockResolvedValue("jeton");
  vi.mocked(redirect).mockImplementation((url) => {
    throw new Error(`redirection ${url}`);
  });
});

describe("client GraphQL", () => {
  test("query : envoie l'identifiant en variable et normalise la catégorie", async () => {
    const destination = { id: "5", activities: [{ id: "1", category: "FOOD" }] };
    fetchMock.mockResolvedValue(jsonResponse(200, { data: { destination } }));

    const result = await fetchDestination("5");
    expect(result.activities[0].category).toBe("food");
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("http://django.test/graphql/");
    expect(JSON.parse(init.body).variables).toEqual({ id: "5" });
  });

  test("mutation : transmet les variables attendues par Django", async () => {
    fetchMock.mockResolvedValue(jsonResponse(200, { data: { createActivity: { ok: true, errors: [] } } }));
    await createActivity(5, activity);
    expect(JSON.parse(fetchMock.mock.calls[0][1].body).variables.input).toMatchObject({
      destinationId: 5,
      startTime: null,
      cost: "24.50",
    });
  });

  test("mutation refusée : convertit les erreurs par champ", async () => {
    const errors = [{ field: "date", messages: ["Hors du séjour."] }];
    fetchMock.mockResolvedValue(jsonResponse(200, { data: { createActivity: { ok: false, errors } } }));
    await expect(createActivity(5, activity)).rejects.toMatchObject({
      status: 400,
      fieldErrors: { date: ["Hors du séjour."] },
    });
  });

  test.each([
    ["Accès refusé.", 403],
    ["Ressource introuvable.", 404],
    ["Field 'id' expected a number", 500],
  ])("une réponse 200 contenant l'erreur « %s » devient un statut %i", async (message, status) => {
    fetchMock.mockResolvedValue(jsonResponse(200, { data: null, errors: [{ message }] }));
    await expect(createActivity(5, activity)).rejects.toMatchObject({ status });
  });

  test("ferme la session si Django exige une authentification", async () => {
    fetchMock.mockResolvedValue(jsonResponse(200, { data: null, errors: [{ message: "Authentification requise." }] }));
    await expect(createActivity(5, activity)).rejects.toThrow("redirection /session/expiree");
  });
});
