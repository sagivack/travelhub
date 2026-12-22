import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, test, vi } from "vitest";

import { EnrichedInfo } from "@/components/destinations/enriched-info";
import type { DestinationDetails } from "@/types/api";

import { jsonResponse } from "./helpers";

const details: DestinationDetails = {
  weather: {
    status: "ok",
    message: null,
    data: {
      current: { temperature: 7.4, apparentTemperature: 5, windSpeed: 12, description: "Pluie faible" },
      daily: [],
      message: "Prévisions disponibles uniquement jusqu'à 16 jours à l'avance.",
    },
  },
  country: { status: "unavailable", message: "Le service Countries est inaccessible.", data: null },
};

const fetchMock = vi.fn();

beforeEach(() => {
  fetchMock.mockReset();
  vi.stubGlobal("fetch", fetchMock);
});

test("affiche la météo même si le service des pays est en panne", async () => {
  fetchMock.mockResolvedValue(jsonResponse(200, details));
  render(<EnrichedInfo destinationId="5" />);

  expect(screen.getByRole("status")).toBeInTheDocument();
  expect(await screen.findByText("Pluie faible")).toBeInTheDocument();
  expect(screen.getByText(/7,4/)).toBeInTheDocument();
  expect(screen.getByText("Le service Countries est inaccessible.")).toBeInTheDocument();
});

test("permet de réessayer après une erreur", async () => {
  fetchMock.mockRejectedValueOnce(new TypeError("fetch failed"));
  render(<EnrichedInfo destinationId="5" />);
  expect(await screen.findByRole("alert")).toHaveTextContent("n'ont pas pu être chargées");

  fetchMock.mockResolvedValueOnce(jsonResponse(200, details));
  await userEvent.click(screen.getByRole("button", { name: "Réessayer" }));
  expect(await screen.findByText("Pluie faible")).toBeInTheDocument();
});
