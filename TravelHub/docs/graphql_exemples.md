# Exemples d'utilisation de l'API GraphQL TravelHub

L'API GraphQL de TravelHub est accessible sur le point de terminaison `/graphql/`. Une interface interactive **GraphiQL** y est disponible pour tester les requêtes en temps réel.

Pour s'authentifier dans GraphiQL, ajoutez l'en-tête suivant dans le panneau inférieur **Headers** :
```json
{
  "Authorization": "Bearer <votre_access_token>"
}
```

---

## 1. Consultation imbriquée (Prévention de l'over-fetching et de l'under-fetching)

Cette requête récupère en un seul appel réseau l'arborescence complète d'un voyage : son titre, ses destinations et les activités prévues avec leur coût, sans transférer de données superflues.

### Requête
```graphql
query ObtenirVoyageComplet {
  trips {
    id
    title
    durationDays
    totalCost
    myRole
    destinations {
      id
      city
      country
      arrivalDate
      departureDate
      totalCost
      activities {
        id
        name
        categoryLabel
        date
        cost
      }
    }
  }
}
```

### Réponse obtenue
```json
{
  "data": {
    "trips": [
      {
        "id": "1",
        "title": "Escapade en Europe",
        "durationDays": 10,
        "totalCost": "245.00",
        "myRole": "owner",
        "destinations": [
          {
            "id": "1",
            "city": "Paris",
            "country": "France",
            "arrivalDate": "2026-11-01",
            "departureDate": "2026-11-05",
            "totalCost": "170.00",
            "activities": [
              {
                "id": "1",
                "name": "Musée du Louvre",
                "categoryLabel": "Culture",
                "date": "2026-11-02",
                "cost": "22.00"
              },
              {
                "id": "2",
                "name": "Dîner Tour Eiffel",
                "categoryLabel": "Restauration",
                "date": "2026-11-03",
                "cost": "148.00"
              }
            ]
          },
          {
            "id": "2",
            "city": "Rome",
            "country": "Italie",
            "arrivalDate": "2026-11-05",
            "departureDate": "2026-11-10",
            "totalCost": "75.00",
            "activities": [
              {
                "id": "3",
                "name": "Visite du Colisée",
                "categoryLabel": "Culture",
                "date": "2026-11-06",
                "cost": "25.00"
              }
            ]
          }
        ]
      }
    ]
  }
}
```

---

## 2. Données agrégées d'une destination (`destinationDetails`)

Cette requête exploite le résolveur `destinationDetails`, qui orchestre les données PostgreSQL internes, le géocodage Open-Meteo, les prévisions météo Open-Meteo et l'API Countries GraphQL.

### Requête
```graphql
query ObtenirDetailsDestination($id: ID!) {
  destinationDetails(id: $id) {
    destination {
      id
      city
      country
      countryCode
      arrivalDate
      departureDate
      trip {
        id
        title
      }
    }
    budget {
      totalCost
      byCategory {
        category
        label
        total
        count
      }
    }
    geolocation {
      status
      data {
        latitude
        longitude
        region
        timezone
      }
      message
    }
    weather {
      status
      data {
        forecastAvailable
        current {
          temperature
          apparentTemperature
          precipitation
          windSpeed
          description
        }
        units {
          temperature
          precipitation
          windSpeed
        }
        message
      }
      message
    }
    country {
      status
      data {
        name
        capital
        emoji
        continent
        currencies
        languages
      }
      message
    }
    sources {
      internal
      geolocation
      weather
      country
    }
  }
}
```

### Variables
```json
{
  "id": "1"
}
```

### Réponse obtenue
```json
{
  "data": {
    "destinationDetails": {
      "destination": {
        "id": "1",
        "city": "Paris",
        "country": "France",
        "countryCode": "FR",
        "arrivalDate": "2026-11-01",
        "departureDate": "2026-11-05",
        "trip": {
          "id": "1",
          "title": "Escapade en Europe"
        }
      },
      "budget": {
        "totalCost": "170.00",
        "byCategory": [
          {
            "category": "food",
            "label": "Restauration",
            "total": "148.00",
            "count": 1
          },
          {
            "category": "culture",
            "label": "Culture",
            "total": "22.00",
            "count": 1
          }
        ]
      },
      "geolocation": {
        "status": "ok",
        "data": {
          "latitude": 48.8534,
          "longitude": 2.3488,
          "region": "Île-de-France",
          "timezone": "Europe/Paris"
        },
        "message": null
      },
      "weather": {
        "status": "ok",
        "data": {
          "forecastAvailable": true,
          "current": {
            "temperature": 16.4,
            "apparentTemperature": 15.1,
            "precipitation": 0.0,
            "windSpeed": 11.2,
            "description": "Partiellement nuageux"
          },
          "units": {
            "temperature": "°C",
            "precipitation": "mm",
            "windSpeed": "km/h"
          },
          "message": null
        },
        "message": null
      },
      "country": {
        "status": "ok",
        "data": {
          "name": "France",
          "capital": "Paris",
          "emoji": "🇫🇷",
          "continent": "Europe",
          "currencies": [
            "EUR"
          ],
          "languages": [
            "French"
          ]
        },
        "message": null
      },
      "sources": {
        "internal": "PostgreSQL",
        "geolocation": "Open-Meteo Geocoding (REST)",
        "weather": "Open-Meteo Forecast (REST)",
        "country": "Countries API (GraphQL)"
      }
    }
  }
}
```

