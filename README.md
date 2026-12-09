# ✈ AeroSafe

Plateforme web de **surveillance et d'analyse des données aéronautiques** : suivi des aéronefs à partir des
données ouvertes de l'[OpenSky Network](https://opensky-network.org/), reconstruction de trajectoires sur carte
et **détection automatique d'anomalies de vol** par un moteur de règles métier paramétrable (R1 à R5),
avec un module IA optionnel (Isolation Forest).

> Projet fil rouge du cours *Génie Logiciel et Développement Opérationnel* — IPSA.
> Usage strictement pédagogique : aucune interconnexion avec des systèmes de contrôle aérien réels.

[![CI](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)

## Sommaire

1. [Fonctionnalités](#fonctionnalités)
2. [Architecture](#architecture)
3. [Démarrage rapide](#démarrage-rapide)
4. [Comptes de démonstration](#comptes-de-démonstration)
5. [API REST](#api-rest)
6. [Moteur de règles](#moteur-de-règles-r1-à-r5)
7. [Structure du dépôt](#structure-du-dépôt)
8. [Développement local & tests](#développement-local--tests)
9. [Écarts avec le cahier des charges](#écarts-avec-le-cahier-des-charges)
10. [Équipe](#équipe)

## Fonctionnalités

| Réf. | Fonctionnalité | Profil |
|------|----------------|--------|
| BF1 | Recherche d'un aéronef (OACI24, callsign, pays) | Utilisateur, Superviseur |
| BF2 | Fiche détaillée d'un aéronef | Utilisateur, Superviseur |
| BF3 | Observations (position, altitude, vitesse, cap, horodatage) | Utilisateur, Superviseur |
| BF4 | Trajectoire sur carte interactive (Leaflet) avec marqueurs d'alertes | Utilisateur, Superviseur |
| BF5 | Courbes temporelles et statistiques de vol | Utilisateur, Superviseur |
| BF6 | Activation / seuils des règles R1 à R5 | Superviseur |
| BF7 | Liste, détail et acquittement des alertes | Superviseur |
| BF8 | Dashboard de supervision (KPIs, alertes, règles) | Superviseur |
| BF9 | Authentification JWT et accès par rôle (RBAC) | Tous |
| BF10 | *(optionnel)* Score d'anomalie IA comparé aux règles | Superviseur |

## Architecture

Architecture 3-tiers conteneurisée, découplée en couches côté back-end :

```
┌────────────┐   /api    ┌──────────────────────────────────────────┐    ┌────────────────────┐
│  Frontend  │ ────────▶ │ API FastAPI                              │ ─▶ │ PostgreSQL 16      │
│ React + TS │           │ routes → services → repositories → ORM   │    │ + PostGIS          │
│  Leaflet   │           │            └─ RuleEngine (R1…R5)         │    └────────────────────┘
└────────────┘           └──────────────────────────────────────────┘              ▲
                                                                                   │
                         ┌──────────────────────────────────────────┐              │
   OpenSky Network ────▶ │ Worker d'ingestion                       │ ─────────────┘
   (ou simulateur)       │ StateSource → ObservationProcessor       │
                         └──────────────────────────────────────────┘
```

| Couche | Rôle | Classes principales |
|--------|------|---------------------|
| `api/` | Routes HTTP, dépendances, RBAC | `deps.require_roles`, routers |
| `services/` | Logique applicative | `AuthService`, `AircraftService`, `AlertService`, `RuleService`, `DashboardService`, `AnomalyService`, `Seeder` |
| `repositories/` | Accès aux données (SQLAlchemy) | `UserRepository`, `AircraftRepository`, `ObservationRepository`, `RuleRepository`, `AlertRepository` |
| `rules/` | Domaine pur (sans ORM ni FastAPI) | `Rule` (abstraite), `LastContactDelayRule`…`HeadingChangeRule`, `RuleEngine`, `SeverityClassifier` |
| `ingestion/` | Collecte et traitement | `StateSource`, `OpenSkyClient`, `FlightSimulator`, `ObservationProcessor`, `IngestionWorker` |
| `ml/` | Module IA optionnel | `AnomalyScorer` |
| `core/` | Config, sécurité, base | `Settings`, `Database`, `PasswordHasher`, `TokenService` |

**Ajouter une règle R6** : créer une sous-classe de `Rule` (`compute()` + métadonnées) dans
`backend/app/rules/implementations.py`, l'ajouter à `default_rules()` et insérer sa ligne dans `regles_metier`
(le `Seeder` le fait automatiquement au démarrage de l'API).

## Démarrage rapide

Prérequis : Docker et Docker Compose.

```bash
git clone <url-du-depot> aerosafe && cd aerosafe
cp .env.example .env
docker compose up --build
```

| Service | URL |
|---------|-----|
| Application web | http://localhost:3000 |
| API + documentation Swagger | http://localhost:8000/docs |

**Mode démo hors-ligne** (sans OpenSky, avec des anomalies injectées pour déclencher R1 à R5) : dans `.env`,
mettre `INGESTION_SOURCE=simulation` puis relancer `docker compose up`.

**Données réelles** : `INGESTION_SOURCE=opensky` (défaut). L'accès anonyme est limité par OpenSky ;
pour un quota supérieur, renseigner `OPENSKY_CLIENT_ID` / `OPENSKY_CLIENT_SECRET` (client API OAuth2 créé
sur votre compte OpenSky). La zone interrogée est réglée par `OPENSKY_BBOX` (France par défaut).

## Comptes de démonstration

Créés automatiquement au premier démarrage (modifiables dans `.env`) :

| Profil | E-mail | Mot de passe |
|--------|--------|--------------|
| Superviseur | `superviseur@aerosafe.dev` | `Superviseur123!` |
| Utilisateur | `utilisateur@aerosafe.dev` | `Utilisateur123!` |

> ⚠️ Changer ces mots de passe et `JWT_SECRET` avant tout déploiement hors démonstration.
> L'inscription (`POST /api/auth/register`) crée uniquement des comptes **Utilisateur**.

## API REST

Documentation interactive complète : `/docs` (OpenAPI).

| Méthode | Route | Accès |
|---------|-------|-------|
| POST | `/api/auth/register` · `/api/auth/login` | public |
| GET | `/api/auth/me` | authentifié |
| GET | `/api/aircraft?q=&icao24=&callsign=&country=` | authentifié |
| GET | `/api/aircraft/{icao24}` | authentifié |
| GET | `/api/aircraft/{icao24}/observations?hours=` | authentifié |
| GET | `/api/aircraft/{icao24}/trajectory?hours=` | authentifié |
| GET | `/api/aircraft/{icao24}/stats?hours=` | authentifié |
| GET | `/api/aircraft/{icao24}/anomaly-score` | Superviseur |
| GET | `/api/alerts` · `/api/alerts/{id}` | Superviseur |
| POST | `/api/alerts/{id}/acknowledge` | Superviseur |
| GET · PUT | `/api/rules` · `/api/rules/{code}` | Superviseur |
| GET | `/api/dashboard` | Superviseur |
| GET | `/api/health` | public |

## Moteur de règles (R1 à R5)

À chaque nouvelle observation, l'état courant *t* est comparé à l'observation précédente *t-1*.
Les seuils sont stockés en base et **modifiables à chaud** (relus à chaque lot ingéré). Chaque alerte conserve la
**valeur observée** et le **seuil appliqué** (traçabilité, BNF3).

| Code | Règle | Condition | Seuil par défaut |
|------|-------|-----------|------------------|
| R1 | Délai trop important depuis le dernier contact | `t - last_contact > S1` | 300 s |
| R2 | Position devenue trop ancienne | `t - time_position > S2` | 180 s |
| R3 | Variation importante d'altitude | `|alt_t - alt_t-1| / Δt > S3` | 25 m/s |
| R4 | Variation importante de vitesse | `|v_t - v_t-1| / Δt > S4` | 15 m/s² |
| R5 | Changement important de direction | `écart de cap > S5` sur `Δt ≤ 30 s` | 45° |

**Criticité dynamique** (optionnel) : rapport *valeur observée / seuil* — `< 1,5` FAIBLE, `≥ 1,5` MOYEN, `≥ 3` CRITIQUE.
**Anti-spam** : une seule alerte par aéronef et par règle sur une fenêtre de `ALERT_COOLDOWN_SECONDS` (300 s).

## Structure du dépôt

```
aerosafe/
├── docker-compose.yml        # db + api + worker + frontend (docker compose up)
├── .env.example
├── .github/workflows/ci.yml  # ruff, pytest, build front, build Docker
├── backend/
│   ├── Dockerfile
│   ├── db/init.sql           # schéma PostgreSQL/PostGIS + règles par défaut
│   ├── app/
│   │   ├── main.py           # create_app()
│   │   ├── core/             # config, database, security, exceptions
│   │   ├── models/           # entités SQLAlchemy
│   │   ├── schemas/          # schémas Pydantic (typage strict)
│   │   ├── repositories/
│   │   ├── services/
│   │   ├── rules/            # moteur de règles R1–R5
│   │   ├── ingestion/        # OpenSky, simulateur, processeur, worker
│   │   ├── ml/               # Isolation Forest (optionnel)
│   │   └── api/              # deps + routes
│   └── tests/                # unit/ + integration/
└── frontend/
    ├── Dockerfile · nginx.conf
    └── src/                  # api/ (ApiClient), auth/, components/, pages/
```

## Développement local & tests

**Back-end** (Python ≥ 3.11) — les tests utilisent SQLite en mémoire, aucune base à installer :

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest --cov=app           # tests unitaires (règles : cas nominaux et limites) + intégration (routes)
ruff check .               # lint
```

Lancer l'API en local contre une base SQLite :

```bash
DATABASE_URL=sqlite:///./aerosafe.db uvicorn app.main:app --reload
DATABASE_URL=sqlite:///./aerosafe.db INGESTION_SOURCE=simulation python -m app.ingestion.worker
```

**Front-end** (Node ≥ 20) :

```bash
cd frontend
npm install
npm run dev                # http://localhost:5173 (proxy /api → localhost:8000)
npm run build
```

## Écarts avec le cahier des charges

- **Table `observations`** : ajout des colonnes `time_position` et `dernier_contact`, indispensables à R1 et R2.
  `geom` (Point 4326) est une colonne PostGIS *générée* depuis `(longitude, latitude)`, créée par `init.sql`.
- **Unités** : altitude en mètres, vitesse en **m/s** (unité OpenSky, cohérente avec le seuil S4) ; l'interface
  affiche les vitesses en km/h.
- **R5** : l'écart de cap est le plus petit écart angulaire (350° → 10° = 20°, et non 340°).
- **R3, R4, R5** sont ignorées si l'aéronef est au sol (roulage, parking), pour éviter les faux positifs.
- **Doublons** : une observation dont le contact radio n'a pas changé depuis la précédente n'est pas stockée.
- **Migrations** : le schéma est créé par `init.sql` (et `create_all` en développement) ; Alembic n'est pas utilisé.

## Équipe

Ly Ann · Gloria · Garisson · Thomas · Ahmed — Cycle Ingénieur IPSA, Génie Logiciel & DevOps.

Données : [OpenSky Network](https://opensky-network.org/) — conditions d'utilisation non commerciale.
