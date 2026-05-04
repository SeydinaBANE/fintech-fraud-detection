import os
import requests
import pandas as pd
import streamlit as st
import plotly.express as px
from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv("API_URL", "http://localhost:8001")

st.set_page_config(
    page_title="Fraud Detection — Fintech Africa",
    page_icon="🛡️",
    layout="wide"
)

st.title("🛡️ Fraud Detection Dashboard")
st.caption("Système de détection de fraude — Fintech Afrique de l'Ouest")

# ── KPIs ──
try:
    stats = requests.get(f"{API_URL}/stats", timeout=5).json()
except Exception:
    st.error("Impossible de joindre l'API. Vérifiez que le serveur est lancé sur " + API_URL)
    st.stop()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total transactions",  stats["total_transactions"])
col2.metric("Fraudes détectées",   stats["nb_fraudes"])
col3.metric("Taux de fraude",      f"{stats['nb_fraudes']/stats['total_transactions']*100:.1f}%")
col4.metric("Montant frauduleux",  f"{stats['montant_fraude_fcfa']:,.0f} FCFA")

st.divider()

# ── TRANSACTIONS RÉCENTES ──
try:
    txs = requests.get(f"{API_URL}/transactions", timeout=5).json()
    df  = pd.DataFrame(txs)
except Exception:
    st.warning("Impossible de charger les transactions.")
    df  = pd.DataFrame()

col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Transactions récentes")
    if not df.empty:
        st.dataframe(
            df[["nom","type_tx","montant","pays_destination","heure","est_fraude","score_fraude"]],
            use_container_width=True
        )

with col_right:
    st.subheader("Répartition fraude / normal")
    fig_pie = px.pie(
        values=[stats["nb_fraudes"], stats["total_transactions"] - stats["nb_fraudes"]],
        names=["Fraude", "Normal"],
        color_discrete_sequence=["#ef4444", "#22c55e"]
    )
    st.plotly_chart(fig_pie, use_container_width=True)

st.divider()

# ── TESTER UNE TRANSACTION ──
st.subheader("Tester une transaction en temps réel")

col_a, col_b, col_c = st.columns(3)
with col_a:
    montant  = st.number_input("Montant (FCFA)", min_value=100, max_value=2000000, value=50000)
    heure    = st.slider("Heure", 0, 23, 10)
with col_b:
    type_tx  = st.selectbox("Type", ["transfert", "paiement", "retrait", "depot"])
    origine  = st.selectbox("Pays origine", ["Senegal","Mali","Ghana","Guinee","Togo"])
with col_c:
    dest     = st.selectbox("Pays destination", ["Senegal","Mali","Ghana","Guinee","Togo","Russie","Chine","Dubai","Nigeria"])

if st.button("Analyser la transaction", type="primary"):
    with st.spinner("Analyse en cours..."):
        try:
            response = requests.post(f"{API_URL}/predict", json={
                "montant": montant, "heure": heure,
                "type_tx": type_tx, "pays_origine": origine,
                "pays_destination": dest
            }, timeout=30)
            response.raise_for_status()
            result = response.json()
        except requests.exceptions.Timeout:
            st.error("L'API met trop de temps à répondre. Réessayez.")
            st.stop()
        except Exception as e:
            st.error(f"Erreur lors de l'analyse : {e}")
            st.stop()

    niveau = result["niveau_risque"]
    score  = result["score_fraude"]

    if niveau == "CRITIQUE":
        st.error(f"🚨 FRAUDE CRITIQUE — Score : {score:.2%}")
    elif niveau == "ÉLEVÉ":
        st.warning(f"⚠️ RISQUE ÉLEVÉ — Score : {score:.2%}")
    else:
        st.success(f"Transaction normale — Score : {score:.2%}")

    st.markdown("### Rapport d'analyse (Claude Haiku)")
    st.markdown(result["rapport_llm"])
