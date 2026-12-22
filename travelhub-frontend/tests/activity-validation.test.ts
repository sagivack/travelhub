import { expect, test } from "vitest";

import { activitySchema, destinationSchema } from "@/lib/validation/destination";

const activity = { name: "Musée", category: "culture", date: "2027-01-02", start_time: "", cost: "", description: "" };

test("le coût accepte la virgule et devient 0 s'il est vide", () => {
  expect(activitySchema.parse({ ...activity, cost: "24,5" }).cost).toBe("24.5");
  expect(activitySchema.parse(activity).cost).toBe("0");
});

test.each(["-5", "abc", "1,234", "123456789"])("refuse le coût « %s »", (cost) => {
  expect(activitySchema.safeParse({ ...activity, cost }).success).toBe(false);
});

test("refuse un départ avant l'arrivée", () => {
  const result = destinationSchema.safeParse({
    city: "Lima",
    country: "Pérou",
    arrival_date: "2027-01-05",
    departure_date: "2027-01-02",
    notes: "",
  });
  expect(result.error?.issues[0].path).toEqual(["departure_date"]);
});
