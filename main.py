"""Point d'entrée unique d'AeroSafe.

Ce fichier ne contient aucune logique métier : il lance un composant à la fois.

    python main.py initdb      # crée les tables et les règles par défaut
    python main.py collect     # acquisition des données OpenSky
    python main.py rules       # moteur de règles (génération des alertes)
    python main.py api         # API FastAPI
    python main.py frontend    # interface Streamlit
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent


def run_initdb():
    from database.session import init_db
    init_db()
    print("Base initialisée.")


def run_collector():
    from collector.service import run
    run()


def run_rules():
    from rules.engine import run
    run()


def run_api():
    import uvicorn
    from config import API_HOST, API_PORT
    uvicorn.run("api.app:app", host=API_HOST, port=API_PORT, reload=True)


def run_frontend():
    # Streamlit a son propre serveur : on le lance dans un sous-processus
    subprocess.run([sys.executable, "-m", "streamlit", "run", "app.py"], cwd=ROOT / "frontend")


COMPONENTS = {
    "initdb": run_initdb,
    "collect": run_collector,
    "rules": run_rules,
    "api": run_api,
    "frontend": run_frontend,
}


def main():
    parser = argparse.ArgumentParser(description="AeroSafe")
    parser.add_argument("component", choices=COMPONENTS, help="composant à lancer")
    args = parser.parse_args()
    try:
        COMPONENTS[args.component]()
    except NotImplementedError as e:
        print(f"[{args.component}] pas encore implémenté : {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
