import { beforeEach, describe, expect, test, vi } from "vitest";

import { uploadTripImage } from "@/actions/trip-image";
import { ApiError } from "@/lib/api/errors";
import { fetchTrip, setTripImage } from "@/lib/api/trips";
import { discardImage, storeTripImage } from "@/lib/storage";

vi.mock("next/cache", () => ({ revalidatePath: vi.fn() }));
vi.mock("@/lib/api/trips", () => ({ fetchTrip: vi.fn(), setTripImage: vi.fn() }));
vi.mock("@/lib/storage", () => ({ discardImage: vi.fn(), storeTripImage: vi.fn() }));

const PNG = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];

function form(bytes: number[], type = "image/png") {
  const file = new File([new Uint8Array(bytes)], "photo.png", { type });
  // jsdom ne fournit pas arrayBuffer() sur File.
  file.arrayBuffer = async () => new Uint8Array(bytes).buffer;
  const formData = new FormData();
  formData.set("image", file);
  vi.spyOn(formData, "get").mockReturnValue(file);
  return formData;
}

beforeEach(() => {
  vi.mocked(fetchTrip).mockReset().mockResolvedValue({ my_role: "owner", image_url: "ancienne" } as never);
  vi.mocked(setTripImage).mockReset();
  vi.mocked(discardImage).mockReset();
  vi.mocked(storeTripImage).mockReset().mockResolvedValue("nouvelle");
});

describe("envoi d'une photo de voyage", () => {
  test("enregistre l'adresse dans Django et supprime l'ancienne photo", async () => {
    expect(await uploadTripImage(7, form(PNG))).toEqual({});
    expect(setTripImage).toHaveBeenCalledWith(7, "nouvelle");
    expect(discardImage).toHaveBeenCalledWith("ancienne");
  });

  test("refuse un éditeur sans rien envoyer à Supabase", async () => {
    vi.mocked(fetchTrip).mockResolvedValue({ my_role: "editor", image_url: "" } as never);
    expect((await uploadTripImage(7, form(PNG))).message).toContain("propriétaire");
    expect(storeTripImage).not.toHaveBeenCalled();
  });

  test("refuse un faux PNG et un format non permis", async () => {
    expect((await uploadTripImage(7, form([60, 104, 116, 109, 108]))).message).toContain("image valide");
    expect((await uploadTripImage(7, form(PNG, "image/svg+xml"))).message).toContain("JPEG");
    expect(storeTripImage).not.toHaveBeenCalled();
  });

  test("retire le fichier envoyé si Django refuse la modification", async () => {
    vi.mocked(setTripImage).mockRejectedValue(new ApiError(403, "Refusé."));
    expect(await uploadTripImage(7, form(PNG))).toEqual({ message: "Refusé." });
    expect(discardImage).toHaveBeenCalledWith("nouvelle");
    expect(discardImage).not.toHaveBeenCalledWith("ancienne");
  });
});
