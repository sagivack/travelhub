# TravelHub — Cahier des charges technique pour l'agent de développement

> **À l'agent (Antigravity) :** ce document est la **source de vérité** du projet. Tu dois implémenter
> TravelHub **en suivant les phases de la section 14 dans l'ordre**, en respectant **exactement** les
> décisions de conception ci-dessous. Si une décision te semble impossible ou incorrecte, ne l'improvise
> pas : note le problème et ta solution dans `docs/DECISIONS.md`, puis continue.
>
> Contexte : travail pratique 1 du cours **INF37407 – Technologies de l'inforoute** (UQAR, automne 2026,
> Prof. Yacine Yaddaden). Remise : **30 octobre 2026, 23 h**. Le code, les commentaires, les messages
> d'erreur et la documentation sont **en français**. Les identifiants Python (classes, champs, fonctions)
> sont **en anglais**, conformément aux conventions Django.

---

## Table des matières

1. Objectif et périmètre
2. Pile technologique (imposée)
3. Règles générales pour l'agent
4. Structure du projet
5. Configuration (`settings.py`, `.env`, PostgreSQL)
6. Modèle de données
7. Règles de validation et d'intégrité
8. Contrôle d'accès (matrice des droits)
9. API REST (Django REST Framework)
10. Intégrations externes (Open-Meteo REST + Countries GraphQL)
11. Agrégation des données d'une destination
12. API GraphQL de TravelHub (Graphene-Django)
13. Interface d'administration (Django Admin)
14. Phases d'implémentation (ordre obligatoire)
15. Tests automatisés
16. Postman, Swagger, GraphiQL
17. Données de démonstration
18. Livrables documentaires
19. Grille d'évaluation → fonctionnalités (liste de contrôle finale)

---

## 1. Objectif et périmètre

TravelHub est un **back-end uniquement** (aucune interface front-end) qui permet à des utilisateurs de
planifier et de gérer leurs voyages :

- un **voyage** (`Trip`) appartient à un propriétaire et peut avoir plusieurs **participants** ;
- un voyage contient une ou plusieurs **destinations** (`Destination`) ;
- chaque destination contient plusieurs **activités** (`Activity`) ;
- les destinations sont enrichies par deux services externes :
  - **Open-Meteo** (API REST) : géocodage (coordonnées) puis météo ;
  - **Countries** (API GraphQL publique) : nom du pays, capitale, continent, monnaie, langues ;
- les fonctionnalités sont exposées par une **API REST** (DRF, documentée avec Swagger) **et** une
  **API GraphQL** (Graphene-Django, testable avec GraphiQL) ;
- l'accès est protégé par **JWT** et des **permissions** (le propriétaire est distingué des autres
  participants).

Hors périmètre : interface graphique (TP 2), envoi de courriels, paiement.

---

## 2. Pile technologique (imposée)

| Élément | Choix | Raison |
|---|---|---|
| Langage | Python **3.12+** | — |
| Framework | **Django 5.2 LTS** | Framework principal imposé |
| Base de données | **PostgreSQL** (pilote **`psycopg`** v3) | Imposé ; pilote présenté en cours |
| API REST | **Django REST Framework** | Imposé |
| Filtrage | **django-filter** | Filtrage déclaratif des QuerySets |
| Documentation REST | **drf-yasg** (Swagger UI sur `/swagger/`) | Outil présenté en cours |
| Authentification | **djangorestframework-simplejwt** | JWT, présenté en cours |
| GraphQL | **graphene-django** + GraphiQL | Imposé |
| CORS | **django-cors-headers** | Présenté en cours |
| Appels HTTP externes | **requests** | — |
| Secrets | **python-dotenv** + variables d'environnement | Ne jamais écrire de secret dans le code |

`requirements.txt` (bornes de versions, pas de version exacte inventée) :

```
Django>=5.2,<6.0
djangorestframework>=3.15
djangorestframework-simplejwt>=5.3
drf-yasg>=1.21.8
graphene-django>=3.2
django-filter>=24.0
django-cors-headers>=4.3
psycopg[binary]>=3.2
python-dotenv>=1.0
requests>=2.31
setuptools          # certaines versions de drf-yasg importent pkg_resources
```

Après installation : `pip freeze > requirements.txt` pour figer les versions réellement installées.

---

## 3. Règles générales pour l'agent

1. **Respecter l'ordre des phases (section 14).** À la fin de chaque phase :
   `python manage.py check`, `python manage.py makemigrations --check --dry-run` (aucune migration
   manquante), puis `python manage.py test`. Ne passe pas à la phase suivante tant que tout n'est pas vert.
2. **Un commit Git par phase**, avec un message clair en français (ex. `Phase 3 : API REST des voyages`).
3. **Jamais de SQLite.** La base est PostgreSQL, y compris pour les tests (Django crée `test_travelhub`).
4. **Jamais de secret dans le code.** Tout passe par `.env` (non versionné) ; fournir `.env.example`.
5. **Aucun appel réseau réel dans les tests** : les services externes sont simulés avec `unittest.mock`.
6. **Messages d'erreur en français**, clairs et cohérents.
7. **Commenter le code en français**, en expliquant le *pourquoi* des points importants
   (permissions, transactions, requêtes ORM non triviales). Les étudiants doivent pouvoir le défendre
   devant le professeur.
8. **Pas de duplication de logique** : les règles de validation sont écrites une seule fois
   (`trips/validators.py`) et réutilisées par les modèles, les serializers DRF et les mutations GraphQL.
9. Pas de dépendances supplémentaires non listées sans les justifier dans `docs/DECISIONS.md`.
10. Les commandes doivent fonctionner sous **Windows** (`.venv\Scripts\activate`) et Linux/macOS.

---

## 4. Structure du projet

