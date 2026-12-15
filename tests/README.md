# Tests

La suite automatisée est dans les applications Django :

```powershell
.\.venv\Scripts\python.exe backend\manage.py test core accounts chatbot documents learning reviews
```

Elle couvre l'authentification, les permissions, l'isolation des conversations, le client n8n (réponse, refus, attente, 503, quota, délai, JSON invalide, absence de nouvel essai), le nettoyage Markdown, les PDF et le schéma des QCM. Aucun test de cette suite n'appelle Gemini ni Gmail.
