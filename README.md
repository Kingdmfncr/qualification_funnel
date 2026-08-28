# Funnel de Qualification Asynchrone

Outil de diagnostic en 5 questions : qualifie automatiquement un prospect (budget + urgence) et route vers un paiement direct (Audit Flash Asynchrone, note écrite sous 48h, zéro appel) ou vers des ressources gratuites, sans jamais bloquer d'agenda avec un appel non filtré.

## Fonctionnement

- Les 5 réponses sont scorées (budget + urgence) : qualifié ou non, sans intervention humaine à cette étape.
- Si qualifié : lien de paiement direct vers l'Audit Flash Asynchrone (150 €) ou, en repli plus léger, le Pass Playbook/Template (29 €).
- Si non qualifié : redirection vers des ressources gratuites plutôt qu'un lien de paiement.
- Si une clé API Anthropic est fournie (BYOK, jamais stockée) : synthèse en 2 phrases du champ texte libre (Q5) via Claude Haiku, pour préparer la note d'analyse.
- Chaque soumission est enregistrée dans `data/leads.csv` (créé automatiquement, exclu du dépôt) et notifiée à un scénario Make qui déclenche l'email de suivi automatique.

## Lancer en local

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Configuration (secrets)

Le webhook Make n'est plus codé en dur dans le repo. Ajouter dans `.streamlit/secrets.toml` (local) ou dans Streamlit Cloud > Manage app > Secrets :

```toml
MAKE_WEBHOOK_URL = "https://hook.eu1.make.com/..."
```

Sans ce secret, le diagnostic fonctionne normalement mais aucune notification n'est envoyée à Make.

## Anti-spam

Champ honeypot invisible (« Votre site web », doit rester vide) + délai minimal de 3s entre l'affichage du formulaire et la soumission. Une soumission suspecte est silencieusement ignorée, sans message d'erreur donné au bot.

Construit avec l'IA — Gisèle Metouck.
