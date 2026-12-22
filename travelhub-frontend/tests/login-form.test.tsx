import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, test, vi } from "vitest";

import { login } from "@/actions/auth";
import { LoginForm } from "@/components/auth/login-form";

vi.mock("@/actions/auth", () => ({ login: vi.fn() }));

beforeEach(() => {
  vi.mocked(login).mockReset();
});

test("signale les champs vides sans appeler le serveur", async () => {
  render(<LoginForm />);
  await userEvent.click(screen.getByRole("button", { name: "Se connecter" }));

  expect(await screen.findByText("Entrez votre nom d'utilisateur.")).toBeInTheDocument();
  expect(screen.getByLabelText("Mot de passe")).toBeInvalid();
  expect(login).not.toHaveBeenCalled();
});

test("envoie la saisie, puis affiche l'erreur du serveur en gardant le nom d'utilisateur", async () => {
  vi.mocked(login).mockResolvedValue({
    message: "Nom d'utilisateur ou mot de passe incorrect.",
    values: { username: "alice" },
  });
  render(<LoginForm nextPath="/tableau-de-bord" />);
  await userEvent.type(screen.getByLabelText("Nom d'utilisateur"), "alice");
  await userEvent.type(screen.getByLabelText("Mot de passe"), "mauvais");
  await userEvent.click(screen.getByRole("button", { name: "Se connecter" }));

  expect(await screen.findByRole("alert")).toHaveTextContent("incorrect");
  const sent = vi.mocked(login).mock.calls[0][0];
  expect(Object.fromEntries(sent)).toMatchObject({
    username: "alice",
    password: "mauvais",
    suite: "/tableau-de-bord",
  });
  expect(screen.getByLabelText("Nom d'utilisateur")).toHaveValue("alice");
  expect(screen.getByLabelText("Mot de passe")).toHaveValue("");
});
