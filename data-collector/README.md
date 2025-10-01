# 📡 Data Collector Microservice

Service de collecte de données agricoles multi-sources.

## Sources de données
- **AppliSat** : Images satellite et indices NDVI
- **OpenWeather** : Météo actuelle et prévisions
- **Crawl4AI** : Réglementations et restrictions d'eau

## Endpoints (à implémenter)
- `POST /collect/satellite` : Collecte données satellite
- `POST /collect/weather` : Collecte données météo
- `POST /collect/regulations` : Collecte réglementations
- `GET /data/latest` : Dernières données collectées

## Configuration
Voir `.env` pour les clés API requises.

## Structure
```
data-collector/
├── Dockerfile
├── requirements.txt
├── app/
│   ├── main.py
│   ├── api/
│   │   └── endpoints.py
│   ├── collectors/
│   │   ├── applisat.py
│   │   ├── openweather.py
│   │   └── crawler.py
│   └── models/
│       └── schemas.py
└── tests/
    └── test_collectors.py
```

## TODO
- [ ] Implémenter collecteur AppliSat
- [ ] Implémenter collecteur OpenWeather
- [ ] Implémenter crawler réglementations
- [ ] Ajouter validation des données
- [ ] Implémenter système de retry
- [ ] Créer tests unitaires
