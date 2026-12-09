# AeroSafe · frontend (Streamlit)

## Lancer
```bash
cd frontend
pip install -r requirements.txt
streamlit run app.py
```
Comptes de test (mode simulé) : `user@aerosafe.test` / `user` et `admin@aerosafe.test` / `admin`.

## Brancher la vraie API
```bash
AEROSAFE_USE_MOCK=0 AEROSAFE_API_URL=http://localhost:8000 streamlit run app.py
```

## Structure
- `app.py` : accueil et connexion
- `pages/1_Aeronef.py` : recherche, fiche, carte, graphiques
- `pages/2_Dashboard_superviseur.py` : alertes et seuils (superviseur)
- `api_client.py` : seul point d'accès aux données (simulées ou API)
- `mock_data.py` : données de test, à supprimer quand l'API est prête
- `auth.py` : contrôle d'accès côté interface
