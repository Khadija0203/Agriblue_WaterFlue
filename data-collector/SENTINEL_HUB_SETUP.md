# Configuration Sentinel Hub pour l'humidité du sol

## 🛰️ Copernicus Sentinel Hub - API d'accès aux données Sentinel-1

Le collecteur d'humidité du sol utilise l'**API réelle de Copernicus Data Space Ecosystem** via Sentinel Hub pour récupérer les données radar SAR de Sentinel-1.

### Pourquoi Sentinel-1 ?

- **Radar SAR (Synthetic Aperture Radar)** : Fonctionne jour et nuit, indépendamment de la couverture nuageuse
- **Polarisations VV et VH** : Sensibles à l'humidité du sol et à la végétation
- **Résolution 10m** : Précision suffisante pour les parcelles agricoles
- **Fréquence de passage** : 6-12 jours selon la localisation
- **Pénétration du sol** : 5-10 cm de profondeur

---

## 📝 Étape 1 : Créer un compte Copernicus Data Space

1. Aller sur **https://dataspace.copernicus.eu/**
2. Cliquer sur **"Register"** (en haut à droite)
3. Remplir le formulaire d'inscription avec :
   - Email professionnel ou personnel
   - Nom, prénom
   - Organisation (optionnel)
   - Pays
4. Valider votre email
5. Se connecter à votre compte

---

## 🔑 Étape 2 : Créer une configuration OAuth2

1. Une fois connecté, aller dans **"User Settings"** (icône profil)
2. Sélectionner **"OAuth clients"** dans le menu
3. Cliquer sur **"Create New"**
4. Remplir les informations :
   - **Name** : `AgriBlue-WaterFlue-DataCollector`
   - **Description** : `Data collector for soil moisture monitoring`
   - **Redirect URIs** : Laisser vide (on utilise client credentials)
   - **Client Type** : Sélectionner **"Confidential"**
   - **Grant Types** : Cocher **"Client Credentials"**
5. Cliquer sur **"Create"**

Vous obtiendrez :
- ✅ **Client ID** (ex: `abc123-def456-ghi789`)
- ✅ **Client Secret** (ex: `xyz987-uvw654-rst321`)

⚠️ **IMPORTANT** : Copier immédiatement le `Client Secret`, il ne sera plus affiché !

---

## 🎯 Étape 3 : Obtenir l'Instance ID (Sentinel Hub)

1. Aller sur **https://shapps.dataspace.copernicus.eu/dashboard/**
2. Se connecter avec vos credentials Copernicus
3. Dans le tableau de bord, cliquer sur **"Configuration Utility"**
4. Créer une nouvelle configuration :
   - **Name** : `AgriBlue-Poitiers-MVP`
   - **Description** : `Sentinel-1 soil moisture for Poitiers pilot zone`
5. Une fois créée, noter l'**Instance ID** (format: `aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee`)

---

## ⚙️ Étape 4 : Configurer le fichier `.env`

Dans votre projet, créer/modifier le fichier `.env` à la racine de `data-collector/` :

```bash
# Copernicus Sentinel Hub (pour humidité du sol)
SENTINEL_HUB_CLIENT_ID=votre_client_id_ici
SENTINEL_HUB_CLIENT_SECRET=votre_client_secret_ici
SENTINEL_HUB_INSTANCE_ID=votre_instance_id_ici
```

**Exemple complet :**
```bash
SENTINEL_HUB_CLIENT_ID=abc123-def456-ghi789
SENTINEL_HUB_CLIENT_SECRET=xyz987-uvw654-rst321
SENTINEL_HUB_INSTANCE_ID=12345678-1234-1234-1234-123456789abc
```

---

## 🔬 Comment ça fonctionne ?

### Authentification OAuth2

Le collecteur utilise le flux **"Client Credentials"** :

1. Envoi de `client_id` + `client_secret` à l'endpoint OAuth2
2. Réception d'un **access token** valide 60 minutes
3. Le token est automatiquement mis en cache et renouvelé

```python
POST https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token
Content-Type: application/x-www-form-urlencoded

grant_type=client_credentials
&client_id=<votre_client_id>
&client_secret=<votre_client_secret>
```

### Récupération des données Sentinel-1

Le collecteur utilise l'**API Process** de Sentinel Hub :

