import type { Trip } from "@/types/api";

/** Fabrique un faux JWT qui expire dans le nombre de secondes indiqué. */
export function fakeJwt(expiresIn: number) {
  const payload = { exp: Math.floor(Date.now() / 1000) + expiresIn };
  return `entete.${btoa(JSON.stringify(payload))}.signature`;
}

export function jsonResponse(status: number, body: unknown) {
  return new Response(JSON.stringify(body), { status });
}

export const trip: Trip = {
  id: 1,
  title: "Escapade en Europe",
  description: "",
  start_date: "2027-01-01",
  end_date: "2027-01-10",
  status: "confirmed",
  image_url: "",
  duration_days: 10,
  owner: { id: 1, username: "alice", first_name: "Alice", last_name: "Lemoine" },
  my_role: "owner",
  destination_count: 2,
  activity_count: 1,
  total_cost: "252.00",
  created_at: "",
  updated_at: "",
};
