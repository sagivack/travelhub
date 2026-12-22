# Matière Première pour le Rapport Académique — TravelHub
**Cours :** INF37407 — Technologies de l'inforoute  
**Établissement :** Université du Québec à Rimouski (UQAR)  
**Session :** Automne 2026  
**Enseignant :** Pr. Yacine Yaddaden  

---

## 3.1. Présentation du projet et architecture globale

TravelHub est une plateforme web moderne dédiée à la planification collaborative de voyages. Elle offre une gestion unifiée des séjours, des étapes (destinations) et des activités planifiées, enrichie par des services tiers de géocodage, de prévisions météorologiques et de données culturelles.

L'architecture repose sur :
* **Cadriciel applicatif :** Django 5.2.18 (Python 3.12+).
* **Persistance relationnelle :** PostgreSQL 18 avec le pilote `psycopg` (v3).
* **Couche d'exposition double :**
  * **API REST :** Django REST Framework (DRF) 3.15 avec documentation interactive Swagger/ReDoc (`drf-yasg`).
  * **API GraphQL :** `graphene-django` 3.2 avec interface interactive GraphiQL.
* **Sécurité & Authentification :** Jetons asymétriques JSON Web Tokens (SimpleJWT).
* **Découpage modulaire :** Trois applications distinctes (`accounts`, `trips`, `integrations`).

