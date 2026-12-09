import streamlit as st

import api_client

st.set_page_config(page_title="AeroSafe", page_icon="✈️", layout="wide")

st.title("AeroSafe")
st.write("Surveillance et analyse de données aéronautiques.")

flash = st.session_state.pop("flash", None)
if flash:
    st.warning(flash)

if "token" in st.session_state:
    st.success(f"Connectée en tant que {st.session_state['email']} ({st.session_state['role']}).")
    st.write("Utilise le menu à gauche pour consulter un aéronef"
             + (" ou ouvrir le dashboard superviseur." if st.session_state["role"] == "superviseur" else "."))
    if st.button("Se déconnecter"):
        st.session_state.clear()
        st.rerun()
else:
    with st.form("login"):
        email = st.text_input("Email")
        password = st.text_input("Mot de passe", type="password")
        submitted = st.form_submit_button("Se connecter")
    if submitted:
        result = api_client.login(email, password)
        if result:
            st.session_state.update(result)
            st.rerun()
        else:
            st.error("Email ou mot de passe incorrect.")
    if api_client.USE_MOCK:
        st.info("Mode simulé. Comptes de test : user@aerosafe.test / user (utilisateur) "
                "et admin@aerosafe.test / admin (superviseur).")
