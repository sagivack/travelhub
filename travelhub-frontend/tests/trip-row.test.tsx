import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";

import { TripRow } from "@/components/trips/trip-row";

import { trip } from "./helpers";

test("affiche un voyage avec ses dates, son budget et son statut en français", () => {
  render(<TripRow trip={trip} />);

  expect(screen.getByText("Escapade en Europe")).toBeInTheDocument();
  // Le 1er janvier ne doit pas devenir le 31 décembre à cause du fuseau horaire.
  expect(screen.getByText(/^1.*janv.*2027$/)).toBeInTheDocument();
  expect(screen.getByText(/10 jours, 2 destinations, 1 activité \(propriétaire\)/)).toBeInTheDocument();
  expect(screen.getByText(/252,00/)).toBeInTheDocument();
  expect(screen.getByText("Confirmé")).toBeInTheDocument();
});
