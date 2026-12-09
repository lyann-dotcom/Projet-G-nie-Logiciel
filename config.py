"""Configuration partagée par tous les composants (variables d'environnement).

C'est le seul fichier importé par plusieurs modules. Ajoutez ici ce qui est commun,
jamais de logique métier.
"""
import os

# --- Base de données --------------------------------------------------------
# Par défaut : SQLite (aucune installation, pratique pour développer).
# Pour PostgreSQL : AEROSAFE_DATABASE_URL=postgresql+psycopg2://aerosafe:aerosafe@localhost:5432/aerosafe
DATABASE_URL = os.getenv("AEROSAFE_DATABASE_URL", "sqlite:///aerosafe.db")

# --- OpenSky Network --------------------------------------------------------
OPENSKY_API_URL = "https://opensky-network.org/api"
OPENSKY_TOKEN_URL = ("https://auth.opensky-network.org/auth/realms/opensky-network"
                     "/protocol/openid-connect/token")
# Identifiants d'un « API client » créé sur le compte OpenSky (sans eux : accès anonyme, très limité)
OPENSKY_CLIENT_ID = os.getenv("OPENSKY_CLIENT_ID", "")
OPENSKY_CLIENT_SECRET = os.getenv("OPENSKY_CLIENT_SECRET", "")
# Zone collectée : lamin, lomin, lamax, lomax (par défaut : France métropolitaine)
OPENSKY_BBOX = tuple(float(x) for x in
                     os.getenv("AEROSAFE_BBOX", "41.0,-5.0,51.0,10.0").split(","))
# Une zone de 150 degrés carrés coûte 3 crédits par appel pour 4000 crédits par jour
# (environ 1300 appels) : 120 s laisse une marge confortable.
COLLECT_INTERVAL_SECONDS = int(os.getenv("AEROSAFE_COLLECT_INTERVAL", "120"))

# --- Moteur de règles -------------------------------------------------------
RULES_INTERVAL_SECONDS = int(os.getenv("AEROSAFE_RULES_INTERVAL", "60"))
# Seuls les aéronefs vus récemment sont évalués (évite d'alerter sur des vols terminés)
RULES_LOOKBACK_MINUTES = int(os.getenv("AEROSAFE_RULES_LOOKBACK", "30"))

# --- API --------------------------------------------------------------------
API_HOST = os.getenv("AEROSAFE_API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("AEROSAFE_API_PORT", "8000"))
# À changer en dehors du développement !
JWT_SECRET = os.getenv("AEROSAFE_JWT_SECRET", "dev-secret-change-me")
JWT_EXPIRES_SECONDS = int(os.getenv("AEROSAFE_JWT_EXPIRES", "3600"))
# Crée user@aerosafe.test et admin@aerosafe.test au démarrage (développement uniquement)
SEED_DEMO_USERS = os.getenv("AEROSAFE_SEED_DEMO_USERS", "1") == "1"
