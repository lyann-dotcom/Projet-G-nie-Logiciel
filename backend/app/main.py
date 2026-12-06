from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import models  # noqa: F401  (enregistre les tables)
from app.config import settings
from app.database import Base, engine, get_db
from app.routers import aircraft, alerts, auth, dashboard, rules, users

# Provisoire : création de la table users en développement.
# A retirer quand les migrations de l'équipe (membre A) la créeront.
Base.metadata.create_all(bind=engine)

DESCRIPTION = """
API de l'application **AeroSafe** : surveillance et analyse des données
aéronautiques (OpenSky Network).

## Authentification
1. Créer un compte avec `POST /auth/register` (rôle *utilisateur*).
2. Se connecter avec `POST /auth/login` (JSON : email et mot de passe).
3. Envoyer le jeton reçu dans chaque requête :
   `Authorization: Bearer <access_token>`.

Le jeton est valable 60 minutes. Après expiration, l'API répond 401.

## Rôles
- **utilisateur** : consulte les aéronefs, leurs observations, trajectoires,
  statistiques, les alertes et les règles.
- **superviseur** : tout ce que fait l'utilisateur, plus la gestion des
  utilisateurs, le changement de statut des alertes, la modification des
  règles et le dashboard.

## Codes d'erreur
- **401** : non connecté, jeton invalide ou expiré.
- **403** : connecté mais rôle insuffisant.
- **404** : ressource introuvable. **409** : conflit (email déjà utilisé).
- **422** : paramètres invalides.

Format des erreurs : `{"detail": "message"}`.

## Conventions
- Dates et heures : ISO 8601 en UTC. Filtres de période : `from` et `to`.
- Pagination : `limit` et `offset`, réponse `{items, total, limit, offset}`.
- Tri : du plus récent au plus ancien par défaut (paramètre `order`).
- Unités : altitude en mètres, vitesse en m/s, direction en degrés.
"""

TAGS = [
    {
        "name": "Authentification",
        "description": "Inscription, connexion et compte connecté.",
    },
    {
        "name": "Utilisateurs",
        "description": "Gestion des comptes et des rôles (superviseur uniquement).",
    },
    {
        "name": "Aéronefs",
        "description": "Recherche, fiche, observations, trajectoire (GeoJSON) "
        "et statistiques de vol.",
    },
    {
        "name": "Alertes",
        "description": "Alertes générées par les règles métier R1 à R5.",
    },
    {
        "name": "Règles métier",
        "description": "Consultation des règles et modification des seuils "
        "(superviseur uniquement).",
    },
    {
        "name": "Dashboard superviseur",
        "description": "Indicateurs de supervision (superviseur uniquement).",
    },
    {
        "name": "Technique",
        "description": "Contrôle de l'état de l'API et de la base.",
    },
]

app = FastAPI(
    title="AeroSafe API",
    description=DESCRIPTION,
    version="1.0.0",
    openapi_tags=TAGS,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"

app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(users.router, prefix=API_PREFIX)
app.include_router(aircraft.router, prefix=API_PREFIX)
app.include_router(alerts.router, prefix=API_PREFIX)
app.include_router(rules.router, prefix=API_PREFIX)
app.include_router(dashboard.router, prefix=API_PREFIX)


@app.get(
    f"{API_PREFIX}/health",
    tags=["Technique"],
    summary="État de l'API et de la base",
)
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}
