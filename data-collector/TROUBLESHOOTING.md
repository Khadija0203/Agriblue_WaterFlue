# Troubleshooting - Problèmes Résolus

## ❌ Erreur: `ModuleNotFoundError: No module named 'app'`

### Symptômes
```
ModuleNotFoundError: No module named 'app'
```

### Causes Possibles

1. **PYTHONPATH manquant dans le Dockerfile**
2. **Volume mount incorrect dans docker-compose.yml**

### Solution Appliquée

#### 1. Ajout du PYTHONPATH dans le Dockerfile

```dockerfile
# Variables d'environnement
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/app  # <-- AJOUTÉ
```

#### 2. Correction du volume mount

**Avant (incorrect):**
```yaml
volumes:
  - ./data-collector/app:/app  # ❌ Monte app/ directement dans /app
```

**Après (correct):**
```yaml
volumes:
  - ./data-collector/app:/app/app  # ✅ Monte app/ dans /app/app
```

### Commandes de Vérification

```bash
# Vérifier PYTHONPATH
docker exec agriblue-data-collector env | grep PYTHONPATH

# Vérifier la structure des fichiers
docker exec agriblue-data-collector sh -c "ls -la /app/"

# Doit afficher:
# drwxrwxrwx 1 root root 4096 ... app/
# et non directement __init__.py, main.py, etc.
```

### Comment Appliquer les Corrections

```bash
# 1. Arrêter les conteneurs
docker-compose down

# 2. Reconstruire l'image sans cache
docker-compose build --no-cache data-collector

# 3. Relancer
docker-compose up -d postgres data-collector

# 4. Vérifier les logs
docker-compose logs --tail=50 data-collector
```

---

## ❌ Erreur: Conflit de dépendances httpx

### Symptômes
```
ERROR: Cannot install httpx==0.25.1 because pytest-httpx==0.30.0 requires httpx>=0.27.0
```

### Solution
Mise à jour de `requirements.txt`:

```txt
httpx==0.27.0  # Au lieu de 0.25.1
```

---

## ❌ Erreur: asyncpg compilation sur Windows Python 3.13

### Symptômes
```
error: Microsoft Visual C++ 14.0 or greater is required
```

### Solution
Utiliser Docker avec Python 3.11 au lieu de Python 3.13 local:

```dockerfile
FROM python:3.11-slim  # Python 3.11 dans Docker
```

---

## ❌ Erreur: `target gen-ai-assistant: failed to solve: failed to read dockerfile`

### Symptômes
Docker Compose tente de construire tous les services mais certains n'ont pas de Dockerfile.

### Solution
Lancer uniquement les services actifs:

```bash
# Au lieu de:
docker-compose up -d  # ❌ Tente de construire tous les services

# Utilisez:
docker-compose up -d postgres data-collector  # ✅ Services spécifiques
```

---

## ✅ Vérifications Post-Correction

### 1. Health Check

```bash
curl http://localhost:8001/health
```

**Résultat attendu:**
```json
{
  "status": "healthy",
  "service": "data-collector",
  "version": "0.1.0",
  "apis_configured": {...}
}
```

### 2. Logs Sans Erreur

```bash
docker-compose logs --tail=20 data-collector
```

**Doit afficher:**
```
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 3. Base de Données Connectée

```bash
docker-compose exec postgres psql -U agriblue_user -d agriblue_db -c "\dt"
```

**Doit lister les 6 tables:**
- locations
- weather_data
- soil_data
- soil_moisture_data
- regulation_data
- collected_data

---

## 🔧 Commandes Utiles de Diagnostic

```bash
# Vérifier l'état des conteneurs
docker-compose ps

# Logs en temps réel
docker-compose logs -f data-collector

# Entrer dans le conteneur
docker exec -it agriblue-data-collector sh

# Tester les imports Python dans le conteneur
docker exec agriblue-data-collector python -c "import app.main"

# Vérifier les variables d'environnement
docker-compose exec data-collector env

# Redémarrer un service spécifique
docker-compose restart data-collector

# Reconstruire complètement
docker-compose down
docker-compose build --no-cache
docker-compose up -d postgres data-collector
```

---

## 📚 Fichiers Modifiés

1. **data-collector/Dockerfile** - Ajout de `PYTHONPATH=/app`
2. **docker-compose.yml** - Correction du volume mount `/app/app`
3. **data-collector/requirements.txt** - Mise à jour httpx vers 0.27.0

---

## 🎯 État Final Fonctionnel

✅ PostgreSQL démarré et healthy  
✅ data-collector démarré sans erreur  
✅ API accessible sur http://localhost:8001  
✅ Health check retourne "healthy"  
✅ Base de données initialisée avec le schéma  
✅ Prêt pour les tests du pipeline complet  
