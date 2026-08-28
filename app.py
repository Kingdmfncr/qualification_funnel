"""Funnel de qualification asynchrone — diagnostic 2 min, filtre budget/urgence, routing sans appel."""
from __future__ import annotations

import os
import re
import time
from datetime import datetime

import pandas as pd
import requests
import streamlit as st

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_SECONDS_BEFORE_SUBMIT = 3  # anti-bot : un humain ne remplit pas 5 questions en moins de 3s

# ── Design System (surface "paper" claire — DA Sovereign Career) ──────────────
INK    = "#2C2621"
MUTED  = "#5C544E"
GOLD   = "#C5A059"
PAPER  = "#FAF9F6"
DANGER = "#C0574A"

# ── Liens de paiement (Stripe, mode live) ───────────────────────────────────────
STRIPE_AUDIT_URL    = "https://buy.stripe.com/fZubJ04Si7vg28k7jGco000"  # Audit Flash Asynchrone — 150€
STRIPE_PLAYBOOK_URL = "https://buy.stripe.com/8x2bJ04Si8zk28kbzWco001"  # Pass Playbook / Template — 29€
PLAYBOOKS_URL       = "https://github.com/Kingdmfncr"                   # TODO Gisèle : ressources gratuites

# Webhook Make : reçoit chaque soumission, envoie l'email automatique (lien Stripe) si qualifié.
# Scénario Make "Qualification Funnel -> Email Audit Flash" (id 6914937).
# Lu depuis st.secrets (Streamlit Cloud > Manage app > Secrets), jamais en clair dans le repo public.
# st.secrets.get() leve StreamlitSecretNotFoundError (pas juste KeyError) quand aucun
# secrets.toml n'existe du tout, d'ou le try/except plutot qu'un simple .get() avec defaut.
try:
    MAKE_WEBHOOK_URL = st.secrets.get("MAKE_WEBHOOK_URL", "")
except Exception:
    MAKE_WEBHOOK_URL = ""

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
LEADS_CSV = os.path.join(DATA_DIR, "leads.csv")

st.set_page_config(page_title="Diagnostic rapide", page_icon="🎯", layout="centered")

st.markdown(f"""
<style>
  .stApp {{ background-color: {PAPER}; }}
  h1, h2, h3 {{ color: {INK}; }}
  p, label, .stMarkdown {{ color: {MUTED}; }}
  .stButton button, .stFormSubmitButton button {{
    background-color: {GOLD}; color: {INK}; border: none; border-radius: 8px; font-weight: 600;
  }}
  .result-box {{
    background: #FFFFFF; border: 1px solid rgba(197,160,89,.3); border-left: 4px solid {GOLD};
    border-radius: 10px; padding: 24px; margin: 16px 0;
  }}
  .result-box.declined {{ border-left-color: {DANGER}; }}
  .st-key-hp {{ position: absolute; left: -9999px; height: 0; overflow: hidden; }}
</style>
""", unsafe_allow_html=True)

BUDGET_SCORE = {"< 500 € / ressources gratuites": 0, "1 000 € à 2 500 €": 1, "Plus de 3 000 €": 2}
URGENCY_SCORE = {"Immédiatement (30 prochains jours)": 2, "D'ici 1 à 3 mois": 1, "Je prends juste des informations": 0}


def save_lead(row: dict) -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    df_new = pd.DataFrame([row])
    if os.path.exists(LEADS_CSV):
        df_new.to_csv(LEADS_CSV, mode="a", header=False, index=False)
    else:
        df_new.to_csv(LEADS_CSV, index=False)


def notify_make(row: dict) -> None:
    """Webhook fire-and-forget : une panne de Make ne doit jamais bloquer le diagnostic affiché."""
    if not MAKE_WEBHOOK_URL:
        return
    try:
        requests.post(MAKE_WEBHOOK_URL, json=row, timeout=5)
    except Exception:
        pass


def synthesize_with_claude(api_key: str, contexte: str, defi: str, stade: str) -> str | None:
    """Synthèse optionnelle du texte libre (Q5) — BYOK, jamais stockée."""
    try:
        from anthropic import Anthropic
        client = Anthropic(api_key=api_key)
        prompt = (
            f"Un prospect freelance a répondu à un diagnostic. Défi : {defi}. Stade : {stade}. "
            f"Son message libre : \"{contexte}\"\n\n"
            "En 2 phrases maximum, résume ce qu'il cherche vraiment et suggère un angle "
            "d'attaque pour la note d'analyse écrite à lui envoyer. Pas de formule de politesse."
        )
        msg = client.messages.create(
            model="claude-haiku-4-5-20251001", max_tokens=200, temperature=0,
            messages=[{"role": "user", "content": prompt}],
        )
        return msg.content[0].text.strip()
    except Exception as e:
        st.sidebar.error(f"Synthèse IA indisponible : {e}")
        return None


