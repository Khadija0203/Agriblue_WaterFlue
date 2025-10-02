# 🌱 AgriBlue WaterFlow - Instructions de Démarrage

## 🚀 Comment lancer l'interface

### Prérequis
- Python 3.8 ou supérieur installé
- Connexion internet pour télécharger les dépendances

### Étapes rapides

1. **Ouvrir PowerShell ou Terminal**

2. **Naviguer vers ce dossier**
   ```bash
   cd "chemin/vers/ce/dossier"
   ```

3. **Installer les dépendances** (première fois seulement)
   ```bash
   pip install streamlit pandas plotly requests pillow python-dotenv
   ```

4. **Lancer l'interface**
   ```bash
   python -m streamlit run streamlit_app.py
   ```

5. **Ouvrir le navigateur**
   - Aller sur : http://localhost:8501
   - L'interface AgriBlue s'affiche automatiquement

## 🎯 Utilisation

1. **Configuration Agriculteur** (en premier)
   - Remplir nom et exploitation
   - Ajouter vos parcelles avec cultures, stades, superficie
   - Sauvegarder

2. **Accueil** 
   - Vue d'ensemble personnalisée
   - Métriques de votre exploitation

3. **Recommandations d'Irrigation**
   - Plans personnalisés pour chaque parcelle
   - Économies calculées

4. **Autres fonctionnalités**
   - Données satellite
   - Météo et prédictions
   - Assistant IA conversationnel
   - Tableaux de bord

## 🛟 En cas de problème

- **Port déjà utilisé** : Ajouter `--server.port 8502`
- **Modules manquants** : Réinstaller avec `pip install -r requirements_streamlit.txt`
- **Python non trouvé** : Vérifier l'installation Python

## 🎨 Interface

- **Couleurs** : Vert et bleu AgriBlue
- **Navigation** : Menu à gauche
- **Responsive** : Fonctionne sur mobile et desktop

---
**Fichier principal : streamlit_app.py**
**Développé pour AgriBlue WaterFlow 🌱**