---

## 3. Mutation de création réussie (`createTrip`)

Création d'un nouveau voyage avec son propriétaire dans une transaction atomique.

### Requête
```graphql
mutation CreerVoyage($input: TripInput!) {
  createTrip(input: $input) {
    ok
    trip {
      id
      title
      startDate
      endDate
      status
      durationDays
      myRole
    }
    errors {
      field
      messages
    }
  }
}
```

### Variables
```json
{
  "input": {
    "title": "Circuit Fjords de Norvège",
    "description": "Randonnée et croisière dans les fjords de l'ouest",
    "startDate": "2027-06-10",
    "endDate": "2027-06-20",
    "status": "planned"
  }
}
```

### Réponse obtenue
```json
{
  "data": {
    "createTrip": {
      "ok": true,
      "trip": {
        "id": "5",
        "title": "Circuit Fjords de Norvège",
        "startDate": "2027-06-10",
        "endDate": "2027-06-20",
        "status": "planned",
        "durationDays": 11,
        "myRole": "owner"
      },
      "errors": []
    }
  }
}
```

---

## 4. Mutation avec erreur de validation (`createTrip`)

Tentative de création avec une date de début postérieure à la date de fin (violation de la règle métier V1). La mutation instancie le serializer DRF et renvoie les erreurs sous forme de `FieldError`.

### Requête
```graphql
mutation CreerVoyageInvalide($input: TripInput!) {
  createTrip(input: $input) {
    ok
    trip {
      id
      title
    }
    errors {
      field
      messages
    }
  }
}
```

### Variables
```json
{
  "input": {
    "title": "Voyage aux dates incohérentes",
    "startDate": "2027-08-20",
    "endDate": "2027-08-10"
  }
}
```

### Réponse obtenue
```json
{
  "data": {
    "createTrip": {
      "ok": false,
      "trip": null,
      "errors": [
        {
          "field": "end_date",
          "messages": [
            "La date de fin ne peut pas être antérieure à la date de début."
          ]
        }
      ]
    }
  }
}
```

---

## 5. Tentative non autorisée (Contrôle d'accès et permissions)

Tentative de suppression d'un voyage par un utilisateur qui n'est pas le propriétaire (`owner`) du voyage (rôle `editor` ou `viewer`).

### Requête
```graphql
mutation SupprimerVoyageInterdit($id: ID!) {
  deleteTrip(id: $id) {
    ok
    errors {
      field
      messages
    }
  }
}
```

### Variables
```json
{
  "id": "1"
}
```

### Réponse obtenue
```json
{
  "errors": [
    {
      "message": "Accès refusé.",
      "locations": [
        {
          "line": 2,
          "column": 3
        }
      ],
      "path": [
        "deleteTrip"
      ]
    }
  ],
  "data": {
    "deleteTrip": null
  }
}
```

---

## 6. Tableau comparatif : REST vs GraphQL dans TravelHub

| Critère | API REST (DRF) | API GraphQL (Graphene) |
|---|---|---|
| **Nombre de requêtes pour un voyage complet** | **3 à 4 requêtes distinctes** : `GET /api/trips/{id}/`, `GET /api/destinations/?trip={id}`, `GET /api/activities/?trip={id}`, `GET /api/trips/{id}/participants/` | **1 seule requête** avec sélection imbriquée (`trips { destinations { activities } }`) |
| **Sélection des champs** | Fixe selon le serializer (`TripSerializer` ou `TripDetailSerializer`) — risque d'over-fetching | **À la carte** : le client choisit exactement les propriétés demandées |
| **Gestion des statuts et erreurs** | Codes d'état HTTP sémantiques : `200`, `201`, `400`, `401`, `403`, `404`, `503` | Code HTTP `200` général avec clé `errors` GraphQL ou champ métier `ok: false` et liste `errors: [FieldError]` |
| **Validation métier** | Serializers DRF (`serializers.ValidationError`) | Même validation centralisée : les mutations appellent directement les serializers DRF pour une parfaite équivalence |
| **Documentation & Exploration** | Swagger UI (`/swagger/`) et ReDoc (`/redoc/`) via drf-yasg | GraphiQL (`/graphql/`) interactif avec autocomplétion et documentation introspective du schéma |
| **Agrégation externe** | Point d'accès dédié `/api/destinations/{id}/details/` | Champ de requête `destinationDetails(id: ID!)` réutilisant le même service Python |
