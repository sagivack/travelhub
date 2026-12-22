import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, test, vi } from "vitest";

import { saveTrip } from "@/actions/trips";
import { TripForm } from "@/components/trips/trip-form";

vi.mock("@/actions/trips", () => ({ saveTrip: vi.fn() }));

const trip = {
  id: 7,
  title: "Japon",
  description: "",
  start_date: "2027-06-01",
  end_date: "2027-06-15",
  status: "confirmed" as const,
};

beforeEach(() => {
  vi.mocked(saveTrip).mockReset();
});

test("refuse une date de fin avant le début, sans appeler le serveur ni perdre la saisie", async () => {
  render(<TripForm />);
  await userEvent.type(screen.getByLabelText("Titre"), "Pérou");
  await userEvent.type(screen.getByLabelText("Début"), "2027-05-10");
  await userEvent.type(screen.getByLabelText("Fin"), "2027-05-01");
  await userEvent.selectOptions(screen.getByLabelText("Statut"), "Confirmé");
  await userEvent.click(screen.getByRole("button", { name: "Créer le voyage" }));

  expect(await screen.findByText(/La date de fin doit être/)).toBeInTheDocument();
  expect(saveTrip).not.toHaveBeenCalled();
  expect(screen.getByLabelText("Titre")).toHaveValue("Pérou");
  expect(screen.getByLabelText("Statut")).toHaveValue("confirmed");
});

test("préremplit la modification et affiche le refus de Django", async () => {
  vi.mocked(saveTrip).mockResolvedValue({
    message: "Impossible : la destination « Tokyo » sortirait des dates du voyage.",
    values: { ...trip, id: "7", end_date: "2027-06-02" },
  });
  render(<TripForm trip={trip} />);
  expect(screen.getByLabelText("Titre")).toHaveValue("Japon");
  await userEvent.clear(screen.getByLabelText("Fin"));
  await userEvent.type(screen.getByLabelText("Fin"), "2027-06-02");
  await userEvent.click(screen.getByRole("button", { name: "Enregistrer" }));

  expect(await screen.findByRole("alert")).toHaveTextContent("Tokyo");
  expect(vi.mocked(saveTrip).mock.calls[0][0]).toBe(7);
  expect(screen.getByLabelText("Fin")).toHaveValue("2027-06-02");
});
