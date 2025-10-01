# 🏗️ Architecture AgriBlue WaterFlue

## Vue d'ensemble

AgriBlue WaterFlue est une plateforme microservices pour l'irrigation intelligente basée sur l'IA.

## Diagramme d'architecture

```
┌─────────────┐
│   Frontend  │ (Port 3000)
│   (React)   │
└──────┬──────┘
       │
       ▼
┌─────────────────┐
│  API Gateway    │ (Port 8000)
│   (FastAPI)     │
└────────┬────────┘
         │
    ┌────┴────┬─────────────┬──────────────┐
    ▼         ▼             ▼              ▼
┌────────┐ ┌─────────┐ ┌──────────┐ ┌──────────┐
│  Data  │ │Predictive│ │  Gen AI  │ │PostgreSQL│
│Collector│ │   AI    │ │Assistant │ │          │
│(8001)  │ │ (8002)  │ │  (8003)  │ │  (5432)  │
└────┬───┘ └────┬────┘ └────┬─────┘ └─────┬────┘
     │          │           │             │
     └──────────┴───────────┴─────────────┘
              (Accès base de données)
```

## Flux de données

### 1. Collecte de données
```
AppliSat API ──┐
OpenWeather ───┼──> Data Collector ──> PostgreSQL
Crawl4AI ──────┘
```

### 2. Prédiction
```
PostgreSQL ──> Predictive AI (LSTM) ──> Prédictions ──> PostgreSQL
```

### 3. Recommandations
```
User Input ──> Gen AI Assistant ──┐
                                   ├──> Mistral ──> Recommandations
Prédictions ──────────────────────┘
```

## Technologies

| Composant | Technologie | Raison du choix |
|-----------|-------------|-----------------|
| API Gateway | FastAPI | Performance, async, docs auto |
| Data Collector | FastAPI + httpx | Async HTTP, robuste |
| Predictive AI | PyTorch/TensorFlow | LSTM, flexibilité |
| Gen AI | Mistral + Ollama | LLM local, gratuit |
| Database | PostgreSQL | Relationnel, PostGIS |
| Orchestration | Docker Compose | Simple, efficace |
| Frontend | React/Vue | Moderne, écosystème riche |

## Communication inter-services

- **Protocole** : HTTP REST (JSON)
- **Alternative** : gRPC (pour performance)
- **Network** : Docker bridge network interne
- **Sécurité** : Variables d'environnement, pas d'exposition publique des microservices

## Scalabilité

### Horizontale
- Chaque microservice peut être répliqué
- Load balancer devant l'API Gateway
- PostgreSQL en cluster (Patroni/Replication)

### Verticale
- Ressources ajustables via Docker limits
- GPU pour Predictive AI si nécessaire

## Monitoring & Observabilité

### À implémenter
- Prometheus + Grafana (métriques)
- ELK Stack ou Loki (logs)
- Jaeger/Zipkin (tracing distribué)
- Health checks sur tous les services

## Sécurité

### Mesures actuelles
- Variables d'environnement pour secrets
- Network isolation Docker
- PostgreSQL non exposé publiquement

### À implémenter
- JWT pour authentification
- HTTPS (Let's Encrypt)
- Rate limiting
- Input validation
- RBAC (Role-Based Access Control)

## Déploiement

### Développement
```bash
docker-compose up -d
```

### Production (suggestions)
- Kubernetes (AKS, EKS, GKE)
- Terraform pour IaC
- CI/CD (GitHub Actions, GitLab CI)
- Secrets management (Vault, Azure Key Vault)

## Bonnes pratiques

1. **Un microservice = une responsabilité**
2. **Base de données partagée** (pragmatisme vs pure microservices)
3. **Versioning API** (/api/v1/)
4. **Logs structurés** (JSON)
5. **Retry mechanisms** pour appels externes
6. **Circuit breakers** pour résilience
7. **Tests automatisés** (unit, integration, e2e)

## Évolutions futures

- [ ] Migration vers Kubernetes
- [ ] Ajout cache Redis
- [ ] Message queue (RabbitMQ/Kafka) pour événements
- [ ] API GraphQL en complément REST
- [ ] Mobile app (React Native)
- [ ] Multi-tenancy
