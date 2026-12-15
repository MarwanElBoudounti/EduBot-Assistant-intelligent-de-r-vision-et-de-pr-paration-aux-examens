# EduBot

EduBot est l'application web de révision branchée sur le workflow n8n déjà en place. Django gère les comptes, les conversations, la bibliothèque, les exercices et les tableaux de bord. La génération, la recherche documentaire, la revue de qualité et la validation humaine restent dans n8n.

## Rôles

- **Étudiant** : inscription, chatbot, historique personnel, documents indexés, QCM, examens, fiches, exercices, planning, résultats et suivi des validations.
- **Enseignant** : tableau de bord des demandes rattachées à ses matières, documents, aucune approbation locale.
- **Administrateur** : utilisateurs, rôles, matières assignées, documents, paramètres non secrets et statistiques globales. L'administration Django technique passe par un superutilisateur.

Un étudiant ne peut pas ouvrir la conversation ni la demande d'un autre. L'identifiant de session envoyé au workflow est créé par Django.

La validation humaine continue de se faire par Gmail dans n8n. Il n'y a pas de bouton d'approbation dans l'interface.

## Prérequis

- Windows et PowerShell
- Python 3.14 (3.13 convient aussi)
- Docker Desktop, avec `n8n_orchestrator` sur le port 5678 et `qdrant_db` sur le port 6333
- Les 29 PDF déjà indexés dans `datasets/`

## Installation

Dans PowerShell, à la racine du projet :

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe backend\manage.py migrate
.\.venv\Scripts\python.exe backend\manage.py compile_catalogs
.\.venv\Scripts\python.exe backend\manage.py sync_corpus
.\.venv\Scripts\python.exe backend\manage.py createsuperuser
.\.venv\Scripts\python.exe backend\manage.py runserver 127.0.0.1:8000
```

Sur cette machine, le port 8000 est déjà pris par Airbyte. Dans ce cas :

```powershell
.\.venv\Scripts\python.exe backend\manage.py runserver 127.0.0.1:8010
```

`sync_corpus` enregistre uniquement les métadonnées des PDF locaux. Elle ne rappelle pas le webhook d'ingestion et ne réindexe rien.

Le fichier `.env` n'est pas versionné. Les valeurs de `.env.example` sont fictives. `EDUBOT_MOCK_MODE=false` est le mode d'utilisation : Django appelle les webhooks de production. Le mode `true` reste réservé aux tests automatisés. Une erreur Gemini ou n8n n'y ramène jamais l'application. Renseigner `EDUBOT_CHAT_KEY` et `EDUBOT_INGEST_KEY` avec la valeur d'en-tête déjà configurée dans n8n, sous le nom `X-EDUBOT-KEY`. Les deux variables reçoivent la même valeur tant qu'une seule credential d'en-tête existe. Ne pas inventer une nouvelle clé.

Ouvrir http://127.0.0.1:8000/

## Tests

Les tests automatisés utilisent le mode simulation ou un client HTTP fictif. Ils ne contactent pas Gemini et n'envoient pas d'e-mail.

```powershell
.\.venv\Scripts\python.exe backend\manage.py test core accounts chatbot documents learning reviews
```

Un appel réel à n8n ne fait pas partie de cette suite. Le contrat vérifié et les écarts connus sont décrits dans `documentation/API.md` et `documentation/AUDIT.md`.

## Documentation

- `documentation/AUDIT.md` : état du projet et contrats observés
- `documentation/API.md` : webhooks n8n et routes Django
- `documentation/PRODUCTION.md` : mise en production
- `documentation/LIMITATIONS.md` : limites assumées

## Mode simulation

Le sélecteur de scénario n'apparaît que si `EDUBOT_MOCK_MODE=true`. Ces textes sont des placeholders. Ce ne sont ni des réponses Gemini ni des décisions d'enseignants. En mode réel, une indisponibilité, un quota épuisé ou une clé absente s'affichent comme une erreur.

## Langues

Français, anglais et arabe. Le sélecteur enregistre un cookie de langue Django. L'arabe active la direction RTL. Les catalogues couvrent la navigation principale ; le reste des libellés reste en français tant qu'il n'est pas traduit.
