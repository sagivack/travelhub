import { describe, expect, test } from "vitest";

import { HOME_PATH, safePath } from "@/lib/auth/safe-path";
import { registerSchema } from "@/lib/validation/auth";
import { parseForm } from "@/lib/validation/form-state";

const valid = {
  username: "alice",
  email: "alice@exemple.com",
  first_name: "",
  last_name: "",
  password: "Voyage2027!",
  password2: "Voyage2027!",
};

function parse(changes: Partial<typeof valid>) {
  const formData = new FormData();
  for (const [name, value] of Object.entries({ ...valid, ...changes })) formData.set(name, value);
  return parseForm(registerSchema, formData);
}

describe("formulaire d'inscription", () => {
  test("accepte une saisie valide", () => {
    expect(parse({}).ok).toBe(true);
  });

  test.each([
    ["email", { email: "alice" }],
    ["username", { username: "alice dupont" }],
    ["password", { password: "12345678", password2: "12345678" }],
    ["password2", { password2: "autre" }],
  ])("refuse un champ %s invalide", (field, changes) => {
    const result = parse(changes);
    expect(result.ok).toBe(false);
    if (!result.ok) {
      expect(Object.keys(result.state.fieldErrors!)).toEqual([field]);
      // Un mot de passe ne doit jamais être renvoyé dans le formulaire.
      expect(result.state.values).not.toHaveProperty("password");
      expect(result.state.values).not.toHaveProperty("password2");
    }
  });
});

test("la redirection après connexion reste dans l'application", () => {
  expect(safePath("/voyages/3?onglet=carte")).toBe("/voyages/3?onglet=carte");
  for (const bad of ["https://pirate.com", "//pirate.com", "/\\pirate.com", "/\t/pirate.com", null]) {
    expect(safePath(bad)).toBe(HOME_PATH);
  }
});
