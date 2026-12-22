# TravelHub — Plateforme Collaborative de Gestion de Voyages

[![Python](https://img.shields.io/badge/Python-3.12%2B-blue.svg)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.2.20-green.svg)](https://www.djangoproject.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-18-blue.svg)](https://www.postgresql.org/)
[![License](https://img.shields.io/badge/License-Academic-lightgrey.svg)]()

> **Projet académique :** INF37407 — Technologies de l'inforoute  
> **Institution :** Université du Québec à Rimouski (UQAR) — Automne 2026  
> **Enseignant :** Pr. Yacine Yaddaden  

---

## 1. Présentation générale

**TravelHub** est une application web conçue pour planifier, organiser et budgétiser des voyages multi-destinations de manière collaborative. Elle met en œuvre une double interface d'accès moderne :
1. Une **API RESTful** documentée via OpenAPI / Swagger (`drf-yasg`).
2. Une **API GraphQL** flexible et typée via `Graphene-Django` avec console GraphiQL.

La plateforme intègre des services publics externes pour enrichir automatiquement chaque étape :
* **Open-Meteo REST API** : géocodage de villes et prévisions météorologiques locales.
* **Countries GraphQL API** : informations administratives et culturelles des pays visités.

---

## 📹 Vidéo de démonstration

La vidéo de présentation et de démonstration du projet (durée ~5-8 min) est accessible sur YouTube (non répertoriée) :  
👉 **[Regarder la vidéo de démonstration sur YouTube](https://youtu.be/92a3d1tmdZA)** (`https://youtu.be/92a3d1tmdZA`)

---

## 2. Prérequis système

* **Python :** Version 3.12 ou supérieure.
* **PostgreSQL :** Version 16 ou supérieure (recommandé 18).
* **Git :** Pour le clonage et la gestion des versions.

---

## 3. Installation et configuration

### 3.1. Cloner le projet et créer l'environnement virtuel

```bash
# Cloner le dépôt
git clone <url_du_depot>
cd TravelHub

# Créer l'environnement virtuel Python
python -m venv .venv

# Activer l'environnement virtuel
# Sur Windows (PowerShell) :
.\.venv\Scripts\Activate.ps1
# Sur Windows (CMD) :
.\.venv\Scripts\activate.bat
# Sur Linux / macOS :
source .venv/bin/activate
```

### 3.2. Installer les dépendances

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 3.3. Configuration des variables d'environnement (`.env`)

Copiez le fichier d'exemple `.env.example` pour créer votre fichier `.env` local :

```bash
cp .env.example .env
```

Vérifiez et adaptez les valeurs dans le fichier `.env` :
```env
DJANGO_DEBUG=True
DJANGO_SECRET_KEY=votre-cle-secrete-django
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1

# Configuration PostgreSQL
DB_NAME=travelhub
DB_USER=travelhub_user
DB_PASSWORD=VotreMotDePasse
DB_HOST=127.0.0.1
DB_PORT=5432

# Paramètres de sécurité et intégrations
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
EXTERNAL_API_TIMEOUT=5
```

---

## 4. Initialisation de la base de données PostgreSQL

Dans votre terminal ou client PostgreSQL (`psql` ou pgAdmin), exécutez les instructions suivantes :

```sql
CREATE USER travelhub_user WITH PASSWORD 'VotreMotDePasse';
CREATE DATABASE travelhub OWNER travelhub_user;
ALTER USER travelhub_user CREATEDB; -- Requis pour exécuter la suite de tests automatisés
```

---

## 5. Migrations et données initiales

### 5.1. Appliquer les migrations de schéma

```bash
python manage.py migrate
```

### 5.2. Créer un compte administrateur (Superutilisateur)

```bash
python manage.py createsuperuser
```
*Suivez les invites pour définir un nom d'utilisateur, une adresse courriel et un mot de passe.*

### 5.3. Charger les données de démonstration (`seed_demo`)

Pour alimenter la base de données avec des voyages réalistes et des dates relatives à aujourd'hui (pour valider la météo en direct) :

```bash
python manage.py seed_demo --reset
```

Cette commande initialise 3 comptes utilisateurs prédéfinis :
* **Mot de passe commun :** `Demo12345!`
* **Comptes :**
  * `alice` (`alice@travelhub.local`) : propriétaire du voyage « Escapade en Europe » (Paris + Rome, dates J+3 à J+12).
  * `bob` (`bob@travelhub.local`) : éditeur sur l'Europe et propriétaire de « Japon 2027 » (J+180, prévisions météo hors fenêtre).
  * `charlie` (`charlie@travelhub.local`) : lecteur sur l'Europe et propriétaire de « Fin de semaine à Québec » (passé, terminé).

---

## 6. Lancement du serveur de développement

```bash
python manage.py runserver
```

Le serveur sera accessible à l'adresse : **`http://127.0.0.1:8000/`**

---

## 7. Points d'accès et exploration interactive

| Service | URL | Description |
|---|---|---|
| **Django Admin** | [`http://127.0.0.1:8000/admin/`](http://127.0.0.1:8000/admin/) | Gestion complète des voyages, destinations, activités et utilisateurs. |
| **Swagger UI** | [`http://127.0.0.1:8000/swagger/`](http://127.0.0.1:8000/swagger/) | Documentation interactive OpenAPI avec bouton **Authorize** (Bearer JWT). |
| **ReDoc** | [`http://127.0.0.1:8000/redoc/`](http://127.0.0.1:8000/redoc/) | Documentation de référence ergonomique de l'API REST. |
| **GraphiQL Console** | [`http://127.0.0.1:8000/graphql/`](http://127.0.0.1:8000/graphql/) | Explorateur interactif GraphQL (requêtes, mutations, autocomplétion). |

---

## 8. Authentification dans Swagger et GraphiQL

1. **Obtenir un jeton d'accès JWT :**
   * Effectuez une requête `POST` sur `/api/auth/token/` avec les identifiants :
     ```json
     {
       "username": "alice",
       "password": "Demo12345!"
     }
     ```
   * Récupérez la valeur du champ `access`.
2. **Dans Swagger UI (`/swagger/`) :**
   * Cliquez sur le bouton vert **Authorize** en haut à droite.
   * Saisissez : `Bearer <votre_jeton_access>` puis cliquez sur **Authorize**.
3. **Dans GraphiQL (`/graphql/`) :**
   * Dépliez le panneau inférieur **Headers** en bas à gauche.
   * Ajoutez l'en-tête suivant :
     ```json
     {
       "Authorization": "Bearer <votre_jeton_access>"
     }
     ```

---

## 9. Tests automatisés

La suite de tests automatisés couvre l'ensemble des règles métier, des permissions par rôle, des services externes (isolés via mock sans appels réseau réels) et de l'API GraphQL :

```bash
# Exécuter l'intégralité des tests
python manage.py test

# Exécuter une suite de tests spécifique
python manage.py test trips.tests.test_permissions
python manage.py test trips.tests.test_graphql
python manage.py test integrations
```

---

### 9.1. Mise en production (Render, Railway, etc.)

```bash
pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate
gunicorn travelhub.wsgi
```

Variables à définir en plus de celles de la base de données : `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`,
`DJANGO_ALLOWED_HOSTS` (domaine du back-end), `CORS_ALLOWED_ORIGINS` (domaine Vercel, avec `https://`) et
`CSRF_TRUSTED_ORIGINS` (domaine du back-end, avec `https://`). Augmentez `THROTTLE_ANON` si les connexions
passent par le serveur Next.js, car elles partagent alors la même adresse IP.

---

## 10. Collection Postman

Une collection Postman conforme à la norme v2.1 est fournie dans le répertoire `docs/` :
* **Fichier :** `docs/TravelHub.postman_collection.json`
* **Contenu (8 dossiers classés) :**
  1. *Authentification* (inscription, connexion avec sauvegarde dynamique du jeton, me, recherche).
  2. *Voyages* (CRUD, filtres avancés, résumé budgétaire, duplication transactionnelle).
  3. *Participants* (gestion des membres et modification de rôles).
  4. *Destinations* (CRUD avec validation chronologique).
  5. *Activités* (CRUD et ajustements de coûts).
  6. *Services externes* (agrégation complète, météo Open-Meteo, pays Countries).
  7. *Cas d'erreur (400, 401, 403, 404)*.
  8. *GraphQL* (requêtes imbriquées, mutations valides et erreurs de validation).
* **Utilisation dans Postman :**
  1. Ouvrez Postman et cliquez sur **Import**.
  2. Sélectionnez le fichier `docs/TravelHub.postman_collection.json`.
  3. Lancez la requête `1. Authentification > Connexion JWT` : les variables `access_token` et `refresh_token` seront automatiquement alimentées pour toutes les requêtes suivantes de la collection.

---

## 11. Documents d'architecture et de référence

* **[`docs/DECISIONS.md`](docs/DECISIONS.md) :** Registre des décisions architecturales (ADR) et justification des choix de modélisation.
* **[`docs/RAPPORT_NOTES.md`](docs/RAPPORT_NOTES.md) :** Matière première complète et détaillée pour le rapport académique LaTeX (sections 3.1 à 3.14).
* **[`docs/graphql_exemples.md`](docs/graphql_exemples.md) :** Exemples commentés de requêtes et mutations GraphQL avec comparatif REST vs GraphQL.
