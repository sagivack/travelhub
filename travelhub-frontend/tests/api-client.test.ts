import { redirect } from "next/navigation";
import { beforeEach, describe, expect, test, vi } from "vitest";

import { apiFetch } from "@/lib/api/client";
import { getAccessToken } from "@/lib/auth/session";

import { jsonResponse } from "./helpers";

vi.mock("@/lib/auth/session", () => ({ getAccessToken: vi.fn() }));
vi.mock("next/navigation", () => ({ redirect: vi.fn() }));

const fetchMock = vi.fn();

beforeEach(() => {
  fetchMock.mockReset();
  vi.stubGlobal("fetch", fetchMock);
  vi.mocked(getAccessToken).mockResolvedValue("jeton");
  // Comme le vrai redirect(), interrompt l'exécution.
  vi.mocked(redirect).mockImplementation((url) => {
    throw new Error(`redirection ${url}`);
  });
});

describe("apiFetch", () => {
  test("transmet le jeton et renvoie les données", async () => {
    fetchMock.mockResolvedValue(jsonResponse(200, { count: 0 }));
    await expect(apiFetch("/trips/")).resolves.toEqual({ count: 0 });

    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("http://django.test/api/trips/");
    expect(init.headers.get("Authorization")).toBe("Bearer jeton");
  });

  test("transforme les erreurs 400 de Django en erreurs par champ", async () => {
    fetchMock.mockResolvedValue(jsonResponse(400, { title: ["Ce champ est obligatoire."] }));
    await expect(apiFetch("/trips/", { method: "POST", body: {} })).rejects.toMatchObject({
      status: 400,
      fieldErrors: { title: ["Ce champ est obligatoire."] },
    });
  });

  test("remplace le message anglais d'une ressource introuvable", async () => {
    fetchMock.mockResolvedValue(jsonResponse(404, { detail: "No Trip matches the given query." }));
    await expect(apiFetch("/trips/9/")).rejects.toThrow("Cette ressource n'existe pas");
  });

  test("ferme la session si Django refuse le jeton", async () => {
    fetchMock.mockResolvedValue(jsonResponse(401, {}));
    await expect(apiFetch("/trips/")).rejects.toThrow("redirection /session/expiree");
  });

  test("signale une panne réseau et masque le détail des erreurs 500", async () => {
    fetchMock.mockRejectedValueOnce(new TypeError("fetch failed"));
    await expect(apiFetch("/trips/")).rejects.toMatchObject({
      status: 0,
      message: expect.stringContaining("injoignable"),
    });
    fetchMock.mockResolvedValueOnce(jsonResponse(500, { detail: "Traceback secret" }));
    await expect(apiFetch("/trips/")).rejects.toThrow("Une erreur est survenue sur le serveur.");
  });
});
