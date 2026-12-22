import { expect, test } from "vitest";

import { parseTripFilters, toQueryString } from "@/lib/trip-filters";

test("transmet les filtres valides à l'API", () => {
  const filters = parseTripFilters({ search: " Paris ", status: "planned", ordering: "title", page: "2" });
  expect(toQueryString(filters)).toBe("search=Paris&status=planned&ordering=title&page=2");
});

test("ignore les valeurs inconnues de l'URL", () => {
  const filters = parseTripFilters({ status: "pirate", ordering: ["a", "b"], page: "-3" });
  expect(toQueryString(filters)).toBe("ordering=-start_date");
});
