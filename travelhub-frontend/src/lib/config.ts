import "server-only";

/** Adresse du back-end Django. Lue à l'exécution, jamais envoyée au navigateur. */
export function getApiUrl(): string {
  const url = process.env.TRAVELHUB_API_URL;
  if (!url) {
    throw new Error("La variable d'environnement TRAVELHUB_API_URL est manquante (voir .env.example).");
  }
  return url.replace(/\/+$/, "");
}
