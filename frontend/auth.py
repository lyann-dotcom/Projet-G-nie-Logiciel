"""Contrôle d'accès côté interface. Le vrai contrôle reste côté API (C)."""
import time

import streamlit as st

import api_client


def require_login(role=None):
    if "token" not in st.session_state:
        st.warning("Connecte-toi pour accéder à cette page : retourne à l'accueil (« app » dans le menu à gauche).")
        st.stop()
    # Le jeton expire après 1 h et il n'y a pas de refresh token : on se reconnecte
    if time.time() > st.session_state.get("expires_at", 0):
        api_client.redirect_to_login("Ta session a expiré. Reconnecte-toi.")
    if role and st.session_state.get("role") != role:
        st.error("Cette page est réservée au profil superviseur.")
        st.stop()
    with st.sidebar:
        st.caption(f"Connectée en tant que **{st.session_state['email']}** ({st.session_state['role']})")
        if st.button("Se déconnecter"):
            st.session_state.clear()
            st.rerun()
