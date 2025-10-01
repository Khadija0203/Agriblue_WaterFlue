# 🎨 Frontend - Interface Utilisateur

Interface web pour la plateforme AgriBlue WaterFlue.

## Technologies suggérées
- React / Vue.js / Svelte
- Vite (build tool)
- TailwindCSS / Material-UI
- Chart.js / Recharts (visualisations)
- Axios (API calls)

## Fonctionnalités
- Dashboard avec données en temps réel
- Visualisation carte (zones agricoles)
- Graphiques météo et prédictions
- Interface de chat avec l'assistant IA
- Historique des recommandations

## Structure
```
frontend/
├── Dockerfile
├── package.json
├── vite.config.js
├── public/
│   └── assets/
├── src/
│   ├── App.jsx
│   ├── main.jsx
│   ├── components/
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