Créer le projet et les applications **avec la ligne de commande** (exigé par l'énoncé) :

```bash
python -m venv .venv
# Windows : .venv\Scripts\activate    |    Linux/macOS : source .venv/bin/activate
pip install -r requirements.txt
django-admin startproject travelhub .
python manage.py startapp accounts
python manage.py startapp trips
python manage.py startapp integrations
```

Arborescence finale attendue :

```
travelhub-project/
├── manage.py
├── requirements.txt
├── .env.example
├── .gitignore                 # .venv/, .env, __pycache__/, *.pyc, staticfiles/
├── README.md
├── docs/
│   ├── DECISIONS.md
│   ├── RAPPORT_NOTES.md
│   ├── TravelHub.postman_collection.json
│   └── graphql_exemples.md
├── travelhub/                 # configuration du projet
│   ├── settings.py
│   ├── urls.py
│   ├── schema.py              # schéma GraphQL racine (assemble les schémas des apps)
│   ├── graphql_views.py       # vue GraphQL avec authentification JWT
│   ├── asgi.py
│   └── wsgi.py
├── accounts/                  # utilisateurs, inscription, profil
│   ├── models.py              # User personnalisé
│   ├── serializers.py
│   ├── views.py
│   ├── urls.py
│   ├── admin.py
│   ├── schema.py              # UserType + query `me`
│   └── tests/
├── trips/                     # voyages, destinations, activités, participants
│   ├── models.py
│   ├── validators.py          # règles métier partagées
│   ├── serializers.py
│   ├── permissions.py
│   ├── filters.py
│   ├── services.py            # opérations transactionnelles (création, duplication)
│   ├── views.py
│   ├── urls.py
│   ├── admin.py
│   ├── schema.py              # types, queries, mutations GraphQL
│   ├── management/commands/seed_demo.py
│   └── tests/
└── integrations/              # services externes et agrégation
    ├── exceptions.py
    ├── weather_codes.py       # codes météo WMO → libellés français
    ├── clients/
    │   ├── __init__.py
    │   ├── open_meteo.py
    │   └── countries.py
    ├── services.py            # agrégation des données d'une destination
    └── tests/
```

---

## 5. Configuration

### 5.1. `.env.example`

```
DJANGO_SECRET_KEY=changez-moi
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DB_NAME=travelhub
DB_USER=travelhub_user
DB_PASSWORD=changez-moi
DB_HOST=localhost
DB_PORT=5432
CORS_ALLOWED_ORIGINS=http://localhost:3000
JWT_ACCESS_MINUTES=30
JWT_REFRESH_DAYS=1
EXTERNAL_API_TIMEOUT=5
```

### 5.2. Création de la base PostgreSQL (à documenter dans le README, à faire dans pgAdmin ou psql)

```sql
CREATE USER travelhub_user WITH PASSWORD 'changez-moi';
ALTER ROLE travelhub_user CREATEDB;            -- nécessaire pour la base de test
CREATE DATABASE travelhub OWNER travelhub_user;
```

### 5.3. Points obligatoires de `settings.py`

```python
import os
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]          # plante volontairement si absent
DEBUG = os.environ.get("DJANGO_DEBUG", "False") == "True"
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost").split(",")

INSTALLED_APPS = [
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles",
    "corsheaders", "rest_framework", "rest_framework_simplejwt", "django_filters",
    "drf_yasg", "graphene_django",
    "accounts", "trips", "integrations",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",            # le plus haut possible
    "django.middleware.security.SecurityMiddleware",
    # ... middlewares Django par défaut ...
]

AUTH_USER_MODEL = "accounts.User"    # ⚠ AVANT la toute première migration

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ["DB_NAME"], "USER": os.environ["DB_USER"],
        "PASSWORD": os.environ["DB_PASSWORD"],
        "HOST": os.environ.get("DB_HOST", "localhost"), "PORT": os.environ.get("DB_PORT", "5432"),
    }
}

LANGUAGE_CODE = "fr-ca"
TIME_ZONE = "America/Toronto"
USE_TZ = True

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 10,
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {"anon": "60/hour", "user": "1000/hour"},
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=int(os.environ.get("JWT_ACCESS_MINUTES", 30))),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=int(os.environ.get("JWT_REFRESH_DAYS", 1))),
    "AUTH_HEADER_TYPES": ("Bearer",),
}

SWAGGER_SETTINGS = {
    "USE_SESSION_AUTH": False,
    "SECURITY_DEFINITIONS": {
        "Bearer": {"type": "apiKey", "name": "Authorization", "in": "header",
                   "description": "Saisir : Bearer <access_token>"}
    },
}

GRAPHENE = {"SCHEMA": "travelhub.schema.schema"}

CORS_ALLOWED_ORIGINS = os.environ.get("CORS_ALLOWED_ORIGINS", "").split(",")   # jamais ALLOW_ALL

CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
EXTERNAL_API_TIMEOUT = int(os.environ.get("EXTERNAL_API_TIMEOUT", 5))

# Production (désactivé en développement) : si DEBUG est False, activer
# SECURE_SSL_REDIRECT, SESSION_COOKIE_SECURE, CSRF_COOKIE_SECURE.
```

Pendant les tests, désactiver le throttling (dans `settings.py` : si `"test" in sys.argv`, vider
`DEFAULT_THROTTLE_CLASSES`) pour éviter des échecs aléatoires.

---

## 6. Modèle de données

### 6.1. Vue d'ensemble

```
User 1 ───< Trip (owner)                      [un-à-plusieurs : un utilisateur possède plusieurs voyages]
User >───< Trip  via Participation (role)      [plusieurs-à-plusieurs avec table intermédiaire]
Trip 1 ───< Destination                        [un-à-plusieurs]
Destination 1 ───< Activity                    [un-à-plusieurs]
```

Toutes les clés primaires sont les `id` auto-incrémentés de Django (`BigAutoField`).

### 6.2. `accounts.User`

```python
class User(AbstractUser):
    email = models.EmailField("courriel", unique=True)

    def __str__(self):
        return self.username
```

### 6.3. `trips.Trip`

| Champ | Type | Contraintes |
|---|---|---|
| `owner` | `ForeignKey(User, on_delete=CASCADE, related_name="owned_trips")` | obligatoire |
| `title` | `CharField(max_length=150)` | non vide (validateur) |
| `description` | `TextField(blank=True)` | — |
| `start_date` | `DateField` | — |
| `end_date` | `DateField` | `>= start_date` |
| `status` | `CharField(max_length=20, choices=Status.choices, default=PLANNED)` | — |
| `participants` | `ManyToManyField(User, through="Participation", related_name="trips")` | — |
| `created_at` / `updated_at` | `auto_now_add` / `auto_now` | — |

`Status` (`models.TextChoices`) : `PLANNED="planned","Planifié"`, `CONFIRMED="confirmed","Confirmé"`,
`IN_PROGRESS="in_progress","En cours"`, `COMPLETED="completed","Terminé"`, `CANCELLED="cancelled","Annulé"`.

`Meta` :
```python
ordering = ["start_date"]
constraints = [
    models.CheckConstraint(condition=models.Q(end_date__gte=models.F("start_date")),
                           name="trip_end_after_start"),
]
```
(Django 5.2 : paramètre `condition=`, pas `check=`.)

Méthodes utiles : `duration_days` (propriété : `(end_date - start_date).days + 1`), `__str__`,
`clean()` (appelle les validateurs partagés, voir section 7).

### 6.4. `trips.Participation` (table intermédiaire)

| Champ | Type |
|---|---|
| `trip` | `ForeignKey(Trip, on_delete=CASCADE, related_name="participations")` |
| `user` | `ForeignKey(User, on_delete=CASCADE, related_name="participations")` |
| `role` | `CharField(choices=Role.choices, default=VIEWER)` — `OWNER="owner","Propriétaire"`, `EDITOR="editor","Éditeur"`, `VIEWER="viewer","Lecteur"` |
| `joined_at` | `DateTimeField(auto_now_add=True)` |

`Meta.constraints` :
```python
models.UniqueConstraint(fields=["trip", "user"], name="unique_participation")
```

Règle : le propriétaire du voyage possède **toujours** une participation `role="owner"`, créée
automatiquement dans la même transaction que le voyage (section 9.5). Il ne peut y avoir qu'une seule
participation `owner` par voyage (`UniqueConstraint(fields=["trip"], condition=Q(role="owner"),
name="one_owner_per_trip")`).

### 6.5. `trips.Destination`

| Champ | Type | Contraintes |
|---|---|---|
| `trip` | `ForeignKey(Trip, on_delete=CASCADE, related_name="destinations")` | — |
| `city` | `CharField(max_length=100)` | non vide |
| `country` | `CharField(max_length=100)` | non vide (nom saisi par l'utilisateur) |
| `country_code` | `CharField(max_length=2, blank=True)` | rempli par le géocodage (ISO 3166-1 alpha-2) |
| `latitude` / `longitude` | `DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)` | remplis par le géocodage |
| `arrival_date` | `DateField` | dans les dates du voyage |
| `departure_date` | `DateField` | `>= arrival_date`, dans les dates du voyage |
| `notes` | `TextField(blank=True)` | — |
| `created_at` | `auto_now_add` | — |

`Meta` : `ordering = ["arrival_date"]`, `CheckConstraint(condition=Q(departure_date__gte=F("arrival_date")),
name="destination_departure_after_arrival")`.

### 6.6. `trips.Activity`

| Champ | Type | Contraintes |
|---|---|---|
| `destination` | `ForeignKey(Destination, on_delete=CASCADE, related_name="activities")` | — |
| `name` | `CharField(max_length=150)` | non vide |
| `description` | `TextField(blank=True)` | — |
| `category` | `CharField(choices=Category.choices, default=OTHER)` | — |
| `date` | `DateField` | entre `arrival_date` et `departure_date` de la destination |
| `start_time` | `TimeField(null=True, blank=True)` | — |
| `cost` | `DecimalField(max_digits=10, decimal_places=2, default=0, validators=[MinValueValidator(0)])` | `>= 0` |
| `created_at` | `auto_now_add` | — |

`Category` : `CULTURE="culture","Culture"`, `NATURE="nature","Nature"`, `FOOD="food","Gastronomie"`,
`SPORT="sport","Sport"`, `LEISURE="leisure","Loisirs"`, `TRANSPORT="transport","Transport"`,
`LODGING="lodging","Hébergement"`, `OTHER="other","Autre"`.

`Meta` : `ordering = ["date", "start_time"]`, `CheckConstraint(condition=Q(cost__gte=0), name="activity_cost_positive")`.

### 6.7. Relations inverses à utiliser (et à commenter dans le code)

`user.owned_trips`, `user.trips`, `user.participations`, `trip.destinations`, `trip.participations`,
`trip.participants`, `destination.activities`. Utiliser `select_related` / `prefetch_related` dans les
vues de détail pour éviter le problème N+1.

---

## 7. Règles de validation et d'intégrité

Écrire les règles **une seule fois** dans `trips/validators.py` sous forme de fonctions qui lèvent
`django.core.exceptions.ValidationError` avec un dictionnaire `{champ: message}` :

| # | Règle | Message (exemple) |
|---|---|---|
| V1 | `title`, `city`, `country`, `name` non vides après `strip()` | « Ce champ ne peut pas être vide. » |
| V2 | `trip.end_date >= trip.start_date` | « La date de fin doit être postérieure ou égale à la date de début. » |
| V3 | `destination.departure_date >= destination.arrival_date` | « La date de départ doit être postérieure ou égale à la date d'arrivée. » |
| V4 | Dates de la destination incluses dans celles du voyage | « Les dates de la destination doivent être comprises entre le JJ/MM/AAAA et le JJ/MM/AAAA. » |
| V5 | Deux destinations d'un même voyage ne se chevauchent pas (le jour de transition est permis : `a.arrival < b.departure and a.departure > b.arrival` ⇒ chevauchement) | « Cette destination chevauche « Paris » (du … au …). » |
| V6 | Date de l'activité incluse dans le séjour de sa destination | « La date de l'activité doit être comprise entre l'arrivée et le départ de la destination. » |
| V7 | `cost >= 0` | « Le coût ne peut pas être négatif. » |
| V8 | Modifier les dates d'un voyage ne doit pas exclure ses destinations existantes | « Impossible : la destination « Rome » sortirait des dates du voyage. » |
| V9 | Modifier les dates d'une destination ne doit pas exclure ses activités existantes | idem pour les activités |
| V10 | Une destination ne peut pas changer de voyage ; une activité ne peut pas changer de destination (champ en lecture seule à la mise à jour) | « Ce champ ne peut pas être modifié. » |

Application à trois niveaux (à expliquer dans le rapport) :

1. **Base de données** : `CheckConstraint` et `UniqueConstraint` (dernier rempart, même si le code est contourné).
2. **Modèle** : `clean()` appelle les validateurs → utilisé par Django Admin (`full_clean`).
3. **API** : chaque serializer DRF appelle les mêmes validateurs dans `validate()` et convertit
   `django.core.exceptions.ValidationError` en `rest_framework.serializers.ValidationError` (réponse **400**
   avec le détail par champ). Les mutations GraphQL réutilisent les serializers DRF (section 12.4).

---

## 8. Contrôle d'accès (matrice des droits)

Rôle d'un utilisateur sur un voyage = son `Participation.role` (`owner`, `editor`, `viewer`) ou
« aucun » s'il n'est pas participant.

| Action | owner | editor | viewer | non-participant | anonyme |
|---|---|---|---|---|---|
| Lister / consulter le voyage, ses destinations, activités, résumé, détails enrichis | ✅ | ✅ | ✅ | **404** | **401** |
| Modifier le voyage (`PUT`/`PATCH`) | ✅ | **403** | **403** | **404** | **401** |
| Supprimer le voyage | ✅ | **403** | **403** | **404** | **401** |
| Créer / modifier / supprimer une destination ou une activité | ✅ | ✅ | **403** | **404** (ou **400** à la création, voyage invalide) | **401** |
| Ajouter / retirer un participant, changer son rôle | ✅ | **403** | **403** | **404** | **401** |
| Dupliquer le voyage (copie appartenant au demandeur) | ✅ | ✅ | ✅ | **404** | **401** |

Principes (prévention du **Broken Access Control**) :

- **Filtrer d'abord, autoriser ensuite.** `get_queryset()` ne retourne que les objets des voyages où
  l'utilisateur est participant → un non-participant obtient **404** (on ne révèle pas l'existence de la
  ressource). Ensuite, les permissions objet renvoient **403** aux participants sans droit suffisant.
- Le filtrage d'accès utilise une **sous-requête** et non une jointure, pour ne pas fausser les
  agrégats (`Count`, `Sum`) :
  ```python
  accessible_trip_ids = Participation.objects.filter(user=user).values("trip_id")
  Trip.objects.filter(id__in=accessible_trip_ids)
  ```
- Le propriétaire ne peut pas être retiré ni rétrogradé ; on ne peut pas ajouter un participant avec
  le rôle `owner` par l'API.
- À la création d'une destination, le champ `trip` n'accepte que les voyages où l'utilisateur est
  `owner` ou `editor` (sinon **400** « Voyage introuvable ou accès refusé. »). Même logique pour
  `destination` à la création d'une activité.
- `owner` n'est **jamais** accepté en entrée : il est fixé à `request.user` à la création.

`trips/permissions.py` (classes DRF `BasePermission`) :

- `get_trip_role(user, trip) -> str | None` (fonction utilitaire réutilisée aussi par GraphQL) ;
- `IsTripOwner` → `has_object_permission` : rôle == `owner` (pour les méthodes non sûres) ;
- `CanEditTripContent` → méthodes sûres : participant ; méthodes non sûres : `owner` ou `editor`.
  Pour une `Destination`, le voyage est `obj.trip` ; pour une `Activity`, `obj.destination.trip`.

---

## 9. API REST (Django REST Framework)

Préfixe : `/api/`. Routage par `DefaultRouter`. Toutes les réponses sont en JSON.
Codes : **200** lecture/modification, **201** création, **204** suppression, **400** validation,
**401** non authentifié, **403** interdit, **404** introuvable, **503** service externe indisponible.

### 9.1. Authentification (`accounts`)

| Méthode | URL | Accès | Description |
|---|---|---|---|
| POST | `/api/auth/register/` | public | Inscription : `username`, `email`, `password`, `password2`, `first_name`, `last_name`. Valide avec `validate_password`. Renvoie **201** et l'utilisateur (sans mot de passe). |
| POST | `/api/auth/token/` | public | `TokenObtainPairView` → `{"access", "refresh"}` |
| POST | `/api/auth/token/refresh/` | public | `TokenRefreshView` |
| GET / PATCH | `/api/auth/me/` | authentifié | Profil de l'utilisateur connecté |
| GET | `/api/users/?search=` | authentifié | Recherche d'utilisateurs (`id`, `username`, `first_name`, `last_name` uniquement, **jamais** l'email des autres) pour ajouter des participants |

