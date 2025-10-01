# 🗄️ Database - PostgreSQL

Configuration et schéma de la base de données PostgreSQL.

## Structure des données

### Tables principales (à créer)

1. **zones** : Zones agricoles
   - id, name, coordinates, area, farmer_id

2. **weather_data** : Données météorologiques
   - id, zone_id, temperature, humidity, precipitation, wind_speed, timestamp

3. **satellite_data** : Données satellite
   - id, zone_id, ndvi, ndwi, image_url, capture_date

4. **regulations** : Réglementations
   - id, zone_id, restriction_level, description, valid_from, valid_to

5. **predictions** : Prédictions IA
   - id, zone_id, predicted_water_need, confidence, prediction_date, model_version

6. **recommendations** : Recommandations générées
   - id, zone_id, prediction_id, recommendation_text, created_at

7. **users** : Utilisateurs (agriculteurs)
   - id, name, email, phone, created_at

## Structure
```
database/
├── init/
│   └── 01-init-schema.sql
├── migrations/
│   └── .gitkeep
└── README.md
```

## Scripts d'initialisation

Les scripts dans `init/` sont exécutés automatiquement au démarrage du conteneur PostgreSQL.

## TODO
- [ ] Créer schéma complet SQL
- [ ] Ajouter indexes pour performance
- [ ] Définir contraintes et relations
- [ ] Créer vues pour requêtes complexes
- [ ] Ajouter scripts de migration
- [ ] Documenter modèle de données (ERD)
