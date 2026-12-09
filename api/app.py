"""Application FastAPI : assemble les routes sous /api/v1 et initialise la base au démarrage."""
import os
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

import config
from api import security
from api.deps import get_db
from api.routes import aircraft, alerts, auth, dashboard, rules, users
from database.session import init_db, session_scope

DESCRIPTION = """
API de l'application **AeroSafe** : surveillance et analyse des données aéronautiques
(OpenSky Network).

## Authentification
1. Créer un compte avec `POST /auth/register` (rôle *utilisateur*).
2. Se connecter avec `POST /auth/login` (JSON : email et mot de passe).
3. Envoyer le jeton reçu dans chaque requête : `Authorization: Bearer <access_token>`.

La durée de validité est renvoyée dans `expires_in` (secondes). Après expiration, l'API répond 401.

## Rôles
- **utilisateur** : consulte les aéronefs, leurs observations, trajectoires, statistiques,
  les alertes et les règles.
- **superviseur** : tout ce que fait l'utilisateur, plus la gestion des utilisateurs, la
  modification des seuils des règles et le dashboard.

## Codes d'erreur
- **401** : non connecté, jeton invalide ou expiré. **403** : rôle insuffisant.
- **404** : ressource introuvable. **409** : conflit (email déjà utilisé).
- **422** : paramètres invalides. Format des erreurs : `{"detail": "message"}`.

## Conventions
- Dates et heures : ISO 8601 en UTC (suffixe Z). Filtres de période : `from` et `to`.
- Pagination : `limit` et `offset`, réponse `{items, total, limit, offset}`.
- Tri : du plus récent au plus ancien par défaut (paramètre `order`).
- Unités : altitude en mètres, vitesse en m/s, direction en degrés.
"""

TAGS = [
    {"name": "Authentification", "description": "Inscription, connexion et compte connecté."},
    {"name": "Utilisateurs", "description": "Gestion des comptes et des rôles (superviseur)."},
    {"name": "Aéronefs", "description": "Recherche, fiche, observations, trajectoire (GeoJSON) et statistiques."},
    {"name": "Alertes", "description": "Alertes générées par les règles métier R1 à R5."},
    {"name": "Règles métier", "description": "Consultation des règles, modification des seuils (superviseur)."},
    {"name": "Dashboard superviseur", "description": "Indicateurs de supervision (superviseur)."},
    {"name": "Technique", "description": "Contrôle de l'état de l'API et de la base."},
]


@asynccontextmanager
async def lifespan(app):
    init_db()
    if config.SEED_DEMO_USERS:
        with session_scope() as session:
            security.seed_demo_users(session)
    yield


app = FastAPI(
    title="AeroSafe API",
    description=DESCRIPTION,
    version="1.0.0",
    openapi_tags=TAGS,
    lifespan=lifespan,
)

_origins = os.getenv(
    "AEROSAFE_CORS_ORIGINS",
    "http://localhost:3000,http://localhost:5173,http://localhost:8501",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _origins.split(",") if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)

v1 = APIRouter(prefix="/api/v1")
for module in (auth, users, aircraft, alerts, rules, dashboard):
    v1.include_router(module.router)
app.include_router(v1)


def _health(db: Session):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}


@app.get("/health", tags=["Technique"], summary="État de l'API et de la base")
def health(db: Session = Depends(get_db)):
    return _health(db)


@app.get("/api/v1/health", tags=["Technique"], summary="État de l'API et de la base")
def health_v1(db: Session = Depends(get_db)):
    return _health(db)