`UserSerializer` n'expose **jamais** `password` ; le mot de passe est en `write_only` et haché avec
`create_user`.

### 9.2. Voyages — `TripViewSet(ModelViewSet)` sur `/api/trips/`

- `get_queryset()` : voyages accessibles (sous-requête de la section 8), annotés :
  ```python
  .annotate(
      destination_count=Count("destinations", distinct=True),
      activity_count=Count("destinations__activities", distinct=True),
      total_cost=Coalesce(Sum("destinations__activities__cost"), Decimal("0")),
  ).select_related("owner")
  ```
- `perform_create` → **appelle `trips.services.create_trip()`** (transaction, section 9.5).
- Permissions : `IsAuthenticated` + `IsTripOwner`.
- `TripSerializer` : champs `id, title, description, start_date, end_date, status, duration_days,
  owner (lecture seule, objet résumé), my_role (lecture seule), destination_count, activity_count,
  total_cost, created_at, updated_at`.
- `TripDetailSerializer` (action `retrieve`) : ajoute `participants` (avec rôles) et `destinations`
  imbriquées (avec leurs `activities`), via `prefetch_related`.

**Filtres** (`trips/filters.py`, `TripFilter`) :

| Paramètre | Effet |
|---|---|
| `status` | égalité (choix multiples acceptés : `?status=planned&status=confirmed` via `MultipleChoiceFilter`) |
| `start_after`, `start_before` | `start_date__gte`, `start_date__lte` |
| `end_after`, `end_before` | `end_date__gte`, `end_date__lte` |
| `country` | `destinations__country__icontains` (avec `distinct()`) |
| `role` | `owner` / `editor` / `viewer` : rôle de l'utilisateur connecté dans le voyage |
| `upcoming` | `true` → `start_date >= aujourd'hui` |

