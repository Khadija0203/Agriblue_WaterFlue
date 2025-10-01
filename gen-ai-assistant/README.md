# 💬 Gen AI Assistant Microservice

Chatbot basé sur Mistral pour recommandations d'irrigation personnalisées.

## Fonctionnalités
- Dialogue naturel avec l'agriculteur
- Recommandations basées sur prédictions LSTM
- Intégration règles réglementaires
- Explications pédagogiques

## Endpoints (à implémenter)
- `POST /chat` : Conversation avec le chatbot
- `POST /recommend` : Génération de recommandations
- `GET /history/{user_id}` : Historique conversations
- `POST /feedback` : Feedback utilisateur

## Configuration Mistral
Nécessite Ollama avec modèle `mistral:7b` installé.

```bash
ollama pull mistral:7b
```

## Structure
```
gen-ai-assistant/
├── Dockerfile
├── requirements.txt
├── app/
│   ├── main.py
│   ├── api/
│   │   └── endpoints.py
│   ├── prompts/
│   │   ├── system_prompt.txt
│   │   └── templates.py
│   └── services/
│       ├── ollama_client.py
│       └── recommendation_engine.py
└── tests/
    └── test_chatbot.py
```

## TODO
- [ ] Configurer client Ollama
- [ ] Créer prompts système
- [ ] Implémenter logique recommandations
- [ ] Ajouter gestion contexte conversation
- [ ] Implémenter RAG (optionnel)
- [ ] Ajouter cache réponses
- [ ] Créer tests e2e
