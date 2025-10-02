# 🔐 Gestion des Fichiers .env

## 📂 Structure des Fichiers .env

```
Agriblue_WaterFlue/
├── .env                          ← Pour DOCKER COMPOSE (production-like)
└── data-collector/
    └── .env                      ← Pour DÉVELOPPEMENT LOCAL
```

---

## 🎯 Rôles et Différences

### 1. `.env` à la RACINE (Docker Compose)

**Emplacement** : `Agriblue_WaterFlue/.env`

**Utilisé par** : Docker Compose (`docker-compose.yml`)

**Variables utilisées** :
- `DB_PASSWORD` → Mot de passe PostgreSQL
- `OPENWEATHER_API_KEY` → Passé au conteneur data-collector
- `SENTINEL_HUB_CLIENT_ID` → Passé au conteneur data-collector
- `SENTINEL_HUB_CLIENT_SECRET` → Passé au conteneur data-collector
- `SENTINEL_HUB_INSTANCE_ID` → Passé au conteneur data-collector
- `OLLAMA_HOST` → Pour le conteneur gen-ai-assistant

**Exemple** :
```bash
# Variables pour docker-compose.yml
DB_PASSWORD=changeme123
OPENWEATHER_API_KEY=YOUR_KEY
SENTINEL_HUB_CLIENT_ID=YOUR_ID
SENTINEL_HUB_CLIENT_SECRET=YOUR_SECRET
SENTINEL_HUB_INSTANCE_ID=YOUR_INSTANCE
```

**Dans docker-compose.yml** :
```yaml
services:
  data-collector:
    environment:
      DATABASE_URL: postgresql+asyncpg://agriblue_user:${DB_PASSWORD}@postgres:5432/agriblue_db
      OPENWEATHER_API_KEY: ${OPENWEATHER_API_KEY}
      SENTINEL_HUB_CLIENT_ID: ${SENTINEL_HUB_CLIENT_ID}
      SENTINEL_HUB_CLIENT_SECRET: ${SENTINEL_HUB_CLIENT_SECRET}
      SENTINEL_HUB_INSTANCE_ID: ${SENTINEL_HUB_INSTANCE_ID}
```

---

### 2. `.env` dans DATA-COLLECTOR (Développement Local)

**Emplacement** : `Agriblue_WaterFlue/data-collector/.env`

**Utilisé par** : Application FastAPI en développement local (`python -m app.main`)

**Variables utilisées** :
- Toutes les variables de configuration de l'app
- `DATABASE_URL` → Connexion PostgreSQL locale (avec `localhost` au lieu de `postgres`)
- Toutes les clés API
- Configuration détaillée (ENVIRONMENT, DEBUG, LOG_LEVEL, etc.)

**Exemple** :
```bash
# Configuration complète pour développement local
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=INFO

DATABASE_URL=postgresql+asyncpg://agriblue_user:changeme123@localhost:5432/agriblue_db

OPENWEATHER_API_KEY=YOUR_KEY
OPENWEATHER_BASE_URL=https://api.openweathermap.org/data/2.5

SENTINEL_HUB_CLIENT_ID=YOUR_ID
SENTINEL_HUB_CLIENT_SECRET=YOUR_SECRET
SENTINEL_HUB_INSTANCE_ID=YOUR_INSTANCE

API_TITLE=AgriBlue WaterFlue - Data Collector
API_VERSION=0.1.0
API_PREFIX=/api/v1
```

**Dans app/config.py** :
```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    openweather_api_key: str
    sentinel_hub_client_id: str
    # ... toutes les autres variables
    
    class Config:
        env_file = ".env"  # ← Lit data-collector/.env
```

---

## 🔄 Comment Synchroniser ?

### Méthode 1 : Manuelle (Recommandée)

Quand vous changez une clé API :

1. **Mettez à jour les DEUX fichiers** :
   ```bash
   # Racine/.env (pour Docker)
   OPENWEATHER_API_KEY=nouvelle_cle
   
   # data-collector/.env (pour local)
   OPENWEATHER_API_KEY=nouvelle_cle
   ```

2. **Redémarrez les services** :
   ```bash
   # Docker
   docker-compose restart data-collector
   
   # Local
   # CTRL+C puis relancer python -m app.main
   ```

### Méthode 2 : Script de Synchronisation (Futur)

Créer un script pour copier les clés communes :
```bash
#!/bin/bash
# sync-env.sh
# À créer si besoin
```

---

## 🎯 Workflow selon le Mode

### Mode DOCKER (Production-like)

```bash
# 1. Éditer UNIQUEMENT .env à la racine
nano .env

# 2. Relancer Docker Compose
docker-compose down
docker-compose up -d postgres data-collector

# 3. Tester
curl http://localhost:8001/health
```