`search_fields = ["title", "description", "destinations__city"]` ;
`ordering_fields = ["start_date", "end_date", "title", "created_at", "total_cost", "destination_count"]`.

**Actions supplémentaires** (`@action`) :

| Méthode | URL | Accès | Description |
|---|---|---|---|
| GET | `/api/trips/{id}/summary/` | participant | Agrégats : `duration_days`, `destination_count`, `activity_count`, `total_cost`, `cost_by_category` (`Activity.objects.filter(destination__trip=trip).values("category").annotate(total=Sum("cost"), count=Count("id")).order_by("-total")`), `countries` (liste distincte), `participants` (nom + rôle), `next_activity` (prochaine activité à venir ou `null`). |
| POST | `/api/trips/{id}/duplicate/` | participant | Duplique voyage + destinations + activités dans une **transaction** (section 9.5). Corps optionnel : `{"title": "...", "start_date": "AAAA-MM-JJ"}` (décale toutes les dates). **201** + nouveau voyage. |
| GET | `/api/trips/{id}/participants/` | participant | Liste des participations |
| POST | `/api/trips/{id}/participants/` | owner | `{"user_id": 5, "role": "editor"}` → **201**. Erreurs : utilisateur inexistant (**400**), déjà participant (**400**), rôle `owner` (**400**). |
| PATCH | `/api/trips/{id}/participants/{user_id}/` | owner | Changer le rôle (`editor` ↔ `viewer`) |
| DELETE | `/api/trips/{id}/participants/{user_id}/` | owner | Retirer (**204**) ; refusé pour le propriétaire (**400**) |

Pour les routes `participants/{user_id}/`, utiliser `@action(detail=True, methods=[...], url_path=r"participants/(?P<user_id>\d+)")`.

### 9.3. Destinations — `DestinationViewSet(ModelViewSet)` sur `/api/destinations/`

- `get_queryset()` : `Destination.objects.filter(trip_id__in=accessible_trip_ids)`
  `.select_related("trip").annotate(activity_count=Count("activities"), total_cost=Coalesce(Sum("activities__cost"), Decimal("0")))`.
- Permissions : `IsAuthenticated` + `CanEditTripContent`.
- Filtres : `trip` (id), `country` (`icontains`), `city` (`icontains`), `arrival_after`, `arrival_before` ;
  recherche : `city`, `country`, `notes` ; tri : `arrival_date`, `departure_date`, `city`, `total_cost`.
- `DestinationSerializer` : `id, trip, city, country, country_code (lecture seule), latitude, longitude
  (lecture seule), arrival_date, departure_date, notes, activity_count, total_cost, created_at`.

**Actions d'enrichissement** (section 10–11) :

| Méthode | URL | Description | Codes |
|---|---|---|---|
| GET | `/api/destinations/{id}/details/` | **Agrégation** : données internes + géolocalisation + météo + pays | toujours **200** si la destination est accessible ; chaque source externe indique son propre statut |
| GET | `/api/destinations/{id}/weather/` | Météo seule | **200**, **404** (ville introuvable par le géocodage), **503** (service indisponible) |
| GET | `/api/destinations/{id}/country/` | Infos pays seules | **200**, **404** (pays introuvable), **503** |

### 9.4. Activités — `ActivityViewSet(ModelViewSet)` sur `/api/activities/`

