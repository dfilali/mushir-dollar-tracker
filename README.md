# 📈 Suivi du Cours du Dollar - Marché Parallèle Libyen (سوق المشير - طرابلس)

🌐 **Dashboard en ligne :** [https://dfilali.github.io/mushir-dollar-tracker/](https://dfilali.github.io/mushir-dollar-tracker/)

Projet de scraping et de visualisation en temps réel du cours du dollar américain (USD) sur le marché parallèle libyen (Tripoli - Suq Al-Mushir).

---

## 🌟 Fonctionnalités

- **Sources Telegram en temps réel :**
  - `@suqalmushir`
  - `@lydollar`
- **Taux suivis :**
  - **Dollar Cash (كاش)** : Billets physiques en dinars libyens (LYD)
  - **Dollar Chèque (صك)** : Chèques bancaires commerciaux (Commerce & Développement, Wahda, Jumhouria, etc.)
  - **Virement Turquie (حوالة تركيا)** : Transferts vers la Turquie
- **Dashboard interactif (Chart.js) :**
  - Filtre par période (7 jours, 1 mois, 3 mois, 6 mois, 1 an, tout l'historique)
  - Sélecteur de date personnalisé
  - Statistiques en direct (Dernier cours, Min, Max par période)
- **Automatisation 100% Cloud (GitHub Actions) :**
  - Exécution automatique toutes les 6 heures pour extraire les nouveaux cours et mettre à jour le site web sans intervention humaine.

---

## 🚀 Structure du Projet

```text
├── .github/workflows/
│   └── update_rates.yml      # Automatisation GitHub Actions & déploiement Pages
├── resultats_mushir/
│   ├── cours_dollar_mushir.csv # Base de données historique complète
│   ├── evolution_cours.html  # Dashboard interactif
│   ├── index.html            # Point d'entrée pour l'hébergement web
│   └── messages_bruts.json   # Archive des messages bruts Telegram
├── index.html                # Redirection racine
├── mushir_scrapper.py        # Script de scraping multi-canaux
├── plot_cours.py             # Script de génération du dashboard et des graphiques
├── requirements.txt          # Dépendances Python
└── README.md
```

---

## 💻 Exécution en local

1. **Cloner le projet :**
   ```bash
   git clone https://github.com/<votre-pseudo>/<nom-du-repo>.git
   cd <nom-du-repo>
   ```

2. **Créer l'environnement virtuel et installer les dépendances :**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Lancer le scraping :**
   ```bash
   python mushir_scrapper.py
   ```

4. **Visualiser le graphique :**
   ```bash
   open resultats_mushir/evolution_cours.html
   ```
