import folium
import pandas as pd
import plotly.express as px
import streamlit as st
from streamlit_folium import st_folium

import api_client
from auth import require_login

st.set_page_config(page_title="Aéronef · AeroSafe", layout="wide")
require_login()


def fmt(value, unit, digits=0):
    return "—" if value is None else f"{value:.{digits}f} {unit}"


st.title("Consulter un aéronef")

query = st.text_input("Identifiant ICAO24 ou indicatif", placeholder="ex. AFR1234 ou 3944ef")
if not query:
    st.caption("Saisis un identifiant pour commencer.")
    st.stop()

results = api_client.search_aircraft(query)
if not results:
    st.info("Aucun aéronef trouvé. Vérifie l'identifiant ou l'indicatif.")
    st.stop()

choice = st.selectbox(
    "Aéronef", results,
    format_func=lambda a: f"{a.get('callsign') or 'sans indicatif'} ({a['icao24']}) · "
                          f"{a.get('origin_country') or 'pays inconnu'}",
)
icao24 = choice["icao24"]

stats = api_client.get_stats(icao24)
if stats:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Observations", "—" if stats.get("observations") is None else stats["observations"])
    c2.metric("Altitude max", fmt(stats.get("altitude_max"), "m"))
    c3.metric("Vitesse moyenne", fmt(stats.get("velocity_mean"), "m/s"))
    c4.metric("Durée", fmt(stats.get("duration_min"), "min"))

obs = pd.DataFrame(api_client.get_trajectory(icao24))
if obs.empty:
    st.info("Pas d'observation pour cet aéronef.")
    st.stop()
obs["time"] = pd.to_datetime(obs["time"])
# Ordre chronologique garanti (carte, marqueurs début/fin, graphiques)
obs = obs.sort_values("time").reset_index(drop=True)

# Sécurité : l'API ne devrait renvoyer que des positions valides, mais on ne trace jamais un point nul
valid = obs.dropna(subset=["lat", "lon"])
ignored = len(obs) - len(valid)

st.subheader("Trajectoire")
m = folium.Map(location=[valid["lat"].mean(), valid["lon"].mean()], zoom_start=6)
folium.PolyLine(valid[["lat", "lon"]].values.tolist(), color="#0B5FA5", weight=3).add_to(m)
folium.Marker(valid[["lat", "lon"]].values[0].tolist(), tooltip="Début").add_to(m)
folium.Marker(valid[["lat", "lon"]].values[-1].tolist(), tooltip="Dernière position").add_to(m)
st_folium(m, height=450, use_container_width=True, returned_objects=[])
if ignored:
    st.caption(f"{ignored} observation(s) sans position ignorée(s) sur la carte.")

st.subheader("Paramètres de vol")
col1, col2 = st.columns(2)
col1.plotly_chart(px.line(obs, x="time", y="altitude", title="Altitude (m)"),
                  width="stretch")
col2.plotly_chart(px.line(obs, x="time", y="velocity", title="Vitesse (m/s)"),
                  width="stretch")
# Points seuls pour la direction : une ligne ferait un faux saut entre 359° et 1°
fig_heading = px.scatter(obs, x="time", y="heading", title="Direction (°)")
fig_heading.update_yaxes(range=[0, 360])
st.plotly_chart(fig_heading, width="stretch")
