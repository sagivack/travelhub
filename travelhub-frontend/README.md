# TravelHub, front-end (INF37407, TP2)

Interface Next.js (App Router, TypeScript, Tailwind CSS, shadcn/ui) du back-end Django TravelHub.

## Lancer le projet en local

Prérequis : Node.js 22 et le back-end TravelHub démarré sur `http://127.0.0.1:8000`.

```bash
npm install
cp .env.example .env.local      # PowerShell : Copy-Item .env.example .env.local
# Dans .env.local : TRAVELHUB_API_URL=http://127.0.0.1:8000
# Facultatif, pour les photos : SUPABASE_URL et SUPABASE_SECRET_KEY
npm run dev                     # http://localhost:3000
```

Comptes de démonstration : ceux de `python manage.py seed_demo` (alice, bob, charlie).

| Commande | Rôle |
|---|---|
| `npm test` | Tests Vitest et React Testing Library |
| `npm run lint`, `npm run typecheck` | Qualité du code et typage |
| `npm run build` puis `npm start` | Version de production |

## Organisation

| Dossier | Contenu |
|---|---|
| `src/app` | Pages et layouts. `(auth)` : publiques ; `(app)` : protégées |
| `src/proxy.ts` | Protection des routes et renouvellement du jeton (le « middleware » de Next.js 16) |
| `src/actions` | Server Actions appelées par les formulaires |
| `src/hooks` | Hook commun aux formulaires (`useValidatedForm`) |
| `src/lib/api` | Accès à l'API Django (REST : `client.ts` ; GraphQL : `graphql.ts`) et traduction des erreurs |
| `src/lib/auth` | Cookies de session et règles des jetons |
| `src/lib/storage.ts` | Images dans Supabase Storage (serveur seulement) |
| `src/lib/validation` | Schémas Zod, utilisés dans le navigateur et sur le serveur |
| `src/components` | Composants réutilisables (`ui` : base shadcn/ui) |
| `src/types` | Types TypeScript des données de l'API |
| `tests` | Tests automatisés |

## Comment fonctionne la connexion

1. Le formulaire valide la saisie dans le navigateur, puis appelle la Server Action `login`.
2. Le serveur Next.js demande les deux jetons JWT à Django (`/api/auth/token/`).
3. Il les place dans deux cookies `httpOnly`. Le navigateur les renvoie, mais JavaScript ne peut pas les lire.
4. À chaque page, `proxy.ts` vérifie la présence et l'échéance du jeton. S'il est expiré (30 min), il en demande
   un nouveau à Django. Sans session valide, il redirige vers `/connexion`.
5. `apiFetch` ajoute le jeton à chaque appel. Si Django répond 401, la session est effacée.

**Pourquoi un cookie `httpOnly` plutôt que `localStorage` ?** Un script malveillant (XSS) peut lire `localStorage`, pas
un cookie `httpOnly`. De plus, les Server Components n'ont pas accès à `localStorage`. Les attributs `SameSite=Lax` et
`Secure` (en production) limitent les requêtes venant d'autres sites et l'envoi hors HTTPS.

**Pourquoi le proxy ne suffit-il pas ?** Il lit la date d'expiration sans vérifier la signature, car seul Django possède
la clé. C'est donc Django qui autorise réellement chaque requête.

## Composants et stratégies de rendu (pour le rapport)

| Page | Type | Rendu | Justification |
|---|---|---|---|
| `/connexion` | Page serveur, formulaire client | Hybride | Titre prérendu ; paramètres d'URL lus à la requête ; le formulaire réagit à la saisie |
| `/inscription` | Page serveur, formulaire client | Statique, puis interactif dans le navigateur | Contenu identique pour tous |
| `/tableau-de-bord` | Serveur | Hybride (statique et SSR en streaming) | Titres immédiats ; données privées lues avec le cookie, sans exposer le jeton |
| `/voyages` | Serveur | Hybride (SSR en streaming) | Filtres et page lus dans l'URL : lien partageable, aucun JavaScript propre à la page |
| `/voyages/nouveau`, `/voyages/[id]/modifier` | Page serveur, formulaire client | Hybride | Voyage lu côté serveur ; validation immédiate dans le navigateur |
| `/voyages/[id]` | Serveur, bouton de suppression client | Hybride (SSR en streaming) | Données privées toujours à jour ; seule la confirmation est interactive |
| `/voyages/[id]/destinations/[destinationId]` | Serveur, bloc météo et pays client | Hybride : SSR pour la destination, CSR pour la météo et le pays | Les services externes peuvent être lents ou en panne : la page n'attend pas, et on peut réessayer sans la recharger |
| Formulaires de destination et d'activité | Page serveur, formulaire client | Hybride | Dates du voyage lues côté serveur ; validation immédiate dans le navigateur |

