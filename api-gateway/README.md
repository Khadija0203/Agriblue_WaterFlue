# 🚪 API Gateway Microservice

Point d'entrée unique pour tous les services AgriBlue.

## Responsabilités
- Routage des requêtes vers les microservices appropriés
- Authentification (à implémenter)
- Rate limiting
- Logging centralisé
- Health checks

## Routes (à implémenter)
- `/api/v1/data/*` → data-collector
- `/api/v1/predict/*` → predictive-ai
- `/api/v1/chat/*` → gen-ai-assistant
- `/health` → health checks de tous les services

## Structure
```
api-gateway/
├── Dockerfile
├── requirements.txt
├── app/
│   ├── main.py
│   ├── routes/
│   │   ├── data.py
│   │   ├── predict.py
│   │   ├── chat.py
│   │   └── health.py
│   └── middleware/
│       ├── auth.py
│       ├── rate_limit.py
│       └── logging.py
└── tests/
    └── test_gateway.py
```

## TODO
- [ ] Implémenter routage vers microservices
- [ ] Ajouter authentification JWT
- [ ] Configurer CORS
- [ ] Ajouter rate limiting
- [ ] Implémenter health checks
- [ ] Ajouter logging structuré
- [ ] Créer middleware validation