- `get_queryset()` : `Activity.objects.filter(destination__trip_id__in=accessible_trip_ids).select_related("destination", "destination__trip")`.
- Permissions : `IsAuthenticated` + `CanEditTripContent`.
- Filtres : `destination`, `trip` (`destination__trip`), `category` (multiple), `date_after`,
  `date_before`, `min_cost`, `max_cost` ; recherche : `name`, `description` ; tri : `date`, `cost`, `name`.
- `ActivitySerializer` : `id, destination, name, description, category, category_label (lecture
  seule, `get_category_display`), date, start_time, cost, created_at`.

### 9.5. Transactions (`trips/services.py`)

Deux opérations transactionnelles, toutes deux décorées par `@transaction.atomic` et **commentées** :

1. `create_trip(owner, **data) -> Trip` : crée le voyage **et** la participation `owner`. Si la création
   de la participation échoue, le voyage n'existe pas non plus.
2. `duplicate_trip(trip, new_owner, title=None, start_date=None) -> Trip` : crée la copie du voyage, la
   participation `owner` du demandeur, puis copie chaque destination et chacune de ses activités en
   décalant toutes les dates du même écart (`start_date - trip.start_date`). En cas d'erreur à
   n'importe quelle étape, **rien** n'est enregistré.

Un test doit démontrer le rollback : simuler une exception pendant la copie des activités
(`unittest.mock.patch`) et vérifier que le nombre de `Trip`, `Destination` et `Activity` est inchangé.

### 9.6. URLs racine (`travelhub/urls.py`)

```
/admin/                    Django Admin
/api/                      routeur DRF (trips, destinations, activities, users)
/api/auth/...              inscription, JWT, profil
/swagger/                  Swagger UI (drf-yasg)
/redoc/                    ReDoc (drf-yasg)
/swagger.json              schéma OpenAPI
/graphql/                  API GraphQL + GraphiQL (vue JWT, section 12.1)
```

Les actions personnalisées doivent être documentées avec `@swagger_auto_schema` (description en
français, paramètres, réponses possibles 200/400/403/404/503).

---

## 10. Intégrations externes (`integrations/`)

### 10.1. Exceptions (`integrations/exceptions.py`)

```python
class ExternalServiceError(Exception):
    """Le service externe est inaccessible (délai dépassé, erreur réseau, réponse 5xx ou invalide)."""

class LocationNotFoundError(Exception):
    """Le géocodage ne trouve aucune ville correspondant à la destination."""

class CountryNotFoundError(Exception):
    """Le service Countries ne connaît pas le code de pays fourni."""
```

Tous les appels utilisent `requests` avec `timeout=settings.EXTERNAL_API_TIMEOUT` et transforment
`requests.Timeout`, `requests.ConnectionError`, `requests.HTTPError` (5xx) et les JSON invalides en
`ExternalServiceError`. Journaliser les erreurs avec le module `logging`.

### 10.2. Open-Meteo — géocodage (`clients/open_meteo.py`)

- `GET https://geocoding-api.open-meteo.com/v1/search`
- Paramètres : `name=<city>`, `count=10`, `language=fr`, `format=json`.
- Réponse : clé `results` (absente si aucun résultat). Champs utiles : `name`, `latitude`, `longitude`,
  `country`, `country_code`, `admin1`, `timezone`, `population`.
- Sélection : parmi les résultats, garder le premier dont `country_code` correspond à
  `destination.country_code` (s'il est connu) ou dont `country` correspond (comparaison insensible à la
  casse et aux accents, via `unicodedata`) à `destination.country` ; à défaut, le résultat le plus peuplé.
- Aucun résultat → `LocationNotFoundError`.
- Fonction : `geocode(city: str, country: str = "", country_code: str = "") -> dict` renvoyant
  uniquement `{"name", "latitude", "longitude", "country", "country_code", "region", "timezone"}`.

### 10.3. Open-Meteo — météo (`clients/open_meteo.py`)

- `GET https://api.open-meteo.com/v1/forecast`
- Paramètres :
  - `latitude`, `longitude`, `timezone=auto` ;
  - `current=temperature_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m` ;
  - `daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max` ;
  - `start_date` / `end_date` (AAAA-MM-JJ) = intersection du séjour `[arrival_date, departure_date]`
    avec la fenêtre de prévision `[aujourd'hui, aujourd'hui + 15 jours]`.
- **Limite importante** : Open-Meteo ne prévoit que **16 jours** à l'avance. Si le séjour est hors de la
  fenêtre (passé ou trop lointain), ne pas envoyer `daily` : renvoyer seulement les conditions actuelles
  et `"forecast_available": false` avec le message « Prévisions disponibles uniquement jusqu'à 16 jours
  à l'avance. »
