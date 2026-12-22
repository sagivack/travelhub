import "server-only";

import { createClient } from "@supabase/supabase-js";

import { ApiError } from "@/lib/api/errors";
import { IMAGE_TYPES, type ImageType } from "@/lib/validation/image";

const BUCKET = process.env.SUPABASE_BUCKET || "travelhub-images";

function publicPrefix() {
  const url = process.env.SUPABASE_URL?.replace(/\/+$/, "");
  return url ? `${url}/storage/v1/object/public/${BUCKET}/` : null;
}

/** Client créé avec la clé secrète : à n'utiliser que sur le serveur, après vérification des droits. */
function getStorage() {
  const url = process.env.SUPABASE_URL;
  const key = process.env.SUPABASE_SECRET_KEY;
  if (!url || !key) throw new ApiError(503, "Le stockage des images n'est pas encore configuré.");
  return createClient(url, key, { auth: { persistSession: false, autoRefreshToken: false } }).storage;
}

/** Adresse affichable, ou null si l'image ne vient pas de notre bucket. */
export function toDisplayableImage(imageUrl: string): string | null {
  const prefix = publicPrefix();
  return prefix && imageUrl.startsWith(prefix) ? imageUrl : null;
}

/** Envoie l'image d'un voyage et retourne son adresse publique. Crée le bucket au premier envoi. */
export async function storeTripImage(tripId: number, bytes: Uint8Array, type: ImageType): Promise<string> {
  const storage = getStorage();
  // Nom unique : une nouvelle photo a une nouvelle adresse, donc aucun cache n'affiche l'ancienne.
  const path = `voyages/${tripId}/${crypto.randomUUID()}.${IMAGE_TYPES[type]}`;
  const upload = () => storage.from(BUCKET).upload(path, bytes, { contentType: type });

  let { error } = await upload();
  if (error && /bucket not found/i.test(error.message)) {
    await storage.createBucket(BUCKET, {
      public: true, // lecture par adresse ; l'écriture exige toujours la clé secrète
      allowedMimeTypes: Object.keys(IMAGE_TYPES),
    });
    ({ error } = await upload());
  }
  if (error) {
    console.error("Supabase Storage :", error.message);
    throw new ApiError(503, "L'image n'a pas pu être enregistrée. Réessayez dans un instant.");
  }
  return storage.from(BUCKET).getPublicUrl(path).data.publicUrl;
}

/** Supprime une image devenue inutile. Un échec laisse un fichier orphelin, sans gêner l'utilisateur. */
export async function discardImage(imageUrl: string) {
  const prefix = publicPrefix();
  if (!prefix || !imageUrl.startsWith(prefix)) return;
  try {
    const { error } = await getStorage().from(BUCKET).remove([imageUrl.slice(prefix.length)]);
    if (error) console.error("Supabase Storage :", error.message);
  } catch (error) {
    console.error("Supabase Storage :", error);
  }
}
