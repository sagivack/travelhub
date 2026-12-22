export const HOME_PATH = "/tableau-de-bord";

/**
 * Page où aller après la connexion. N'accepte qu'un chemin interne, sinon un lien
 * piégé (?suite=https://site-malveillant) pourrait détourner l'utilisateur.
 */
export function safePath(value: unknown): string {
  if (typeof value !== "string" || !value.startsWith("/")) return HOME_PATH;
  const base = "http://travelhub.interne";
  try {
    const url = new URL(value, base);
    return url.origin === base && !value.includes("\\") ? url.pathname + url.search : HOME_PATH;
  } catch {
    return HOME_PATH;
  }
}
