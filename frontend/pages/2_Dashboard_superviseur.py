import math
from datetime import datetime, time as dtime

import pandas as pd
import plotly.express as px
import streamlit as st

import api_client
from auth import require_login

st.set_page_config(page_title="Dashboard · AeroSafe", layout="wide")
require_login(role="superviseur")

PAGE_SIZE = 50


def to_iso(day, end_of_day=False):
    """Date choisie dans l'interface -> ISO 8601 UTC attendu par l'API."""
    if day is None:
        return None
    t = dtime(23, 59, 59) if end_of_day else dtime(0, 0, 0)
    return datetime.combine(day, t).strftime("%Y-%m-%dT%H:%M:%SZ")


st.title("Dashboard superviseur")

rules = api_client.get_rules()
rule_ids = [r["id"] for r in rules]

st.subheader("Alertes")
f1, f2, f3, f4 = st.columns(4)
rule = f1.selectbox("Règle", [None] + rule_ids, format_func=lambda r: "Toutes" if r is None else r)
icao_text = f2.text_input("Aéronef (ICAO24)", placeholder="6 caractères, ex. 3944ef")
day_from = f3.date_input("Du", value=None)
day_to = f4.date_input("Au", value=None)

icao24 = api_client.normalize_icao24(icao_text) if icao_text.strip() else None
if icao_text.strip() and icao24 is None:
    st.warning("L'identifiant ICAO24 doit contenir 6 caractères hexadécimaux (0-9, a-f).")
else:
    filters = {"icao24": icao24, "date_from": to_iso(day_from), "date_to": to_iso(day_to, True)}

    # Total par règle (une requête légère par règle, pour que le graphique reflète toutes les pages)
    counts = pd.DataFrame({
        "rule": rule_ids,
        "count": [api_client.get_alerts(rule=r, limit=1, **filters)["total"] for r in rule_ids],
    })

    page = st.number_input("Page", min_value=1, value=1, step=1)
    result = api_client.get_alerts(rule=rule, limit=PAGE_SIZE, offset=(page - 1) * PAGE_SIZE, **filters)
    total, pages = result["total"], max(1, math.ceil(result["total"] / PAGE_SIZE))

    m1, m2 = st.columns([1, 2])
    m1.metric("Alertes (filtres actuels)", int(counts["count"].sum()) if rule is None else total)
    m2.plotly_chart(px.bar(counts, x="rule", y="count", title="Alertes par règle"),
                    width="stretch")

    if not result["items"]:
        st.info("Aucune alerte pour ces filtres sur cette page.")
    else:
        alerts = pd.DataFrame(result["items"])
        alerts["timestamp"] = pd.to_datetime(alerts["timestamp"])
        # La criticité est facultative (null possible) ; status n'existe que si l'API le fournit
        if "criticality" in alerts:
            alerts["criticality"] = alerts["criticality"].fillna("—")
        columns = [c for c in ["timestamp", "icao24", "rule", "observed_value", "threshold",
                               "criticality", "status", "message"] if c in alerts.columns]
        st.dataframe(alerts[columns], hide_index=True, width="stretch")
        st.caption(f"Page {page} sur {pages} · {total} alerte(s)")

st.subheader("Règles")
for r in rules:
    c1, c2, c3, c4 = st.columns([3, 2, 1, 1])
    c1.write(f"**{r['id']}** · {r.get('name') or r['description']}")
    if r.get("name"):
        c1.caption(r["description"])
    new_value = c2.number_input(f"Seuil ({r['unit']})", min_value=0.01, value=float(r["threshold"]),
                                key=f"th_{r['id']}", label_visibility="collapsed")
    c2.caption(f"Seuil en {r['unit']}")
    active = None
    if "active" in r:
        active = c3.checkbox("Active", value=bool(r["active"]), key=f"act_{r['id']}")
    if c4.button("Enregistrer", key=f"save_{r['id']}"):
        api_client.update_rule(r["id"], new_value, active)
        st.success(f"Règle {r['id']} mise à jour.")