**Dans ce mode** :
- ✅ Utilise `.env` racine
- ❌ N'utilise PAS `data-collector/.env`
- 🔧 DATABASE_URL pointe vers `postgres:5432` (nom du service Docker)

---

### Mode LOCAL (Développement)

```bash
# 1. Éditer UNIQUEMENT data-collector/.env
cd data-collector
nano .env

# 2. S'assurer que PostgreSQL tourne (Docker ou local)
docker-compose up -d postgres  # OU PostgreSQL local

# 3. Lancer l'app en local
python -m app.main

# 4. Tester
curl http://localhost:8000/health
```

**Dans ce mode** :
- ❌ N'utilise PAS `.env` racine
- ✅ Utilise `data-collector/.env`
- 🔧 DATABASE_URL pointe vers `localhost:5432` (PostgreSQL local/Docker)

---

## ⚠️ DIFFÉRENCES CLÉS

| Variable | `.env` Racine | `data-collector/.env` |
|----------|---------------|------------------------|
| **DATABASE_URL** | ❌ Pas défini (construit dans docker-compose) | ✅ `postgresql+asyncpg://...@**localhost**:5432/...` |
| **Hostname DB** | `postgres` (service Docker) | `localhost` (hôte local) |
| **API Keys** | ✅ Valeurs réelles | ✅ Valeurs réelles (identiques) |
| **Config détaillée** | ❌ Non (juste les vars Docker) | ✅ Oui (toutes les variables) |

---

## 🚀 Commandes Rapides

### Vérifier les Variables Docker
```bash
docker-compose config | grep -A 5 environment
```

### Vérifier les Variables Locales
```bash
cd data-collector
cat .env | grep API_KEY
```

### Tester la Connexion DB depuis Docker
```bash
docker-compose exec data-collector python -c "from app.config import settings; print(settings.database_url)"
```

### Tester la Connexion DB en Local
```bash
cd data-collector
python -c "from app.config import settings; print(settings.database_url)"
```

---

## 📋 Checklist de Configuration

Avant de lancer :

**Pour Docker** :
- [ ] `.env` racine existe
- [ ] `DB_PASSWORD` défini
- [ ] `OPENWEATHER_API_KEY` défini avec vraie clé
- [ ] `SENTINEL_HUB_CLIENT_ID` défini
- [ ] `SENTINEL_HUB_CLIENT_SECRET` défini
- [ ] `SENTINEL_HUB_INSTANCE_ID` défini

**Pour Local** :
- [ ] `data-collector/.env` existe
- [ ] `DATABASE_URL` pointe vers `localhost:5432`
- [ ] Toutes les API Keys définies
- [ ] `ENVIRONMENT=development`
- [ ] `DEBUG=true`

---

## 💡 Bonnes Pratiques

1. **Ne JAMAIS commiter les vraies clés API** 
   - Utiliser `.gitignore` pour exclure `.env`
   - Commiter uniquement `.env.example`

2. **Documenter les variables** 
   - Ajouter des commentaires dans `.env.example`
   - Expliquer où obtenir chaque clé

3. **Synchroniser manuellement** 
   - Après chaque changement de clé
   - Avant de partager avec l'équipe

4. **Tester après chaque changement** 
   - `docker-compose up` après modif `.env` racine
   - Relancer `python -m app.main` après modif `data-collector/.env`

---

## 🔒 Sécurité

- ✅ Les deux `.env` sont dans `.gitignore`
- ✅ Les vraies clés ne sont JAMAIS commitées
- ✅ Les `.env.example` montrent la structure sans vraies valeurs
- ⚠️ En production, utiliser des secrets managers (Azure Key Vault, AWS Secrets Manager)

---

## 🆘 Dépannage

### Erreur : "OPENWEATHER_API_KEY not configured"

**Cause** : Clé manquante

**Solution** :
```bash
# Docker : Vérifier .env racine
cat .env | grep OPENWEATHER

# Local : Vérifier data-collector/.env
cat data-collector/.env | grep OPENWEATHER

# Redémarrer après correction
docker-compose restart data-collector  # Docker
# OU CTRL+C + relancer python -m app.main  # Local
```

### Erreur : "Database connection failed"

**Cause** : DATABASE_URL incorrect

**Solution** :
```bash
# Docker : Doit pointer vers "postgres:5432"
# → Défini automatiquement dans docker-compose.yml

# Local : Doit pointer vers "localhost:5432"
# → Vérifier data-collector/.env
grep DATABASE_URL data-collector/.env
# Doit contenir: postgresql+asyncpg://...@localhost:5432/...
```

---

## 📝 Résumé

**Pour DOCKER** : Éditez `.env` à la racine → `docker-compose restart`

**Pour LOCAL** : Éditez `data-collector/.env` → Relancez Python

**Les deux doivent avoir les mêmes clés API !** 🔑
