# Modifications du back-end pour le TP2

L'énoncé du TP2 permet de corriger ou de compléter le back-end, à condition de décrire brièvement les
changements dans le rapport. Les tests associés sont dans `trips/tests/test_tp2_corrections.py`.

## Corrections

| Problème | Correction | Fichier |
|---|---|---|
| `?country=` multipliait le coût total | Sous-requête au lieu d'une jointure | `trips/filters.py` |
| Destinations imbriquées dans un voyage : coût et nombre d'activités toujours à 0 | Calcul sur les activités préchargées | `trips/serializers.py` |
| Changer la ville gardait les anciennes coordonnées | Localisation effacée, puis nouveau géocodage | `trips/models.py` |
| Erreur 500 si un coût total atteignait 100 millions | Champs calculés élargis | `trips/serializers.py` |
| La réponse de `duplicate` annonçait 0 destination et 0 $ | Relecture du voyage avec ses annotations | `trips/views.py` |
| Erreurs 500 : identifiant invalide, titre long dupliqué, date trop éloignée | Réponses 400, titre tronqué | `trips/views.py`, `serializers.py`, `services.py` |
| « Aujourd'hui » calculé en UTC | Date locale (`timezone.localdate()`) | plusieurs |
| Région et fuseau perdus au 2e appel de `details` | Enregistrés dans `Destination` | `trips/models.py`, `integrations/services.py` |
| Pays en anglais non reconnu, ville d'un autre pays choisie | Seconde recherche en anglais ; sinon « introuvable » | `integrations/clients/open_meteo.py` |
| Admin : plantage, propriétaire sans participation, dates non validées | Erreurs affichées, participation synchronisée, formset validé | `trips/admin.py` |
| GraphQL `trips` : nombre de requêtes SQL croissant (N+1) | `select_related` et `prefetch_related` | `trips/schema.py` |
| GraphQL `upcoming` différent de REST | Même règle : date de début à partir d'aujourd'hui | `trips/schema.py` |

## Ajouts

- `Trip.image_url` (REST et GraphQL) : URL de l'image Supabase ; seul le propriétaire peut la modifier. La copie
  d'un voyage ne reprend pas la photo, car supprimer l'original supprimerait aussi le fichier.
- `Destination.region` et `Destination.timezone`, remplis par le géocodage.
- Migration `0002_image_region_fuseau` : lancer `python manage.py migrate`.
- Déploiement : `gunicorn`, `whitenoise`, en-tête HTTPS du proxy, `CSRF_TRUSTED_ORIGINS`, limites de requêtes réglables.
- Django 5.2.18 → 5.2.20 (correctifs de sécurité).
- Render : `build.sh`, `render.yaml` (racine du dépôt), adresse publique ajoutée automatiquement aux hôtes autorisés.
- `seed_demo --si-absent` : crée les données de démonstration une seule fois.