1. Définit une **bounding box** autour des coordonnées (~1km)
2. Demande les données **Sentinel-1 GRD** (Ground Range Detected)
3. Spécifie :
   - **Période** : Derniers 10 jours
   - **Polarisations** : VV + VH (Dual Pol)
   - **Orbit** : DESCENDING (meilleure qualité)
   - **Mode** : IW (Interferometric Wide Swath)
4. Exécute un **evalscript** JavaScript pour extraire les valeurs VV et VH en dB
5. Calcule l'humidité du sol selon un modèle empirique

### Calcul de l'humidité

```
VV polarization : Sensible à la rugosité de surface et l'humidité du sol
VH polarization : Sensible à la végétation

Humidité (%) = f(VV_dB, VH_dB)
- VV entre -25 dB (sec) et -5 dB (humide)
- Ratio VV/VH pour compenser l'effet végétation
```

**Niveaux de stress hydrique :**
- `≥ 60%` : Aucun stress (`none`)
- `40-59%` : Stress faible (`low`)
- `20-39%` : Stress modéré (`moderate`)
- `< 20%` : Stress élevé (`high`)

---

## 🧪 Tester la configuration

1. Installer les dépendances :
```bash
cd data-collector
pip install -r requirements.txt
```

2. Lancer le serveur :
```bash
python -m app.main
```

3. Vérifier le health check :
```bash
curl http://localhost:8000/health
```

Résultat attendu :
```json
{
  "status": "healthy",
  "apis_configured": {
    "openweather": true,
    "sentinel_hub": true  ← Doit être true
  }
}
```

4. Tester l'endpoint Poitiers :
```bash
curl http://localhost:8000/api/v1/soil/poitiers/moisture
```

Résultat attendu :
```json
{
  "latitude": 46.5802,
  "longitude": 0.3404,
  "location_name": "Poitiers",
  "current_reading": {
    "depth_cm": 10,
    "moisture_percent": 45.3,
    "stress_level": "low",
    "timestamp": "2025-10-01T14:30:00"
  },
  "statistics": {
    "vv_backscatter_db": -12.5,
    "vh_backscatter_db": -18.2,
    "vv_vh_ratio": 0.69,
    "satellite": "Sentinel-1",
    "orbit_direction": "DESCENDING"
  },
  "irrigation_recommendation": "Surveiller l'évolution",
  "irrigation_priority": "low"
}
```

---

## 📚 Ressources utiles

- **Copernicus Data Space** : https://dataspace.copernicus.eu/
- **Sentinel Hub API Documentation** : https://documentation.dataspace.copernicus.eu/APIs/SentinelHub.html
- **Sentinel-1 User Guide** : https://sentinels.copernicus.eu/web/sentinel/user-guides/sentinel-1-sar
- **OAuth2 Authentication** : https://documentation.dataspace.copernicus.eu/APIs/Token.html
- **Forum Support** : https://forum.dataspace.copernicus.eu/

---

## ⚠️ Limites et quotas

### Plan Gratuit (Free Tier)
- **30,000 Processing Units / mois**
- 1 Processing Unit ≈ 1 requête pour 1km²
- Suffisant pour Poitiers (~100 requêtes/jour max)

### Fréquence de passage Sentinel-1
- Europe : 6 jours en moyenne
- Les données ne sont PAS en temps réel
- Dernière acquisition disponible : ±5 jours

### Couverture nuageuse
- ✅ Sentinel-1 (radar) : Indépendant des nuages !
- ❌ Sentinel-2 (optique) : Affecté par les nuages

---

## 🐛 Troubleshooting

### Erreur `401 Unauthorized`
→ Vérifier que `CLIENT_ID` et `CLIENT_SECRET` sont corrects

### Erreur `403 Forbidden`
→ Vérifier que l'OAuth client a bien le grant type "Client Credentials"

### Erreur `404 Not Found`
→ Vérifier que l'`INSTANCE_ID` existe dans votre dashboard Sentinel Hub

### Pas de données disponibles
→ Sentinel-1 passe tous les 6-12 jours. Essayer avec `date_from = -20 jours`

### Quota dépassé
→ Vérifier votre usage sur https://shapps.dataspace.copernicus.eu/dashboard/

---

## 🔐 Sécurité

⚠️ **NE JAMAIS committer les credentials dans Git !**

Le fichier `.env` est déjà dans `.gitignore`.

En production :
- Utiliser des variables d'environnement
- Stocker les secrets dans Azure Key Vault ou équivalent
- Activer la rotation automatique des credentials
- Monitorer l'utilisation des quotas

---

**Prêt à collecter des données réelles d'humidité du sol ! 🌱💧**
