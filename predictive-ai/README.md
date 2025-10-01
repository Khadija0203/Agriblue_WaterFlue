# 🧠 Predictive AI Microservice

Service d'IA prédictive utilisant LSTM pour estimer les besoins en eau.

## Modèle
- Architecture : LSTM multi-couches
- Framework : PyTorch / TensorFlow
- Input : Séries temporelles (météo, satellite, historique)
- Output : Prédiction besoins en eau (mm/jour)

## Endpoints (à implémenter)
- `POST /predict` : Prédiction pour une zone donnée
- `POST /train` : Ré-entraînement du modèle
- `GET /model/info` : Informations sur le modèle actuel
- `GET /model/metrics` : Métriques de performance

## Structure
```
predictive-ai/
├── Dockerfile
├── requirements.txt
├── app/
│   ├── main.py
│   ├── api/
│   │   └── endpoints.py
│   ├── models/
│   │   ├── lstm_model.py
│   │   └── lstm_model.pth
│   └── training/
│       ├── train.py
│       ├── preprocess.py
│       └── evaluate.py
├── data/
│   └── .gitkeep
└── tests/
    └── test_model.py
```

## TODO
- [ ] Définir architecture LSTM
- [ ] Préparer pipeline preprocessing
- [ ] Implémenter training loop
- [ ] Créer API prédiction
- [ ] Ajouter métriques de performance (RMSE, MAE)
- [ ] Créer notebooks d'exploration
- [ ] Implémenter sauvegarde/chargement modèle
