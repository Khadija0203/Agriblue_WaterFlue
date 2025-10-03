# � Frontend Streamlit - AgriBlue WaterFlow

Interface utilisateur interactive et simple pour la plateforme AgriBlue WaterFlow, développée avec Streamlit.

## 🎨 Caractéristiques

- **Design AgriBlue** : Couleurs vert et bleu avec CSS personnalisé
- **Interface Simple** : Navigation intuitive et responsive
- **Interactivité** : Graphiques dynamiques avec Plotly
- **Temps Réel** : Données actualisées depuis l'API Gateway
- **Multi-Pages** : Organisation claire des fonctionnalités

## 🚀 Démarrage Rapide

### Option 1: Avec Docker (Recommandé)

```bash
# Depuis la racine du projet
docker-compose up -d frontend
```

L'interface sera disponible sur http://localhost:8501

### Option 2: Installation Locale

#### Windows (PowerShell)
```powershell
cd frontend
.\run_streamlit.ps1
```

#### Linux/macOS (Bash)
```bash
cd frontend
chmod +x run_streamlit.sh
./run_streamlit.sh
```

#### Manuel
```bash
# Créer un environnement virtuel
python -m venv venv

# Activer l'environnement (Windows)
venv\Scripts\activate
# Ou pour Linux/macOS
source venv/bin/activate

# Installer les dépendances
pip install -r requirements_streamlit.txt

# Lancer l'application
streamlit run streamlit_app.py
```

## 📱 Pages Disponibles

### 🏠 **Accueil**
- Métriques principales (économies, parcelles, rendements)
- Aperçu des fonctionnalités
- Alertes et notifications en temps réel

### 🛰️ **Données Satellite**
- Sélection et analyse des parcelles
- Visualisation des cartes satellite
- Indices de végétation (NDVI, stress hydrique)

### 🌦️ **Météo & Prédictions**
- Conditions météorologiques actuelles
- Prévisions sur 7 jours
- Graphiques interactifs température/précipitations

### 💧 **Recommandations d'Irrigation**
- Plans d'irrigation personnalisés par parcelle
- Quantités optimales et timing
- Comparaisons d'économies

### 🤖 **Assistant IA**
- Chatbot conversationnel
- Questions en langage naturel
- Réponses contextualisées sur l'irrigation

### 📊 **Tableau de Bord**
- KPIs de performance
- Graphiques de suivi
- Vue d'ensemble de l'exploitation

### 📈 **Historique & Suivi**
- Historique des irrigations
- Analyses de performance
- Évolution des économies

## 🎨 Personnalisation

### Couleurs AgriBlue
- **Vert Principal** : `#4CAF50`
- **Bleu Principal** : `#2196F3`
- **Vert Clair** : `#81C784`
- **Bleu Clair** : `#64B5F6`

### Configuration Streamlit
Le fichier `.streamlit/config.toml` contient les paramètres de thème et serveur.

## 🔧 Technologies Utilisées

- **Streamlit** 1.28.1 - Framework d'interface
- **Plotly** 5.17.0 - Graphiques interactifs
- **Pandas** 2.1.1 - Manipulation de données
- **Requests** 2.31.0 - Communication API
- **Pillow** 10.0.1 - Traitement d'images

## 🌐 API Integration

L'interface communique avec l'API Gateway sur `http://localhost:8000/api/v1`

### Endpoints utilisés :
- `/health` - État des services
- `/predictions` - Prédictions IA
- `/weather` - Données météo
- `/satellite` - Données satellite
- `/chat` - Assistant IA

## 📊 Fonctionnalités Interactives

### Graphiques Dynamiques
- Graphiques en temps réel avec Plotly
- Interactions utilisateur (zoom, sélection)
- Mise à jour automatique des données

### Navigation Multi-Pages
- Sidebar avec navigation claire
- État des services en temps réel
- Pages contextuelles selon les besoins

### Assistant Conversationnel
- Interface de chat intégrée
- Historique des conversations
- Réponses intelligentes basées sur les données

## 🔒 Sécurité

- Variables d'environnement pour configuration
- Communication sécurisée avec l'API Gateway
- Validation des entrées utilisateur

## 🐛 Dépannage

### L'interface ne se lance pas
1. Vérifier que Python 3.8+ est installé
2. Installer les dépendances : `pip install -r requirements_streamlit.txt`
3. Vérifier que le port 8501 est libre

### Pas de données affichées
1. Vérifier que l'API Gateway est démarré (`docker-compose ps`)
2. Tester l'API : `curl http://localhost:8000/api/v1/health`
3. Vérifier les logs : `docker-compose logs frontend`

### Erreurs de connexion API
1. Vérifier la variable `API_BASE_URL` dans l'environnement
2. S'assurer que tous les microservices sont actifs
3. Vérifier la connectivité réseau Docker

## 📝 Développement

### Ajouter une nouvelle page
1. Créer une fonction `show_nouvelle_page()` dans `streamlit_app.py`
2. Ajouter l'option dans le selectbox de navigation
3. Ajouter le routage dans la fonction `main()`

### Personnaliser le CSS
Modifier la section CSS dans `streamlit_app.py` pour ajuster les styles.

### Ajouter des graphiques
Utiliser Plotly Express ou Plotly Graph Objects pour créer des visualisations interactives.

## 🤝 Contribution

1. Fork le projet
2. Créer une branche pour votre fonctionnalité
3. Développer et tester localement
4. Soumettre une Pull Request

---

**Interface développée avec ❤️ pour AgriBlue WaterFlow**
│   │   ├── Dashboard.jsx
│   │   ├── Chat.jsx
│   │   ├── Map.jsx
│   │   └── Charts.jsx
│   ├── pages/
│   │   ├── Home.jsx
│   │   ├── DataView.jsx
│   │   └── Predictions.jsx
│   └── services/
│       └── api.js
└── tests/
    └── App.test.jsx
```

## TODO
- [ ] Choisir framework (React/Vue/Svelte)
- [ ] Setup Vite + TailwindCSS
- [ ] Créer composant Dashboard
- [ ] Créer composant Chat
- [ ] Intégrer carte interactive
- [ ] Ajouter graphiques visualisation
- [ ] Implémenter authentification
- [ ] Responsive design mobile