- Transformation de la réponse (ne conserver que l'utile) :
  ```json
  {
    "current": {"temperature": 18.4, "apparent_temperature": 17.1, "precipitation": 0.0,
                "wind_speed": 12.3, "weather_code": 2, "description": "Partiellement nuageux"},
    "forecast_available": true,
    "daily": [
      {"date": "2026-11-02", "temperature_min": 9.1, "temperature_max": 16.8,
       "precipitation_sum": 1.2, "wind_speed_max": 22.0, "weather_code": 61, "description": "Pluie faible"}
    ],
    "units": {"temperature": "°C", "precipitation": "mm", "wind_speed": "km/h"},
    "message": null
  }
  ```
- `integrations/weather_codes.py` : dictionnaire des codes WMO → libellés français
  (0 Ciel dégagé ; 1 Principalement dégagé ; 2 Partiellement nuageux ; 3 Couvert ; 45, 48 Brouillard ;
  51, 53, 55 Bruine faible/modérée/dense ; 56, 57 Bruine verglaçante ; 61, 63, 65 Pluie
  faible/modérée/forte ; 66, 67 Pluie verglaçante ; 71, 73, 75 Neige faible/modérée/forte ; 77 Grains de
  neige ; 80, 81, 82 Averses faibles/modérées/violentes ; 85, 86 Averses de neige ; 95 Orage ; 96, 99
  Orage avec grêle). Code inconnu → « Conditions inconnues ».

### 10.4. Countries GraphQL (`clients/countries.py`)

- Endpoint : `POST https://countries.trevorblades.com/graphql`, corps JSON `{"query": ..., "variables": ...}`.
- Requête (ne demander **que** les champs utiles — c'est l'intérêt de GraphQL) :
  ```graphql
  query PaysDestination($code: ID!) {
    country(code: $code) {
      code
      name
      native
      capital
      emoji
      currency
      continent { code name }
      languages { code name native }
    }
  }
  ```
- `$code` = `country_code` obtenu par le géocodage (majuscules). Sans code → impossible d'interroger le
  service : statut `not_found` avec un message explicite.
- Si la réponse contient une clé `errors` → `ExternalServiceError` ; si `data.country` est `null` →
  `CountryNotFoundError`.
- Transformation : `currency` peut contenir plusieurs codes séparés par des virgules (`"USD,USN,USS"`)
  → liste `["USD", "USN", "USS"]`.
  ```json
  {"code": "FR", "name": "France", "native": "France", "capital": "Paris", "emoji": "🇫🇷",
   "continent": "Europe", "currencies": ["EUR"], "languages": ["French"]}
  ```

### 10.5. Cache

Mettre en cache (cache Django) : géocodage 24 h (clé `geo:<city>:<country>`), pays 24 h
(`country:<code>`), météo 30 min (`weather:<lat>:<lon>:<start>:<end>`). Ne jamais mettre en cache une erreur.

---

## 11. Agrégation des données d'une destination (`integrations/services.py`)

Fonction centrale, **réutilisée par l'API REST et par l'API GraphQL** :

```python
def build_destination_details(destination) -> dict:
    ...
```

Orchestration :

1. Données internes (PostgreSQL) : destination, voyage parent (id, titre, dates), activités, coût total
   par catégorie (`values().annotate()`).
2. Géocodage : si `latitude`/`longitude`/`country_code` sont vides, appeler `geocode()` et
   **enregistrer** le résultat dans la destination (`update_fields=[...]`) pour ne plus le redemander.
3. Météo (dépend de l'étape 2) et pays (dépend du `country_code`).
4. Chaque source externe est **indépendante** : l'échec de l'une n'empêche pas les autres.

Format de réponse (statuts possibles : `"ok"`, `"not_found"`, `"unavailable"`) :

```json
{
  "destination": {"id": 3, "city": "Paris", "country": "France", "arrival_date": "...",
                  "departure_date": "...", "notes": "...", "trip": {"id": 1, "title": "..."}},
  "activities": [ ... ],
  "budget": {"total_cost": "245.00", "by_category": [{"category": "culture", "label": "Culture", "total": "120.00", "count": 2}]},
  "geolocation": {"status": "ok", "data": {"latitude": 48.85341, "longitude": 2.3488, "region": "Île-de-France", "timezone": "Europe/Paris"}, "message": null},
  "weather":     {"status": "ok", "data": { ... format 10.3 ... }, "message": null},
  "country":     {"status": "unavailable", "data": null, "message": "Le service Countries est temporairement inaccessible."},
  "sources": {"internal": "PostgreSQL", "geolocation": "Open-Meteo Geocoding (REST)",
              "weather": "Open-Meteo Forecast (REST)", "country": "Countries API (GraphQL)"},
  "generated_at": "2026-10-28T14:05:00-04:00"
}
```

Règles : si le géocodage renvoie `not_found`, la météo prend le statut `not_found` avec le message
« Météo indisponible : la destination n'a pas pu être localisée. » ; si le géocodage est `unavailable`,
la météo est `unavailable`.

Les endpoints `/weather/` et `/country/` (section 9.3) utilisent les mêmes fonctions mais traduisent les
exceptions en codes HTTP : `LocationNotFoundError`/`CountryNotFoundError` → **404**,
`ExternalServiceError` → **503**, avec `{"detail": "<message en français>"}`.

---

## 12. API GraphQL de TravelHub (Graphene-Django)

### 12.1. Authentification JWT dans GraphQL (`travelhub/graphql_views.py`)

Le client envoie `Authorization: Bearer <access_token>` (dans GraphiQL : panneau *Headers*). La vue
authentifie la requête avec SimpleJWT, puis les resolvers lisent `info.context.user` :

```python
from django.views.decorators.csrf import csrf_exempt
from graphene_django.views import GraphQLView
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.exceptions import TokenError

class JWTGraphQLView(GraphQLView):
    """Vue GraphQL qui identifie l'utilisateur à partir du JWT de l'en-tête Authorization."""
    def dispatch(self, request, *args, **kwargs):
        try:
            result = JWTAuthentication().authenticate(request)
        except (AuthenticationFailed, TokenError):   # InvalidToken hérite d'AuthenticationFailed
            result = None          # jeton invalide → utilisateur anonyme ; les resolvers refuseront
        if result is not None:
            request.user, _ = result
        return super().dispatch(request, *args, **kwargs)

# urls.py :
# path("graphql/", csrf_exempt(JWTGraphQLView.as_view(graphiql=True)))
```

Décorateur utilitaire `login_required` (dans `trips/schema.py` ou un module `common`) qui lève
`GraphQLError("Authentification requise.")` si `info.context.user` n'est pas authentifié.

### 12.2. Types

| Type | Base | Champs exposés |
|---|---|---|
| `UserType` | `DjangoObjectType(User)` | `id, username, first_name, last_name` (**jamais** `password`, ni `email` sauf pour `me`) |
| `TripType` | `DjangoObjectType(Trip)` | tous les champs utiles + `destinations`, `participations`, champs calculés `durationDays`, `totalCost`, `myRole` |
| `ParticipationType` | `DjangoObjectType(Participation)` | `user, role, joinedAt` |
| `DestinationType` | `DjangoObjectType(Destination)` | champs + `activities`, `totalCost` |
| `ActivityType` | `DjangoObjectType(Activity)` | champs + `categoryLabel` |
| `GeolocationType`, `CurrentWeatherType`, `DailyForecastType`, `WeatherType`, `CountryInfoType`, `ExternalSectionStatus`, `DestinationDetailsType` | `graphene.ObjectType` | reflètent le format de la section 11 |

Les champs relationnels (`trip.destinations`, etc.) doivent rester restreints aux voyages accessibles
(ils le sont naturellement si le point d'entrée est filtré).

### 12.3. Queries

```graphql
type Query {
  me: UserType
  trips(status: String, search: String, upcoming: Boolean, orderBy: String): [TripType]
  trip(id: ID!): TripType
  destinations(tripId: ID, country: String): [DestinationType]
  destination(id: ID!): DestinationType
  activities(destinationId: ID, tripId: ID, category: String): [ActivityType]
  destinationDetails(id: ID!): DestinationDetailsType     # réutilise build_destination_details()
}
```

Toutes les queries exigent l'authentification et filtrent par voyages accessibles (même fonction
utilitaire que l'API REST). Un objet inaccessible renvoie `null` + erreur « Ressource introuvable. »
(équivalent du 404). `orderBy` accepte une liste blanche (`start_date`, `-start_date`, `title`, …) ;
toute autre valeur → erreur.

### 12.4. Mutations

```graphql
type Mutation {
  createTrip(input: TripInput!): TripPayload
  updateTrip(id: ID!, input: TripUpdateInput!): TripPayload
  deleteTrip(id: ID!): DeletePayload
  duplicateTrip(id: ID!, title: String, startDate: Date): TripPayload
  createDestination(input: DestinationInput!): DestinationPayload
  updateDestination(id: ID!, input: DestinationUpdateInput!): DestinationPayload
  deleteDestination(id: ID!): DeletePayload
  createActivity(input: ActivityInput!): ActivityPayload
  updateActivity(id: ID!, input: ActivityUpdateInput!): ActivityPayload
  deleteActivity(id: ID!): DeletePayload
  addParticipant(tripId: ID!, userId: ID!, role: String!): ParticipationPayload
  removeParticipant(tripId: ID!, userId: ID!): DeletePayload
}
```

- Chaque payload contient `ok: Boolean`, `errors: [FieldError]` (`field`, `messages`) et l'objet concerné.
- **Validation** : chaque mutation instancie le **serializer DRF correspondant** avec
  `context={"request": info.context}` ; si `is_valid()` échoue, renvoyer `ok=false` et les erreurs par
  champ (pas d'exception). Ainsi REST et GraphQL appliquent exactement les mêmes règles.
- **Permissions** : utiliser `get_trip_role()` (section 8). Refus → `GraphQLError("Accès refusé.")` ;
  objet inaccessible → `GraphQLError("Ressource introuvable.")`.
- `createTrip` et `duplicateTrip` passent par `trips/services.py` (transactions).

### 12.5. Exemples à fournir dans `docs/graphql_exemples.md`

Au moins : une query imbriquée `trips { title destinations { city activities { name cost } } }`
(montrer l'absence d'over/under-fetching), `destinationDetails`, une mutation `createTrip` réussie, une
mutation avec erreur de validation, une tentative non autorisée — chaque fois avec la réponse obtenue.
Ajouter un court tableau comparatif REST vs GraphQL fondé sur ce projet (nombre d'appels pour obtenir
un voyage complet, choix des champs, codes HTTP vs `errors`, Swagger vs GraphiQL).

---

## 13. Interface d'administration (Django Admin)

- `accounts/admin.py` : `UserAdmin` étendu (Django) avec `list_display = ("username", "email",
  "first_name", "last_name", "is_staff", "date_joined")`, recherche sur nom et courriel.
- `trips/admin.py` :
  - `TripAdmin` : `list_display` (titre, propriétaire, dates, statut, nombre de destinations via
    annotation), `list_filter` (`status`, `start_date`), `search_fields` (`title`, `owner__username`,
    `destinations__city`), `date_hierarchy = "start_date"`, `list_select_related = ("owner",)`,
    **inlines** `ParticipationInline` et `DestinationInline` (`TabularInline`, `extra=0`), action
    d'administration « Marquer comme terminé ».
  - `DestinationAdmin` : `list_display` (ville, pays, voyage, arrivée, départ), filtres (`country`),
    recherche, inline `ActivityInline`, `readonly_fields` (`latitude`, `longitude`, `country_code`).
  - `ActivityAdmin` : `list_display` (nom, catégorie, date, coût, destination), `list_filter`
    (`category`, `date`), recherche, `list_editable = ("cost",)`.
  - `ParticipationAdmin` : `list_display` (voyage, utilisateur, rôle, date), `list_filter` (`role`).
- Personnaliser `admin.site.site_header = "Administration TravelHub"` et `site_title`.
- Grâce à `clean()` sur les modèles, l'admin applique les mêmes validations que l'API.

---

## 14. Phases d'implémentation (ordre obligatoire)

Chaque phase se termine par les vérifications de la section 3 (règle 1) et un commit.

| Phase | Contenu | Critères de réussite |
|---|---|---|
| **0. Initialisation** | venv, `requirements.txt`, `startproject`/`startapp`, `.env.example`, `.gitignore`, `settings.py` (section 5), `git init` | `python manage.py check` OK ; connexion PostgreSQL OK |
| **1. Modèles** | `User` personnalisé **avant** la 1re migration, `Trip`, `Participation`, `Destination`, `Activity`, contraintes, `validators.py`, `clean()` ; `makemigrations` + `migrate` | Tables visibles dans pgAdmin ; tests de contraintes (IntegrityError / ValidationError) verts |
| **2. Admin** | Section 13 ; `createsuperuser` documenté dans le README | Gestion complète des 5 entités dans `/admin/` |
| **3. Auth** | Inscription, JWT, `me`, `users` ; `DEFAULT_PERMISSION_CLASSES` | 401 sans jeton ; jeton obtenu ; tests verts |
| **4. API REST** | Serializers, permissions, filtres, ViewSets, actions `summary`, `duplicate`, `participants`, `services.py` (transactions) | Matrice de la section 8 vérifiée par des tests ; tests de rollback verts |
| **5. Swagger** | drf-yasg, sécurité Bearer, `@swagger_auto_schema` sur les actions | `/swagger/` affiche tous les endpoints ; bouton *Authorize* fonctionnel |
| **6. Intégrations** | Exceptions, clients Open-Meteo (géocodage, météo) et Countries, cache, `weather_codes.py`, `build_destination_details()`, actions `details`, `weather`, `country` | Tests avec `mock` : succès, introuvable, indisponible (timeout), séjour hors fenêtre de prévision |
| **7. GraphQL** | `JWTGraphQLView`, types, queries, mutations, `schema.py` racine, `docs/graphql_exemples.md` | GraphiQL accessible sur `/graphql/` ; tests `GraphQLTestCase` verts |
| **8. Données de démo** | Commande `seed_demo` (section 17) | `python manage.py seed_demo --reset` crée un jeu complet |
| **9. Postman + docs** | Collection Postman (section 16), `README.md`, `docs/DECISIONS.md`, `docs/RAPPORT_NOTES.md` | Collection importable et exécutable de bout en bout |
| **10. Revue finale** | Liste de contrôle de la section 19, nettoyage, `pip freeze` | Toutes les cases cochées ; `python manage.py test` 100 % vert |

---

## 15. Tests automatisés

Outils : `django.test.TestCase`, `rest_framework.test.APITestCase` / `APIClient`,
`graphene_django.utils.testing.GraphQLTestCase`, `unittest.mock.patch`. Factoriser la création des
données de test dans des fonctions utilitaires (`tests/factories.py`) — pas de dépendance externe.

Cas **minimum** à couvrir :

**accounts**
- inscription valide (201, mot de passe absent de la réponse) ; courriel déjà utilisé (400) ; mots de
  passe différents (400) ; mot de passe trop faible (400) ;
- obtention et rafraîchissement du JWT ; `/api/auth/me/` sans jeton (401).

**trips — modèles et validation**
- `end_date < start_date` rejeté (ValidationError et IntegrityError) ;
- destination hors des dates du voyage (400) ; chevauchement de destinations (400) ;
- activité hors du séjour (400) ; coût négatif (400) ; titre composé d'espaces (400) ;
- réduction des dates d'un voyage excluant une destination (400).

**trips — API et permissions**
- CRUD complet d'un voyage par le propriétaire (201, 200, 200, 204) ; la participation `owner` est créée ;
- la liste ne contient que les voyages accessibles ;
- non-participant : `GET /api/trips/{id}/` → 404 ; anonyme → 401 ;
- viewer : `PATCH` voyage → 403, création de destination → 403 ;
- editor : création/modification de destination et d'activité → OK ; suppression du voyage → 403 ;
- gestion des participants : ajout (201), doublon (400), rôle `owner` refusé (400), retrait du
  propriétaire refusé (400), par un non-propriétaire (403) ;
- ressource inexistante → 404 ;
- filtres (`status`, `start_after`, `country`, `role`), recherche et tri ;
- `summary` : totaux et `cost_by_category` corrects (y compris avec plusieurs participants — vérifie
  qu'aucun doublon de jointure ne fausse `total_cost`) ;
- `duplicate` : copie complète avec dates décalées ; **rollback** si exception simulée.

**integrations** (aucun appel réseau : `@patch("integrations.clients.open_meteo.requests.get")`, etc.)
- géocodage : succès, sélection du bon pays parmi plusieurs résultats, aucun résultat → `LocationNotFoundError` ;
- timeout / erreur de connexion / 500 → `ExternalServiceError` ;
- météo : transformation correcte, libellés WMO, séjour hors fenêtre → `forecast_available: false` ;
- Countries : succès, `country: null` → `CountryNotFoundError`, clé `errors` → `ExternalServiceError`,
  monnaies multiples découpées ;
- `details` : 200 avec un service en panne (statut `unavailable`) et les autres `ok` ;
  coordonnées enregistrées après le premier géocodage ;
- `weather` : 404 et 503.

**GraphQL**
- query `trips` sans jeton → erreur « Authentification requise. » ;
- avec en-tête `HTTP_AUTHORIZATION="Bearer <jeton>"` → seulement les voyages accessibles ;
- `createTrip` valide et invalide (erreurs par champ) ;
- `deleteTrip` par un non-propriétaire → « Accès refusé. » ;
- `destinationDetails` avec services simulés.

Commande : `python manage.py test` (le README explique aussi `python manage.py test trips.tests.test_permissions`).

---

## 16. Postman, Swagger, GraphiQL

`docs/TravelHub.postman_collection.json` (format Postman v2.1) :

- variables de collection : `base_url` (`http://127.0.0.1:8000`), `access_token`, `refresh_token`,
  `trip_id`, `destination_id`, `activity_id` ;
- autorisation au niveau de la collection : *Bearer Token* `{{access_token}}` (désactivée pour
  inscription et connexion) ;
- script *Tests* de la requête de connexion :
  `pm.collectionVariables.set("access_token", pm.response.json().access);` (idem `refresh_token`) ;
  scripts similaires pour mémoriser `trip_id`, etc. après les créations ;
- dossiers : `1. Authentification`, `2. Voyages`, `3. Participants`, `4. Destinations`,
  `5. Activités`, `6. Services externes`, `7. Cas d'erreur (400/401/403/404)`, `8. GraphQL` (requêtes
  de type GraphQL vers `{{base_url}}/graphql/`) ;
- chaque requête a une description en français et un test `pm.response.to.have.status(...)`.

Swagger : `/swagger/` (bouton **Authorize** → `Bearer <access_token>`). GraphiQL : `/graphql/`
(en-tête `{"Authorization": "Bearer <access_token>"}`).

---

## 17. Données de démonstration (`python manage.py seed_demo [--reset]`)

Dates **relatives à aujourd'hui** pour que la météo soit disponible pendant la démonstration.

- Utilisateurs (mot de passe `Demo12345!`, à indiquer dans le README) : `alice`, `bob`, `charlie`.
- Voyage « Escapade en Europe » (propriétaire `alice`, `bob` éditeur, `charlie` lecteur), du J+3 au J+12 :
  - Paris, France (J+3 → J+7) : visite du Louvre (culture, 22 $), croisière sur la Seine (loisirs, 35 $),
    dîner au Marais (gastronomie, 60 $) ;
  - Rome, Italie (J+7 → J+12) : Colisée (culture, 25 $), Vatican (culture, 30 $), cours de cuisine
    (gastronomie, 80 $).
- Voyage « Japon 2027 » (propriétaire `bob`), dans 6 mois : Tokyo, Japon ; Kyoto, Japon (montre le cas
  « prévisions indisponibles »).
- Voyage « Fin de semaine à Québec » (propriétaire `charlie`), statut `completed`, dans le passé.
- `--reset` supprime d'abord les données de démonstration existantes (dans une transaction).

---

## 18. Livrables documentaires

- **`README.md`** (français) : présentation, prérequis, création de la base (section 5.2), installation
  (venv, `pip install -r requirements.txt`, `.env`), `migrate`, `createsuperuser`, `seed_demo`,
  `runserver`, URLs utiles (`/admin/`, `/swagger/`, `/graphql/`), lancement des tests, import Postman.
- **`docs/DECISIONS.md`** : choix de conception et écarts éventuels par rapport à ce document.
- **`docs/RAPPORT_NOTES.md`** : matière première pour le rapport LaTeX, organisée selon les sections de
  l'énoncé (3.1 à 3.14) : modèle de données (schéma relationnel en texte), justification des relations,
  niveaux de validation, transactions, matrice des droits, intégrations et gestion des erreurs,
  comparaison REST/GraphQL, mesures de sécurité (JWT, permissions, CORS, secrets, Broken Access Control,
  injection évitée par l'ORM), stratégie de tests et résultats.
- **`docs/graphql_exemples.md`** : section 12.5.

---

## 19. Grille d'évaluation → fonctionnalités (liste de contrôle finale)

| Critère (pondération) | Éléments qui le démontrent | ✔ |
|---|---|---|
| Modélisation et persistance (3 %) | PostgreSQL, 5 entités, 1-N et N-N avec `through`, clés étrangères, contraintes, migrations | ☐ |
| ORM Django (3 %) | `filter`/`exclude`/`Q`/`F`, `annotate`/`aggregate`, `values`, relations inverses, `select_related`/`prefetch_related`, filtres et tri | ☐ |
| API externes (3 %) | Open-Meteo géocodage + météo (REST), Countries (GraphQL), transformation, cache, gestion des erreurs, agrégation | ☐ |
| Django Admin (2 %) | 5 entités, `list_display`, filtres, recherche, inlines, action | ☐ |
| API REST (5 %) | ViewSets, routeur, CRUD, codes HTTP, filtres/tri/pagination, actions, Swagger | ☐ |
| API GraphQL (4 %) | Types, queries avec arguments, resolvers, mutations, GraphiQL, JWT | ☐ |
| Validation, transactions, intégrité (2 %) | 3 niveaux de validation, `transaction.atomic` + test de rollback | ☐ |
| Authentification et sécurité (3 %) | JWT, permissions par rôle, 401/403/404, CORS, `.env`, pas de fuite de mot de passe | ☐ |
| Qualité du code (1 %) | Structure par apps, pas de duplication, commentaires en français, tests verts | ☐ |
| Rapport (2 %) | `docs/RAPPORT_NOTES.md` prêt à être mis en forme | ☐ |
| Vidéo (2 %) | `seed_demo` + collection Postman permettant une démo fluide | ☐ |
| Bonus déploiement (+2 %) | Optionnel, après tout le reste | ☐ |

**Rappel à l'agent :** termine par un récapitulatif listant ce qui est fait, les éventuels écarts
(renvoyer à `docs/DECISIONS.md`) et les commandes exactes pour lancer le projet et les tests.
