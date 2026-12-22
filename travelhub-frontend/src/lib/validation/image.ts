export const IMAGE_TYPES = { "image/jpeg": "jpg", "image/png": "png", "image/webp": "webp" } as const;
export type ImageType = keyof typeof IMAGE_TYPES;

const MAX_SIZE = 4 * 1024 * 1024;

/** Contrôle rapide, fait dans le navigateur puis sur le serveur. Retourne un message, ou null si tout va bien. */
export function checkImage(file: unknown): string | null {
  if (!(file instanceof File) || file.size === 0) return "Choisissez une image.";
  if (!(file.type in IMAGE_TYPES)) return "Choisissez une image JPEG, PNG ou WebP.";
  if (file.size > MAX_SIZE) return "L'image dépasse 4 Mo. Choisissez-en une plus légère.";
  return null;
}

/**
 * Reconnaît le vrai format d'après les premiers octets du fichier : le nom et le type
 * annoncés par le navigateur peuvent être falsifiés.
 */
export function detectImageType(bytes: Uint8Array): ImageType | null {
  const startsWith = (signature: number[], offset = 0) => signature.every((byte, i) => bytes[offset + i] === byte);
  if (startsWith([0xff, 0xd8, 0xff])) return "image/jpeg";
  if (startsWith([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])) return "image/png";
  if (startsWith([0x52, 0x49, 0x46, 0x46]) && startsWith([0x57, 0x45, 0x42, 0x50], 8)) return "image/webp";
  return null;
}
