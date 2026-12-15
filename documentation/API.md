# API EduBot

Le navigateur parle uniquement à Django. Django parle à n8n avec `X-EDUBOT-KEY`. Les clés ne sortent pas du backend.

## Webhooks n8n

| Rôle | Méthode | URL locale |
| --- | --- | --- |
| Chat | POST | `http://localhost:5678/webhook/edubot/chat` |
| Ingestion | POST | `http://localhost:5678/webhook/edubot/ingest` |
| Statut | GET | `http://localhost:5678/webhook/edubot/status` |

Les URL de test n8n (`/webhook-test/...`) ne sont pas utilisées par Django. Les variables `N8N_CHAT_URL`, `N8N_INGEST_URL` et `N8N_STATUS_URL` permettent de les changer.

Le chat et le statut utilisent `EDUBOT_CHAT_KEY`. L'ingestion utilise `EDUBOT_INGEST_KEY`. Si les trois webhooks partagent la même valeur d'en-tête, les deux variables reçoivent cette même valeur. Un nom de credential distinct pour le statut n'est pas exposé par le workflow : le statut réutilise donc la clé de chat.

### Chat

```json
{
  "message": "Explique-moi le Machine Learning.",
  "session_id": "identifiant créé par Django",
  "request_human_review": false
}
```

Champs de réponse retenus après nettoyage : `success`, `request_id`, `session_id`, `answer`, `status`, `requires_human_review`, `quality_score`, `quality_threshold`, `is_grounded`, `sources`, `sources_count`, `rag_used`, `message`, `human_decision`, `reviewed_at`.

`draft_answer` est ignoré. `answer` n'est conservé que pour `answered` et `approved`.

Codes gérés : 200, 202, 400, 401, 403, 404, 429, 500, 503. Un POST n'est jamais relancé automatiquement.

### Statut

`GET` avec `request_id` et `session_id`. Django n'accepte ces identifiants que s'ils correspondent à la demande déjà enregistrée pour l'utilisateur connecté.

### Ingestion

`multipart/form-data` :

- `data` : fichier PDF ;
- `source` : nom de fichier ;
- `subject` : nom de la matière Django ;
- `document_id` : SHA-256 du fichier.

## API Django

Authentification par session et jeton CSRF. Toutes les routes exigent un utilisateur connecté.

| Méthode | URL | Rôle |
| --- | --- | --- |
| POST | `/api/chat/conversations/<uuid>/messages/` | Envoie un message. Le `session_id` du navigateur est ignoré. |
| GET | `/api/reviews/<uuid>/status/` | Interroge n8n si la demande est en attente. |

Un étudiant qui vise la conversation ou la demande d'un autre reçoit 404.

Corps d'envoi :

```json
{
  "message": "Question",
  "request_human_review": false,
  "mock_scenario": "answered"
}
```

`mock_scenario` n'est lu que si `EDUBOT_MOCK_MODE=true`. En utilisation normale cette variable vaut `false`. Valeurs de test : `answered`, `pending_review`, `approved`, `rejected`, `service_unavailable`, `quota`, `timeout`, `invalid_json`. Une erreur réelle ne déclenche aucun de ces scénarios.

Le service Python est `backend/services/n8n.py`. `backend/services/n8n_service.py` expose `send_chat_message`, `get_request_status`, `ingest_document` et `check_connection`. `check_connection` interroge la santé de n8n, Qdrant, Ollama et l'authentification du webhook de statut. Il n'appelle ni le chat ni l'ingestion.

La réponse JSON peut contenir `answer_html` et `answer_markdown`. Les deux sont vides tant que le statut n'est pas `answered` ou `approved`. Le HTML est produit côté serveur puis nettoyé.

## Schémas pédagogiques

Un QCM n'est enregistré que si la réponse visible est un JSON de cette forme, avec exactement le nombre de questions demandé et quatre propositions :

```json
{
  "title": "titre",
  "questions": [
    {
      "prompt": "énoncé",
      "choices": ["a", "b", "c", "d"],
      "correct_index": 0,
      "explanation": "justification"
    }
  ]
}
```

Un examen blanc ajoute un entier `points` obligatoire, entre 1 et 20. Le barème est la somme de ces points. Une réponse Markdown libre ne devient jamais un QCM.