### Vidéo de démonstration
* **Lien YouTube (non répertoriée) :** [https://youtu.be/92a3d1tmdZA](https://youtu.be/92a3d1tmdZA)

---

## 3.2. Modèle de données et schéma relationnel

### Schéma relationnel textuel

```
[accounts_user]
  id: BigAutoField (PK)
  username: CharField(150, UNIQUE)
  email: EmailField(254, UNIQUE)
  password: CharField(128)
  first_name: CharField(150)
  last_name: CharField(150)
  is_staff: BooleanField
  is_active: BooleanField
  date_joined: DateTimeField

[trips_trip]
  id: BigAutoField (PK)
  owner_id: BigIntegerField (FK -> accounts_user.id, CASCADE)
  title: CharField(150)
  description: TextField
  start_date: DateField
  end_date: DateField
  status: CharField(20, choices=['planned', 'confirmed', 'in_progress', 'completed', 'cancelled'])
  created_at: DateTimeField
  updated_at: DateTimeField
  CONTRAINTE CHECK: end_date >= start_date

[trips_participation]
  id: BigAutoField (PK)
  trip_id: BigIntegerField (FK -> trips_trip.id, CASCADE)
  user_id: BigIntegerField (FK -> accounts_user.id, CASCADE)
  role: CharField(10, choices=['owner', 'editor', 'viewer'])
  joined_at: DateTimeField
  CONTRAINTE UNIQUE: (trip_id, user_id)

[trips_destination]
  id: BigAutoField (PK)
  trip_id: BigIntegerField (FK -> trips_trip.id, CASCADE)
  city: CharField(100)
  country: CharField(100)
  country_code: CharField(2, blank)
  latitude: DecimalField(8, 5, null)
  longitude: DecimalField(8, 5, null)
  arrival_date: DateField
  departure_date: DateField
  notes: TextField
  created_at: DateTimeField
  CONTRAINTE CHECK: departure_date >= arrival_date

[trips_activity]
  id: BigAutoField (PK)
  destination_id: BigIntegerField (FK -> trips_destination.id, CASCADE)
  name: CharField(150)
  description: TextField
  category: CharField(20, choices=['culture', 'food', 'transport', 'lodging', 'leisure', 'other'])
  date: DateField
  start_time: TimeField(null)
  cost: DecimalField(10, 2, default=0.00)
  created_at: DateTimeField
  CONTRAINTE CHECK: cost >= 0.00
```

---

## 3.3. Justification des relations et cardinalités

1. **Relation `accounts_user` <-> `trips_trip` (Propriété 1:N) :**
   * Un utilisateur peut posséder plusieurs voyages. Un voyage possède un propriétaire unique au moment de sa création (`related_name="owned_trips"`).
2. **Relation `accounts_user` <-> `trips_trip` (Collaboration N:M via `Participation`) :**
   * Un voyage peut rassembler plusieurs utilisateurs avec des privilèges distincts (`owner`, `editor`, `viewer`).
   * La table associative `Participation` enrichit la relation avec l'attribut `role` et la date d'adhésion `joined_at`.
   * L'unicité `UniqueConstraint(fields=["trip", "user"])` interdit la duplication d'un participant dans un même séjour.
3. **Relation `trips_trip` <-> `trips_destination` (Composition 1:N) :**
   * Un voyage se compose d'une ou plusieurs étapes ordonnées dans le temps. La suppression du voyage entraîne la suppression en cascade de ses destinations (`on_delete=models.CASCADE`).
4. **Relation `trips_destination` <-> `trips_activity` (Composition 1:N) :**
   * Chaque activité est obligatoirement ancrée dans une destination spécifique, ce qui permet un calcul budgétaire granulaire au niveau de chaque ville et pour le voyage global.

---

## 3.4. Stratégie de validation des données à 3 niveaux

Pour éviter la dispersion et la duplication de code, toutes les règles métier sont définies dans `trips/validators.py` et appliquées de manière étanche :

1. **Niveau 1 : Modèles et méthodes `clean()`**
   * Règles V1 & V3 : `end_date >= start_date` et `departure_date >= arrival_date`.
   * Règle V2 : L'intervalle de la destination `[arrival_date, departure_date]` doit être strictement inclus dans les dates du voyage `[trip.start_date, trip.end_date]`.
   * Règle V4 : Non-chevauchement des séjours pour un même voyage.
   * Règle V5 : Date de l'activité comprise entre `arrival_date` et `departure_date`.
   * Règle V6 : Coût strictement positif (`cost >= 0`).
   * Règles V7 & V8 : Protection contre la réduction de dates (impossible de réduire la durée d'un voyage ou d'une destination si des étapes ou activités existantes se retrouveraient hors bornes).
   * Règle V9 : Immuabilité du rattachement (`trip` sur une destination, `destination` sur une activité).
   * Règle V10 : Interdiction des chaînes vides ou composées d'espaces (`validate_not_blank`).
2. **Niveau 2 : Serializers DRF et Mutations GraphQL**
   * Les validateurs sont invoqués lors de la validation des formulaires d'API.
   * Les mutations GraphQL réutilisent directement les serializers DRF (`TripSerializer`, `DestinationSerializer`, etc.), garantissant des messages d'erreur uniformes et en français.
3. **Niveau 3 : Contraintes physiques en base de données**
   * `CheckConstraint` pour les bornes chronologiques et financières.
   * `UniqueConstraint` pour les adresses courriel et les participations.

---

## 3.5. Transactions, atomicité et intégrité référentielle

Les opérations complexes s'appuient sur le décorateur `@transaction.atomic` de Django dans `trips/services.py` :

* **`create_trip(owner, **data)` :** Crée l'instance du voyage et insère immédiatement la participation `owner`. Si une exception survient lors de la participation, le voyage est annulé.
* **`duplicate_trip(trip, new_owner, title, start_date)` :**
  * Calcule le décalage temporel : $\Delta = \text{new\_start\_date} - \text{original\_start\_date}$.
  * Recrée le voyage au nom du nouvel utilisateur.
  * Duplique en cascade toutes les destinations en translatant `arrival_date + \Delta` et `departure_date + \Delta`.
  * Duplique toutes les activités rattachées en translatant `date + \Delta`.
  * Toute rupture de contrainte sur une activité annule l'intégralité de la copie. Le mécanisme est validé par un test unitaire de rollback (`test_services_rollback.py`).

---

## 3.6. Matrice de contrôle d'accès et gestion des permissions (RBAC)

| Entité / Action | Visiteur Anonyme | Rôle `viewer` | Rôle `editor` | Rôle `owner` |
|---|---|---|---|---|
| **Consulter le voyage et son résumé** | 401 Unauthorized | 200 OK | 200 OK | 200 OK |
| **Modifier le voyage (`title`, `dates`)** | 401 Unauthorized | 403 Forbidden | 403 Forbidden | 200 OK |
| **Supprimer le voyage** | 401 Unauthorized | 403 Forbidden | 403 Forbidden | 204 No Content |
| **Dupliquer le voyage** | 401 Unauthorized | 201 Created | 201 Created | 201 Created |
| **Gérer les participants (ajouter, retirer)** | 401 Unauthorized | 403 Forbidden | 403 Forbidden | 200 / 201 / 204 |
| **Créer / Modifier / Supprimer une destination** | 401 Unauthorized | 403 Forbidden | 200 / 201 / 204 | 200 / 201 / 204 |
| **Créer / Modifier / Supprimer une activité** | 401 Unauthorized | 403 Forbidden | 200 / 201 / 204 | 200 / 201 / 204 |
| **Consulter un voyage étranger** | 401 Unauthorized | 404 Not Found | 404 Not Found | 404 Not Found |

---

## 3.7. Interface d'administration Django

L'interface `/admin/` a été personnalisée (`admin.site.site_header = "Administration TravelHub"`) :
* **`TripAdmin` :** Intègre deux `TabularInline` pour éditer en direct les participants (`ParticipationInline`) et les étapes (`DestinationInline`). Affiche le nombre de destinations annoté dynamiquement et inclut une action personnalisée « Marquer comme terminé ».
* **`DestinationAdmin` :** Intègre un `TabularInline` pour les activités. Les coordonnées géographiques (`latitude`, `longitude`, `country_code`) sont configurées en `readonly_fields`.
* **`ActivityAdmin` :** Permet la modification instantanée du montant dans la vue en liste grâce à `list_editable = ("cost",)`.

---

## 3.8. Conception et mise en œuvre de l'API REST

Conforme aux principes RESTful :
* Routes cohérentes via `DefaultRouter` : `/api/trips/`, `/api/destinations/`, `/api/activities/`.
* Filtrage puissant via `django-filter` (`TripFilter`, `DestinationFilter`, `ActivityFilter`) permettant des recherches textuelles, par plage de dates ou par catégories multiples.
* Actions personnalisées :
  * `/api/trips/{id}/summary/` : Agrégation des dépenses totales et de la ventilation catégorielle sans générer de jointures cartésiennes faussées.
  * `/api/trips/{id}/duplicate/` : Duplication avec translation temporelle.
  * `/api/trips/{id}/participants/` et `/participants/{user_id}/` : Gestion fine des membres.
  * `/api/destinations/{id}/details/`, `/weather/`, `/country/` : Enrichissements tiers.

---

## 3.9. Documentation interactive (Swagger UI et OpenAPI)

* Intégration de `drf-yasg` générant un schéma OpenAPI 2.0 complet sur `/swagger/` et `/redoc/`.
* Prise en charge du protocole de sécurité Bearer Token via le bouton **Authorize**.
* Toutes les actions personnalisées sont annotées avec `@swagger_auto_schema` (descriptions françaises, schémas de requête et réponses HTTP documentées).
* Prise en compte du paramètre `swagger_fake_view` pour éviter l'évaluation de requêtes sur des utilisateurs anonymes lors de la génération automatique du schéma.

---

## 3.10. Intégrations externes (Open-Meteo REST et Countries GraphQL)

1. **Open-Meteo Géocodage (REST) :**
   * Endpoint : `https://geocoding-api.open-meteo.com/v1/search`.
   * Détermination de la latitude, longitude, code pays et fuseau horaire.
   * Algorithme de correspondance : pays ISO-2 -> nom de pays normalisé sans accents -> population maximale.
2. **Open-Meteo Prévisions Météo (REST) :**
   * Endpoint : `https://api.open-meteo.com/v1/forecast`.
   * Calcul de l'intersection du séjour avec la fenêtre maximale de 16 jours.
   * Décodage des codes météorologiques WMO en libellés français clairs.
3. **Countries API (GraphQL) :**
   * Endpoint : `https://countries.trevorblades.com/graphql`.
   * Sélection optimisée des champs (capitale, devise, continent, langues natives).
   * Traitement des codes multi-devises (`"USD,USN,USS"` découpé en tableau JSON).

---

## 3.11. Résilience, isolation des pannes et stratégies de cache

* **Tolérance aux pannes :** Le service `build_destination_details()` isole chaque source tierce. Si Open-Meteo est indisponible (`ExternalServiceError`), la section `weather` adopte le statut `"unavailable"` pendant que les données internes et les informations de pays (`country`) sont correctement délivrées avec un code HTTP 200.
* **Stratégie de mise en cache mémoire (`LocMemCache`) :**
  * Géocodage : clé `geo:<ville>:<pays>`, expiration 24 heures.
  * Informations pays : clé `country:<code>`, expiration 24 heures.
  * Prévisions météo : clé `weather:<lat>:<lon>:<debut>:<fin>`, expiration 30 minutes.
  * Règle de sécurité : les réponses en erreur (timeouts, 500) ne sont **jamais** mises en cache.

---

## 3.12. Conception et mise en œuvre de l'API GraphQL (Graphene)

* **Point d'accès unique :** `/graphql/` avec interface interactive GraphiQL.
* **Authentification JWT intégrée (`JWTGraphQLView`) :** Interception de l'en-tête `Authorization: Bearer <token>` et injection transparente dans `info.context.user`.
* **Prévention du sous-chargement (under-fetching) :** Extraction imbriquée en un seul appel :
  ```graphql
  query {
    trips {
      title
      destinations {
        city
        activities { name cost }
      }
    }
  }
  ```
* **Parité stricte des mutations :** Chaque mutation GraphQL instancie le serializer DRF correspondant. En cas d'erreur de saisie, `ok: false` et une liste d'objets typés `FieldError(field, messages)` sont retournés sans lever d'exception non gérée.

---

## 3.13. Mesures de sécurité

1. **Broken Object Level Authorization (BOLA / IDOR) :** Éliminé par filtrage obligatoire sur `Participation.objects.filter(user=request.user)`. Un identifiant de voyage étranger passé dans l'URL renvoie systématiquement une erreur 404 (non divulgation de l'existence de la ressource).
2. **Confidentialité des mots de passe et données personnelles :**
   * Les mots de passe ne sont jamais sérialisés en sortie.
   * L'adresse courriel n'est exposée qu'au propriétaire du compte sur `/api/auth/me/` et `query { me }` ; elle est masquée lors des recherches de collaborateurs (`/api/users/`).
