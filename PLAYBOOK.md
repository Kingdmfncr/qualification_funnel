# Playbook — Funnel de Qualification Asynchrone

> Guide opératoire structuré en 4 volets (Définitions / Process / Documentation / Templates).
> Rappel : outil opérationnel réel (pas un POC de démonstration) — liens de paiement Stripe en mode live, webhook Make actif. Voir [`README.md`](README.md).
> **Dernière mise à jour** : 28/08/2026

---

## 1. Définitions

| Terme | Définition |
|---|---|
| **Qualifié** | Score budget ≥ 1 ET score urgence ≥ 1 (`BUDGET_SCORE`, `URGENCY_SCORE`) — route vers un lien de paiement direct |
| **Honeypot** | Champ caché `site_web` (via `st.container(key="hp")`) : un bot le remplit, un humain non — combiné à un délai minimal de 3s avant soumission |
| **Synthèse IA** | Résumé optionnel du texte libre (Q5) via Claude Haiku, BYOK, jamais stockée — dégrade silencieusement si pas de clé |
| **Notification fire-and-forget** | L'appel au webhook Make ne bloque jamais l'affichage du diagnostic, même en cas de panne (`notify_make`) |

---

## 2. Process

```mermaid
flowchart LR
    A[1. Formulaire 5 questions] --> B[2. Anti-bot honeypot + delai]
    B --> C[3. Scoring budget/urgence]
    C --> D[4. Enregistrement + notification Make]
    D --> E[5. Routing paiement ou ressources gratuites]
```

1. **Formulaire** (`app.py`) — 5 questions (défi, stade, urgence, budget, texte libre) + email.
2. **Anti-bot** — champ honeypot invisible + délai minimal de 3s entre chargement et soumission ; une soumission qui déclenche l'un ou l'autre est silencieusement ignorée (`is_bot`).
3. **Scoring** (`BUDGET_SCORE`, `URGENCY_SCORE`) — barème déclaratif en tête de fichier, pas de logique cachée dans le formulaire.
4. **Enregistrement** (`save_lead`) dans `data/leads.csv` (gitignored) + notification webhook Make (`notify_make`, URL lue depuis `st.secrets`, jamais codée en dur).
5. **Routing** — qualifié → liens Stripe live (Audit Flash 150€, Pass Playbook 29€) ; non qualifié → ressources gratuites, jamais de lien de paiement affiché.

**Point de décision réutilisable** : la notification externe (webhook Make) est volontairement fire-and-forget (`try/except` qui avale l'erreur) — une panne d'un système tiers ne doit jamais empêcher l'utilisateur de voir son résultat. Le seul répertoire qui doit rester fiable à 100%, c'est l'affichage du diagnostic et l'enregistrement local du lead.

---

## 3. Documentation

- [`README.md`](README.md) — fonctionnement, lancement local, configuration des secrets.
- `data/leads.csv` — leads enregistrés (gitignored, jamais commité).

---

## 4. Templates

**Ajuster le barème de qualification** : modifier `BUDGET_SCORE` / `URGENCY_SCORE` en tête de `app.py`, et le seuil dans la condition `qualified = ...`.

**Changer les liens de paiement** : `STRIPE_AUDIT_URL` / `STRIPE_PLAYBOOK_URL` en tête de `app.py` — jamais un montant ou un lien codé ailleurs dans le fichier.

**Ajouter une question** : ajouter un `st.radio`/`st.text_area` dans le `st.form`, et l'inclure dans `lead_row` pour qu'elle soit enregistrée et transmise au webhook.

---

*Gisèle Metouck — Consultante Data Steward & Gouvernance · [GitHub](https://github.com/Kingdmfncr)*