`"use client"` est réservé à ce qui réagit dans le navigateur : formulaires (`useActionState`, `useFormStatus`), bloc météo
(`useEffect`), menu (`usePathname`), fenêtre de confirmation et page d'erreur (exigence de React), ainsi que `Label` (basé sur Radix).

## Voyages avec l'API REST

| Action | Requête Django | Code |
|---|---|---|
| Lister, filtrer, trier | `GET /api/trips/?status=&country=&search=&ordering=&page=` | `fetchTrips` |
| Consulter | `GET /api/trips/<id>/` | `fetchTrip` |
| Créer | `POST /api/trips/` | `saveTrip`, `createTrip` |
| Modifier | `PATCH /api/trips/<id>/` | `saveTrip`, `updateTrip` |
| Supprimer | `DELETE /api/trips/<id>/` | `removeTrip`, `deleteTrip` |

- **Double validation** : le schéma Zod `tripSchema` sert dans le navigateur, puis dans la Server Action. Django applique
  ensuite ses propres règles (par exemple, refuser des dates qui excluraient une destination).
- **Mise à jour de l'interface** : les lectures utilisent `cache: "no-store"`, et `revalidatePath` fait relire les pages
  déjà visitées après chaque modification.
- **Droits** : les boutons « Modifier » et « Supprimer » n'apparaissent que pour le propriétaire. C'est un confort
  d'affichage : Django refuse la requête dans tous les cas.

## Destinations, activités et participants avec l'API GraphQL

| Action | Opération | Code |
|---|---|---|
| Lire une destination et ses activités | query `destination` | `fetchDestination` |
| Lire la météo et le pays | query `destinationDetails` | `fetchDestinationDetails` |
| Gérer les destinations | mutations `createDestination`, `updateDestination`, `deleteDestination` | `lib/api/destinations.ts` |
| Gérer les activités | mutations `createActivity`, `updateActivity`, `deleteActivity` | `lib/api/destinations.ts` |
| Inviter ou retirer une personne | mutations `addParticipant`, `removeParticipant` | `lib/api/participants.ts` |

- **Pourquoi GraphQL ici ?** La page d'une destination a besoin de la destination, de son voyage et de ses activités :
  une seule requête suffit, avec seulement les champs affichés. REST convient bien aux voyages, avec ses filtres et sa
  pagination.
- **Variables** : les valeurs saisies sont envoyées dans `variables`, jamais collées dans le texte de la requête.
- **Erreurs** : GraphQL répond souvent 200 même en cas d'échec. `graphqlFetch` lit donc `errors`, et `assertOk` lit les
  erreurs de validation des mutations. Les deux produisent la même `ApiError` que REST.
- **Météo et pays** : le navigateur appelle `/api/destinations/<id>/details` (Route Handler Next.js), qui ajoute le jeton
  et interroge Django. Le navigateur ne contacte jamais Open-Meteo ni Countries directement.

## Photos avec Supabase Storage

1. Le navigateur vérifie le format (JPEG, PNG, WebP) et la taille (4 Mo), puis appelle la Server Action `uploadTripImage`.
2. Le serveur demande le voyage à Django : seul le propriétaire peut continuer.
3. Il contrôle les premiers octets du fichier, car le nom et le type annoncés peuvent être falsifiés.
4. Il envoie le fichier dans le bucket avec la clé secrète, puis enregistre l'adresse publique dans `Trip.image_url` (Django).
5. L'ancienne photo est supprimée du bucket. Si Django refuse, c'est le nouveau fichier qui est retiré.

- **Pourquoi passer par le serveur ?** L'authentification est gérée par Django, donc Supabase ne connaît pas nos
  utilisateurs. La clé secrète donne tous les droits : `server-only` empêche de l'importer dans un Client Component.
- **Pourquoi l'adresse est-elle dans Django ?** PostgreSQL reste la seule source des données métier, et l'API renvoie
  la photo avec le voyage, sans requête de plus.
- **Bucket public** : créé automatiquement au premier envoi. Toute personne qui possède l'adresse d'une photo peut la
  voir ; les noms de fichiers aléatoires la rendent impossible à deviner. L'écriture exige toujours la clé.