3. **Protection contre les injections SQL :** Utilisation exclusive de l'ORM Django paramétré, excluant toute requête SQL brute concaténée.
4. **Configuration CORS :** Liste blanche stricte issue des variables d'environnement (`CORS_ALLOWED_ORIGINS`). Bannissement absolu de `CORS_ALLOW_ALL_ORIGINS = True`.
5. **Variables d'environnement :** Gestion des secrets (clé secrète Django, accès PostgreSQL, timeouts) via `python-dotenv` sans versionner le fichier `.env`.

---

## 3.14. Stratégie de tests automatisés et bilan de couverture

* **Approche sans appels réseau réels :** Tous les tests tiers exploitent `unittest.mock.patch` pour simuler réponses positives, erreurs HTTP 500, timeouts et structures JSON corrompues.
* **Exécution sur véritable base PostgreSQL :** Utilisation de la base temporaire `test_travelhub`.
* **Répartition des tests automatisés :**
  * `accounts.tests.test_auth` (9 tests) : Inscription, JWT, profil `me`, recherche utilisateurs.
  * `trips.tests.test_models` (16 tests) : Contraintes de modèles, validations V1 à V10, `clean()`.
  * `trips.tests.test_admin` (6 tests) : Vues d'administration et action « Marquer comme terminé ».
  * `trips.tests.test_permissions` (4 tests) : Matrice d'autorisation (owner, editor, viewer).
  * `trips.tests.test_api_trips` (5 tests) : ViewSets, résumés financiers, duplication.
  * `trips.tests.test_services_rollback` (2 tests) : Atomicité et rollback lors des transactions.
  * `trips.tests.test_swagger` (3 tests) : Disponibilité des schémas OpenAPI et bouton Authorize.
  * `integrations.tests.test_open_meteo` (11 tests) : Géocodage, météo, limite 16 jours, codes WMO, cache.
  * `integrations.tests.test_countries` (7 tests) : GraphQL Countries, multi-devises, erreurs, cache.
  * `integrations.tests.test_services` (4 tests) : Agrégation `build_destination_details` et isolation des pannes.
  * `trips.tests.test_destination_actions` (8 tests) : Endpoints `/details/`, `/weather/`, `/country/`.
  * `trips.tests.test_graphql` (15 tests) : Authentification, requêtes imbriquées, mutations, validation DRF.
  * `trips.tests.test_seed_demo` (2 tests) : Génération et réinitialisation idempotente des jeux de données.
* **Résultat global :** **93 tests réussis sur 93 (100 % succès).**
