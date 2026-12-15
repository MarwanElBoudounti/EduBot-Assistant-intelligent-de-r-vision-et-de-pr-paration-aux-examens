# Audit initial — EduBot

Date de l'audit : 1er décembre 2026. Aucun conteneur n'a été modifié, aucun PDF n'a été réindexé, et aucun secret n'est reproduit ici.

## Arborescence trouvée

Le dossier ne contenait pas encore d'application Django ni de dépôt Git.

- `backend/`, `documentation/`, `tests/`, `workflows/` : dossiers vides.
- `datasets/` : 12 dossiers de matières et 29 fichiers PDF.
- Aucun environnement virtuel.
- Aucun export JSON du workflow dans `workflows/`.

Le workflow actif a été lu dans le conteneur `n8n_orchestrator` uniquement pour en extraire la structure. Le fichier exporté a été supprimé du conteneur. Il n'est pas versionné, parce qu'un export complet contient des credentials.

## Outils

| Outil | Version |
| --- | --- |
| Python par défaut | 3.14.0 |
| Autres Python | 3.13 et 3.11 |
| pip | 25.3, puis 26.3 dans `.venv` |
| Git | 2.56.1 |
| Node.js | 24.16.0 |
| npm | 11.13.0 |
| Docker | 29.1.3 |
| n8n | 2.19.4 |
| Django retenu | 5.2.19 (LTS, compatible Python 3.14 depuis 5.2.8) |

L'environnement virtuel du projet est `.venv`, créé avec Python 3.14.

## Conteneurs observés

- `n8n_orchestrator` : port 5678, en fonctionnement.
- `qdrant_db` : port 6333, en fonctionnement.
- Un conteneur Airbyte était aussi démarré. Il ne fait pas partie d'EduBot et n'a pas été utilisé.

## Qdrant

Collection `edubot_courses` :

- statut `green` ;
- 5592 points ;
- vecteurs de dimension 768, distance cosinus ;
- `indexed_vectors_count` à 0, cohérent avec le seuil d'index HNSW à 10000. La collection n'a pas été modifiée.

Chaque point contient `content` et `metadata`. Les métadonnées observées sont `source`, `subject`, `document_id`, `blobType`, `pdf` et `loc`.

Le SHA-256 de `datasets/01_Python/Python.pdf` est identique au `document_id` indexé pour ce fichier : `bf06ae5898b61bbf01074ce2365f5105c9fa0f571a4b40ade693d21cb2bcc020`. La commande `sync_corpus` réutilise cette empreinte comme identifiant. Elle n'appelle pas n8n.

Le libellé Qdrant `subject` peut différer du nom de dossier. Exemple observé : dossier `01_Python`, métadonnée `Python`. Django conserve le nom de dossier réel et n'invente pas de titre.

## Contrats n8n vérifiés

Les trois webhooks EduBot sont actifs et protégés par l'authentification d'en-tête n8n. Sans clé, l'appel de statut observé répond HTTP 403 avec le message générique d'autorisation, sans détail interne. Le nom d'en-tête retenu pour Django est `X-EDUBOT-KEY`, conformément au cahier des charges. La valeur reste dans `.env`.

### Chat — POST `/webhook/edubot/chat`

Corps utilisé par le workflow :

- `message`
- `session_id`
- `request_human_review`

Une réponse directe disponible est renvoyée en HTTP 200 et reprend l'objet final, y compris `draft_answer`. Django supprime `draft_answer` avant tout stockage et toute réponse au navigateur.

Une réponse en attente est aussi renvoyée en **HTTP 200**, pas en 202, avec `answer: null` et `status: pending_review`. Django traite quand même un éventuel HTTP 202 comme une attente.

Le seuil de revue est 80. La revue est exigée si le score est invalide, sous le seuil, si la réponse n'est pas ancrée, ou si l'étudiant la demande.

### Statut — GET `/webhook/edubot/status`

Paramètres de requête : `request_id` et `session_id`.

Comportements confirmés dans le code du workflow :

- paramètre manquant : HTTP 400 ;
- demande absente ou session différente : HTTP 404 ;
- sinon HTTP 200.

`answer` et `sources` ne sont remplis que si le statut Sheets est `answered` ou `approved`. Une décision refusée laisse `answer` à null.

### Ingestion — POST `/webhook/edubot/ingest`

Le workflow ne fixe pas `binaryDataKey`. Le nœud Default Data Loader, version 1.1, a pour valeur par défaut le champ binaire `data`. Les métadonnées lues sont :

- `body.source`
- `body.subject`
- `body.document_id`

Django envoie donc un `multipart/form-data` avec le fichier dans `data` et ces trois champs texte. La réponse de succès observée dans le nœud est HTTP 200, `success: true`, `status: indexed`.

Il n'y a pas de nœud de réponse d'erreur dédié sur cette branche. Un échec d'ingestion peut revenir comme une erreur HTTP générique de n8n.

## Limite de la mémoire n8n

Simple Memory est branchée sur l'agent avec la clé `session_id` et une fenêtre de 15 messages. Elle peut conserver une réponse avant la décision humaine. Masquer cette réponse dans Django n'empêche pas le modèle de la restituer plus tard dans la même session n8n. Pour une mise en production, cette mémoire doit être désactivée ou limitée aux seuls contenus déjà approuvés.

## Ce qui n'a pas été fait

- pas de réindexation des 29 PDF ;
- pas de remplacement du workflow ;
- pas d'Ollama de secours ;
- pas d'intégration MCP ;
- pas de bouton d'approbation dans Django.
