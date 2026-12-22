# Registre des Décisions Architecturales (ADR) — TravelHub

Ce document consigne les choix de conception, les orientations techniques et l'absence d'écarts par rapport au cahier des charges officiel (`TRAVELHUB_SPEC.md`) pour le projet **TravelHub** (INF37407 — Technologies de l'inforoute, UQAR).

---

## 1. Découpage modulaire en applications Django

* **Décision** : Structurer le projet en trois applications distinctes et découplées :
  * `accounts` : Modèle utilisateur personnalisé, cycle de vie des comptes et authentification.
  * `trips` : Entités métier principales (`Trip`, `Participation`, `Destination`, `Activity`), règles de validation, API REST et GraphQL.
  * `integrations` : Clients HTTP tiers (Open-Meteo REST et Countries GraphQL), gestion des caches et résilience.
* **Justification** : Principe de responsabilité unique (SRP). L'application `integrations` peut évoluer ou accueillir de nouvelles API externes sans impacter le schéma de données des voyages.

---

## 2. Persistance PostgreSQL et intégrité des données

* **Décision** : Bannir formellement SQLite et standardiser l'intégralité du cycle de développement et de test sur PostgreSQL 18 avec le pilote moderne `psycopg` (v3).
* **Justification** :
  * Support complet des contraintes natives `CheckConstraint` (vérification de la chronologie des dates `end_date >= start_date`, `departure_date >= arrival_date` et coût positif `cost >= 0`).
  * Cohérence stricte entre les environnements de test et de production : le test runner Django provisionne une véritable base PostgreSQL temporaire (`test_travelhub`), garantissant le comportement des verrous transactionnels et des contraintes d'intégrité.

---

## 3. Stratégie de validation à trois niveaux

* **Décision** : Implémenter une chaîne de validation sans duplication de logique :
  1. **Niveau 1 (Modèles & Méthodes `clean()`)** : Centralisation des règles V1 à V10 dans `trips/validators.py`. Les modèles appellent ces validateurs dans leur méthode `clean()`.
  2. **Niveau 2 (Serializers DRF & Mutations GraphQL)** : Les serializers DRF exécutent les validations métier dès la désérialisation. Les mutations GraphQL instancient directement ces mêmes serializers DRF avec le contexte de la requête (`context={"request": info.context}`), garantissant une stricte parité des règles et des messages d'erreur.
  3. **Niveau 3 (Base de données)** : Contraintes d'intégrité `CheckConstraint` et `UniqueConstraint` (`UniqueConstraint(fields=["trip", "user"])`).
* **Justification** : Évite toute divergence entre l'interface d'administration Django, les points d'accès REST et le schéma GraphQL.

---

## 4. Gestion transactionnelle et atomicité

* **Décision** : Encapsuler `create_trip` et `duplicate_trip` dans des transactions atomiques décorées par `@transaction.atomic` au sein de `trips/services.py`.
* **Justification** :
  * Lors de la création d'un voyage, la participation du propriétaire (`owner`) doit impérativement être créée simultanément. En cas d'échec, aucun voyage orphelin n'est persisté.
  * Lors de la duplication, la réplication en cascade des destinations et activités avec recalcul du décalage temporel (`delta = new_start_date - original_start_date`) est garantie indivisible. En cas d'anomalie sur une sous-activité, le voyage dupliqué est immédiatement annulé (rollback testé par `test_services_rollback.py`).

---

## 5. Contrôle d'accès et prévention du Broken Access Control

* **Décision** :
  * Filtrage strict à la source dans tous les ViewSets (`get_queryset()`) et résolveurs GraphQL (`resolve_trips`, `resolve_trip`, etc.) : seuls les voyages rattachés à une participation active de l'utilisateur connecté sont accessibles.
  * Permissions objet personnalisées `IsTripOwner` et `CanEditTripContent` :
    * `owner` : contrôle absolu (création, modification, suppression, gestion des participants).
    * `editor` : droit d'écriture sur le contenu (destinations, activités), lecture seule sur le voyage parent, interdiction de supprimer le voyage.
    * `viewer` : consultation uniquement (`GET`, `HEAD`, `OPTIONS`), toute tentative de mutation renvoie `403 Forbidden` ou `GraphQLError("Accès refusé.")`.
* **Justification** : Prévention rigoureuse de l'infaillibilité OWASP Broken Object Level Authorization (BOLA).

---

## 6. Intégrations externes résilientes et isolation des pannes

* **Décision** :
  * **Open-Meteo REST** :
    * Géocodage insensible à la casse et aux accents via `unicodedata.normalize` avec correspondance par pays ou population maximale. Mise en cache mémoire de 24 heures.
    * Météo : gestion stricte de la limite de prévision à 16 jours. Si le séjour est hors fenêtre, `forecast_available: false` est renvoyé avec un message informatif sans déclencher d'exception. Mise en cache de 30 minutes.
  * **Countries GraphQL** :
    * Requête GraphQL ciblée ne demandant que les champs nécessaires.
    * Gestion des devises multiples séparées par des virgules (`"USD,USN,USS"` découpé en liste). Mise en cache de 24 heures.
  * **Résilience** :
    * Dans le service d'agrégation `build_destination_details`, chaque source externe possède son statut isolé (`"ok"`, `"not_found"`, `"unavailable"`). Une indisponibilité de l'un des fournisseurs tiers ne bloque jamais la consultation des données internes ni des autres sources.
    * Les erreurs réseau ne sont jamais mises en cache.

---

## 7. Écarts par rapport à la spécification

* **Statut** : **Aucun écart.**
* L'ensemble des 11 phases du cahier des charges `TRAVELHUB_SPEC.md` a été fidèlement et intégralement implémenté dans le strict respect de l'ordonnancement, des technologies imposées et des conventions académiques.
