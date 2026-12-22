// @vitest-environment node
import { NextRequest } from "next/server";
import { beforeEach, describe, expect, test, vi } from "vitest";

import { proxy } from "@/proxy";

import { fakeJwt, jsonResponse } from "./helpers";

const fetchMock = vi.fn();

beforeEach(() => {
  fetchMock.mockReset();
  vi.stubGlobal("fetch", fetchMock);
});

function visit(path: string, cookies: Record<string, string> = {}) {
  const cookie = Object.entries(cookies)
    .map(([name, value]) => `${name}=${value}`)
    .join("; ");
  return proxy(new NextRequest(`http://localhost:3000${path}`, { headers: { cookie } }));
}

describe("protection des routes", () => {
  test("un visiteur est renvoyé à la connexion avec sa page de retour", async () => {
    const response = await visit("/tableau-de-bord");
    expect(response.headers.get("location")).toBe("http://localhost:3000/connexion?suite=%2Ftableau-de-bord");
  });

  test("un utilisateur connecté accède à la page sans appel à Django", async () => {
    const response = await visit("/tableau-de-bord", { th_access: fakeJwt(600) });
    expect(response.headers.get("location")).toBeNull();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  test("un jeton expiré est renouvelé dans un cookie httpOnly", async () => {
    const access = fakeJwt(1800);
    fetchMock.mockResolvedValue(jsonResponse(200, { access }));
    const response = await visit("/tableau-de-bord", { th_access: fakeJwt(-5), th_refresh: fakeJwt(3600) });

    expect(response.headers.get("location")).toBeNull();
    expect(response.cookies.get("th_access")).toMatchObject({ value: access, httpOnly: true });
  });

  test("un renouvellement refusé ferme la session", async () => {
    fetchMock.mockResolvedValue(jsonResponse(401, {}));
    const response = await visit("/tableau-de-bord", { th_refresh: fakeJwt(3600) });
    expect(response.headers.get("location")).toContain("expiree=1");
    expect(response.cookies.get("th_refresh")?.value).toBe("");
  });

  test("une panne de Django ne déconnecte pas l'utilisateur", async () => {
    fetchMock.mockRejectedValue(new TypeError("fetch failed"));
    const response = await visit("/tableau-de-bord", { th_refresh: fakeJwt(3600) });
    expect(response.headers.get("x-middleware-rewrite")).toContain("/indisponible");
    expect(response.cookies.get("th_refresh")).toBeUndefined();
  });

  test("un appel /api sans session reçoit 401 en JSON plutôt qu'une page", async () => {
    const response = await visit("/api/destinations/1/details");
    expect(response.status).toBe(401);
    expect(await response.json()).toHaveProperty("message");
  });

  test("un utilisateur connecté ne revoit pas la page de connexion", async () => {
    const response = await visit("/connexion", { th_access: fakeJwt(600) });
    expect(response.headers.get("location")).toBe("http://localhost:3000/tableau-de-bord");
  });
});