# ── Sidebar ────────────────────────────────────────────────────────────────────
st.sidebar.title("⚙️ Configuration")
api_key = st.sidebar.text_input("Clé API Anthropic (optionnel)", type="password",
                                 help="BYOK — utilisée uniquement pour synthétiser votre message, jamais stockée.")
st.sidebar.caption("🔒 Sans clé : diagnostic basé uniquement sur vos réponses aux choix multiples.")

# ── Formulaire ─────────────────────────────────────────────────────────────────
st.title("🎯 Diagnostic rapide")
st.caption("5 questions, 2 minutes — pour savoir si on peut vraiment vous aider.")

if "result" not in st.session_state:
    st.session_state.result = None
if "form_loaded_at" not in st.session_state:
    st.session_state.form_loaded_at = time.time()

with st.form("diagnostic"):
    defi = st.radio(
        "1. Quel est votre défi prioritaire actuellement ?",
        ["Structurer mes processus et mes offres",
         "Automatiser l'acquisition de prospects qualifiés",
         "Créer un système d'analyse ou de reporting (IA / Data / Streamlit)",
         "Autre"],
    )
    stade = st.radio(
        "2. À quel stade se trouve votre activité ou projet aujourd'hui ?",
        ["En phase de lancement / test d'idée",
         "Activité établie, je cherche à optimiser et dépasser un palier",
         "Grande entreprise / équipe structurée cherchant une solution sur-mesure"],
    )
    urgence = st.radio(
        "3. Quand souhaitez-vous mettre en place cette solution ?",
        list(URGENCY_SCORE.keys()),
    )
    budget = st.radio(
        "4. Quel est le budget prévu pour résoudre ce problème ?",
        list(BUDGET_SCORE.keys()),
    )
    contexte = st.text_area("5. Résumez en 2 phrases votre objectif principal ou votre blocage actuel.", height=80)
    email = st.text_input("Votre email (pour vous recontacter)")
    with st.container(key="hp"):
        site_web = st.text_input("Votre site web", autocomplete="off")

    submitted = st.form_submit_button("Obtenir mon diagnostic")

if submitted:
    is_bot = bool(site_web.strip()) or (time.time() - st.session_state.form_loaded_at) < MIN_SECONDS_BEFORE_SUBMIT
    if is_bot:
        st.session_state.result = None
    elif not EMAIL_RE.match(email.strip()):
        st.error("Merci d'indiquer une adresse email valide pour recevoir votre diagnostic.")
    else:
        qualified = BUDGET_SCORE[budget] >= 1 and URGENCY_SCORE[urgence] >= 1
        synthese = synthesize_with_claude(api_key, contexte, defi, stade) if api_key and contexte.strip() else None

        lead_row = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "email": email, "defi": defi, "stade": stade, "urgence": urgence,
            "budget": budget, "contexte": contexte, "qualifie": qualified,
            "synthese_ia": synthese or "",
        }
        save_lead(lead_row)
        notify_make(lead_row)
        st.session_state.result = {"qualified": qualified, "synthese": synthese}

if st.session_state.result:
    r = st.session_state.result
    if r["qualified"]:
        st.markdown(f"""<div class="result-box">
          <h3>✅ Merci — votre profil correspond à ce qu'on peut traiter efficacement</h3>
          <p><strong>Pas de visio, pas de créneau à réserver</strong> : payez, puis vous recevez une
          note d'analyse écrite personnalisée sous 48h, avec 2-3 recommandations priorisées.</p>
          <a href="{STRIPE_AUDIT_URL}" target="_blank">💳 Audit Flash Asynchrone — 150€</a><br><br>
          <p style="font-size:.85rem">Besoin de quelque chose de plus léger ?</p>
          <a href="{STRIPE_PLAYBOOK_URL}" target="_blank">📦 Accès direct au Pass Playbook/Template — 29€</a>
        </div>""", unsafe_allow_html=True)
        if r["synthese"]:
            st.info(f"🤖 {r['synthese']}")
    else:
        st.markdown(f"""<div class="result-box declined">
          <h3>Merci pour votre message</h3>
          <p>Sur la base de vos réponses, ce n'est probablement pas encore le bon moment pour un
          accompagnement payant. Voici des ressources gratuites qui peuvent déjà vous aider :</p>
          <a href="{PLAYBOOKS_URL}" target="_blank">📚 Accéder aux ressources gratuites</a>
        </div>""", unsafe_allow_html=True)

st.caption("Construit avec l'IA · Gisèle Metouck")
