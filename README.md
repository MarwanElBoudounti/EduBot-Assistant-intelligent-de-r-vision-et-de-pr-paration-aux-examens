<div align="center">

# EduBot

### Assistant intelligent de révision et de préparation aux examens

**Apprendre · Réviser · S’entraîner · Vérifier**

Une plateforme pédagogique qui associe intelligence artificielle générative, recherche documentaire RAG, automatisation des processus et supervision humaine.

![Python](https://img.shields.io/badge/Python-3.13%20%2F%203.14-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-Web%20Application-092E20?style=for-the-badge&logo=django&logoColor=white)
![n8n](https://img.shields.io/badge/n8n-Workflow-EA4B71?style=for-the-badge&logo=n8n&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Containers-2496ED?style=for-the-badge&logo=docker&logoColor=white)

![Gemini](https://img.shields.io/badge/Gemini-Generative%20AI-4285F4?style=flat-square&logo=googlegemini&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-Embeddings-24292F?style=flat-square)
![Qdrant](https://img.shields.io/badge/Qdrant-Vector%20Search-DC244C?style=flat-square)
![RAG](https://img.shields.io/badge/RAG-Retrieval%20Augmented%20Generation-635BFF?style=flat-square)
![HITL](https://img.shields.io/badge/HITL-Human%20in%20the%20Loop-00897B?style=flat-square)

**Projet académique — El Boudounti Marwan & Bata Ayoub**

[Présentation](#présentation) · [Architecture](#architecture) · [Automatisations](#automatisations-n8n) · [Installation](#installation) · [Tests](#tests-et-résultats) · [Documentation](#documentation)

</div>

---

> **État du projet :** prototype intégré et testé en environnement local. La disponibilité du modèle Gemini de remplacement et la reproduction indépendante sur une nouvelle machine restent à confirmer. Les chiffres documentaires ci-dessous correspondent au corpus de développement, pas à des résultats de performance.

## Présentation

Les étudiants doivent souvent consulter plusieurs supports de cours, rechercher manuellement des informations, préparer des exercices et attendre une correction. Les assistants généralistes, quant à eux, ne connaissent pas nécessairement les documents pédagogiques utilisés dans leur formation.

**EduBot** propose un espace de travail unifié pour faciliter cette démarche. L'application web Django gère les utilisateurs, les conversations, les documents, les activités pédagogiques et les tableaux de bord. Les traitements d'intelligence artificielle et les automatisations sont orchestrés par n8n.

L'approche repose sur quatre piliers complémentaires :

| Pilier | Contribution |
| :--- | :--- |
| **Développement Full-Stack** | Une interface pédagogique interactive et une logique métier centralisée avec Django. |
| **Intelligence artificielle générative** | Des explications, QCM, examens blancs et supports de révision produits avec Gemini. |
| **Ingénierie des données & RAG** | Une recherche sémantique dans les cours indexés avec Ollama et Qdrant. |
| **Automatisation & HITL** | Un contrôle qualité, une journalisation et une validation humaine facultative avec n8n. |

## Chiffres clés

<div align="center">

| Documents PDF | Matières | Vecteurs indexés | Dimensions | Fragments recherchés |
| :---: | :---: | :---: | :---: | :---: |
| **29** | **12** | **5 592** | **768** | **5 maximum** |

</div>

Corpus initial : collection Qdrant `edubot_courses`, modèle d'embedding `nomic-embed-text` exécuté avec Ollama.

## Fonctionnalités

| Module | Description |
| :--- | :--- |
| Assistant IA | Questions en langage naturel, réponses pédagogiques et historique des conversations. |
| QCM et quiz | Génération de questionnaires selon la matière, la difficulté et le nombre de questions. |
| Examens blancs | Entraînement à la préparation des examens. |
| Fiches de révision | Synthèses, définitions et notions essentielles. |
| Exercices | Aide à la résolution et explications. |
| Planning | Organisation des sessions de révision. |
| Bibliothèque | Consultation des documents et de leurs métadonnées. |
| Résultats | Suivi de l'activité et des performances pédagogiques. |
| Validation humaine | Consultation du statut des demandes de vérification. |
| Administration | Gestion des comptes, rôles, matières, documents et paramètres non secrets. |

### Gestion des rôles

| Étudiant | Enseignant | Administrateur |
| :--- | :--- | :--- |
| Chatbot et historique personnel | Tableau de bord des demandes de ses matières | Gestion des utilisateurs et des rôles |
| Quiz, examens, fiches et exercices | Consultation des documents | Attribution des matières |
| Planning et résultats | Suivi des demandes | Statistiques globales |
| Suivi de ses validations | Validation par Gmail uniquement | Paramètres non secrets |

Un étudiant ne peut pas accéder aux conversations ou demandes d'un autre étudiant selon le contrat applicatif décrit dans le projet. Django crée l'identifiant de session transmis au workflow. L'administration technique Django utilise un superutilisateur.

**La décision pédagogique est prise via Gmail dans n8n : aucun bouton d'approbation locale n'est prévu dans l'interface Django.**

## Architecture

```mermaid
flowchart LR
    U[Étudiant] <-->|Interface web| D[Django]
    D <-->|HTTP / JSON| N[n8n]
    subgraph LOCAL[Services locaux]
        O[Ollama - embeddings]
        Q[(Qdrant)]
        O --> Q
    end
    subgraph CLOUD[Services Google]
        G[Gemini API]
        S[(Google Sheets)]
        M[Gmail]
    end
    N <--> O
    N <--> Q
    N <--> G
    N <--> S
    N <--> M
    M <--> H[Enseignant]
    P[Documents PDF] -->|Ingestion| N
```

Schéma des relations fonctionnelles : les sous-nodes et les connexions exactes sont définis dans le workflow n8n.

### Stack technique

| Technologie | Responsabilité |
| :--- | :--- |
| Python / Django | Authentification, données métier, vues, templates et appels HTTP vers n8n. |
| HTML / CSS / JavaScript | Interfaces web, interactions et traitement des données. |
| n8n | Orchestration, conditions, webhooks et intégration des services. |
| Google Gemini | Génération pédagogique et évaluation automatique. |
| Ollama | Exécution locale du modèle `nomic-embed-text`. |
| Qdrant | Stockage des vecteurs, textes et métadonnées ; recherche sémantique. |
| Docker Desktop | Exécution des services n8n et Qdrant. |
| Google Sheets | Journalisation des demandes et des décisions. |
| Gmail | Transmission des demandes et collecte des décisions humaines. |

### Environnement d'exécution

| Service | Adresse de développement | Emplacement |
| :--- | :--- | :--- |
| Django | `http://127.0.0.1:8010` | Windows |
| n8n | `http://localhost:5678` | Conteneur `n8n_orchestrator` |
| Qdrant | `http://localhost:6333` | Conteneur `qdrant_db` |
| Ollama | `http://localhost:11434` | Windows |
| Ollama vu depuis Docker | `http://host.docker.internal:11434` | Réseau Docker Desktop |
| Gemini, Sheets, Gmail | API Google | Services distants |

Le projet est hybride : les embeddings et la recherche documentaire sont locaux ; les traitements Gemini et les intégrations Google nécessitent une connexion Internet.

## Base de connaissances RAG

**RAG — Retrieval-Augmented Generation** : avant de produire une réponse, le système récupère des passages documentaires et les fournit au modèle de langage.

```mermaid
flowchart LR
    A[Question] --> B[Embedding Ollama]
    B --> C[(Qdrant)]
    C --> D[Top 5 fragments]
    D --> E[Contexte RAG]
    A --> E
    E --> F[Gemini]
    F --> G[Réponse et sources]
```

La recherche vectorielle exploite la proximité sémantique entre la question et les fragments de cours. Les documents ne servent pas à réentraîner Gemini : ils enrichissent son contexte lors de la génération.

Le corpus d'origine couvre Python, mathématiques, statistiques, Data Science, Machine Learning, Deep Learning, NLP, IA générative, Data Engineering, SQL, RAG/MCP/agents et examens/TD/TP. La présence de cours sur MCP ne signifie pas que le protocole MCP est intégré au système.

## Automatisations n8n

Le workflow contient trois points d'entrée indépendants. Ils partagent les ressources Qdrant ou Google Sheets selon leur responsabilité.

### 01 — Ingestion documentaire

**Objectif :** alimenter la base de connaissances avec les documents autorisés.

```mermaid
flowchart LR
    W[Webhook RAG] --> Q[Qdrant Vector Store - Insert Documents]
    L[Default Data Loader] -.-> Q
    O[Embeddings Ollama] -.-> Q
    Q --> R[Respond to Webhook1]
    Q --> DB[(edubot_courses)]
```

Le Data Loader extrait et découpe le texte ; Ollama calcule les embeddings ; Qdrant conserve les fragments, vecteurs et métadonnées (`source`, `subject`, `document_id`). Cette branche est déclenchée lors d'une demande d'ingestion, pas à chaque question.

### 02 — Génération, qualité et validation humaine

**Objectif :** transformer une demande étudiante en contenu pédagogique, contrôlé et traçable.

```mermaid
flowchart TD
    W[Webhook Chat] --> Q[Qdrant - Get Many]
    O[Embeddings Ollama] -.-> Q
    Q --> P[Prepare RAG Context]
    P --> A[AI Agent - Gemini]
    A -->|Succès| E[Extract RAG Sources]
    A -->|Erreur| X[Respond AI Error - 503]
    E --> V[AI Quality Reviewer]
    V --> F[Finalize Response]
    F --> S[Google Sheets - journal initial]
    S --> R[Restore Response]
    R --> I{Human Review Required}
    I -->|Non| D[Respond to Webhook]
    I -->|Oui| H[Respond Pending Review - 202]
    H --> M[Gmail - Send and Wait]
    M --> Z[Google Sheets - Save Decision]
```

| Node | Rôle |
| :--- | :--- |
| Webhook | Réception de la question, de la session et du choix de validation. |
| Qdrant Vector Store1 | Recherche des cinq fragments les plus proches ; métadonnées incluses. |
| Prepare RAG Context | Regroupement des résultats et suppression des doublons de sources. |
| AI Agent | Génération avec Gemini, Simple Memory et Calculator. |
| Respond AI Error | Retour d'indisponibilité en cas d'erreur de génération prise en charge. |
| Extract RAG Sources | Extraction de la réponse et des sources ; détection de certaines sorties invalides. |
| AI Quality Reviewer | Évaluation de la réponse par Gemini. |
| Structured Output Parser | Structuration de l'évaluation en JSON ; correction de format si configurée. |
| Finalize Response | Centralisation des données et choix des statuts. |
| Google Sheets | Enregistrement de la demande et de l'évaluation. |
| Restore Response | Restauration des données après la journalisation. |
| Human Review Required | Orientation vers la réponse directe ou la branche humaine. |
| Gmail / Save Decision | Collecte de la décision puis mise à jour de la même ligne. |

Les nodes JavaScript réalisent des opérations déterministes (agrégation, vérification, manipulation JSON, conditions) sans solliciter inutilement un LLM. Le node `Save Decision` termine la branche humaine pour éviter les boucles de validation.

### 03 — Consultation du statut

**Objectif :** récupérer la décision humaine sans relancer la génération.

```mermaid
sequenceDiagram
    participant D as Django
    participant N as Webhook Status
    participant S as Google Sheets
    D->>N: GET status (request_id, session_id)
    N->>S: Recherche de la demande
    S-->>N: Données de suivi
    Note over N: Vérification des identifiants et filtrage
    N-->>D: Statut et réponse autorisée
```

Le suivi permet à Django d'actualiser l'interface et de masquer le brouillon tant que la réponse est en attente ou refusée.

## Contrôle qualité et Human-in-the-Loop

| Critère de l'évaluateur IA | Points |
| :--- | ---: |
| Exactitude scientifique | 30 |
| Pertinence | 20 |
| Justification documentaire | 25 |
| Clarté pédagogique | 15 |
| Complétude | 10 |
| **Total** | **100** |

Le seuil indicatif est fixé à **80/100**. Un score automatique ne constitue pas une preuve d'exactitude. La demande de validation humaine dépend du choix explicite de l'étudiant et de la validité de la génération, et non du score seul.

```mermaid
stateDiagram-v2
    [*] --> Generation
    Generation --> answered: Réponse directe valide
    Generation --> pending_review: Validation demandée
    Generation --> service_unavailable: Génération invalide
    pending_review --> approved: Approbation enseignant
    pending_review --> rejected: Refus enseignant
    answered --> [*]
    approved --> [*]
    rejected --> [*]
    service_unavailable --> [*]
```

En cas d'approbation, le contenu devient accessible à l'étudiant. En cas de refus, la décision est enregistrée mais le brouillon reste masqué. La journalisation privée peut conserver le brouillon pour le suivi autorisé : elle ne doit pas être exposée publiquement.

## Installation

### Prérequis

- Windows et PowerShell.
- Python 3.14 (3.13 convient également selon la documentation du projet).
- Git, Docker Desktop et Ollama.
- Services n8n et Qdrant configurés ; accès autorisés à Gemini, Google Sheets et Gmail.
- Corpus de cours autorisé et index compatible avec le modèle d'embedding.

Les dépendances exactes sont définies dans `requirements.txt`. L'installation Django ci-dessous suppose que les trois webhooks n8n et la collection Qdrant sont déjà configurés, comme dans l'environnement d'origine. Pour une machine neuve, voir aussi la section [Reproduction de l'automatisation](#reproduction-de-lautomatisation).

### 1. Cloner le dépôt

```powershell
git clone https://github.com/MarwanElBoudounti/EduBot-Assistant-intelligent-de-r-vision-et-de-pr-paration-aux-examens.git
cd EduBot-Assistant-intelligent-de-r-vision-et-de-pr-paration-aux-examens
```

Pour un dépôt privé, un accès GitHub autorisé est nécessaire.

### 2. Préparer l'environnement Python

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Avec Python 3.13, remplacer `py -3.14` par `py -3.13`.

### 3. Configurer les variables locales

Créer `.env` à partir du modèle uniquement s'il n'existe pas :

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Renseigner les valeurs réelles localement selon `.env.example`, sans publier le fichier `.env`.

| Variable confirmée | Configuration |
| :--- | :--- |
| `EDUBOT_MOCK_MODE` | `false` en utilisation réelle. |
| `EDUBOT_CHAT_KEY` | Valeur secrète correspondant au Header Auth de n8n. |
| `EDUBOT_INGEST_KEY` | Même valeur tant que les webhooks partagent la même credential Header Auth. |

Le header utilisé est `X-EDUBOT-KEY`. Les noms des autres variables sont à reprendre dans `.env.example` et les settings existants. Sur une nouvelle installation, générer ses propres secrets et les configurer de manière cohérente des deux côtés. Sur une installation existante, ne pas modifier arbitrairement la valeur déjà configurée.

### 4. Initialiser Django

Sur une nouvelle installation, exécuter :

```powershell
.\.venv\Scripts\python.exe backend\manage.py migrate
.\.venv\Scripts\python.exe backend\manage.py compile_catalogs
.\.venv\Scripts\python.exe backend\manage.py sync_corpus
.\.venv\Scripts\python.exe backend\manage.py createsuperuser
```

> `sync_corpus` synchronise uniquement les métadonnées des PDF locaux. Cette commande n'appelle pas le webhook d'ingestion et ne réindexe pas Qdrant. Le superutilisateur sert à l'administration technique.

### 5. Lancer l'application

```powershell
.\.venv\Scripts\python.exe backend\manage.py runserver 127.0.0.1:8010
```

**[Ouvrir EduBot en local](http://127.0.0.1:8010/)**

Le port 8010 a été retenu sur la machine de développement, car Airbyte utilise le port 8000. Si le port 8000 est libre, il est également possible de lancer Django sur `127.0.0.1:8000` et d'ouvrir cette adresse.

Le serveur `runserver` est prévu pour le développement, pas pour un déploiement public.

## Reproduction de l'automatisation

Pour reproduire l'ensemble sur une nouvelle machine, le code Django ne suffit pas : il faut disposer de l'export JSON n8n nettoyé, de la configuration des services Docker, des prompts et d'un corpus autorisé.

1. Installer Docker Desktop et préparer des conteneurs n8n et Qdrant avec des volumes persistants, en reprenant les versions/configurations compatibles avec le workflow.
2. Installer Ollama, puis télécharger le modèle d'embedding :

   ```powershell
   ollama pull nomic-embed-text
   ollama list
   ```

3. Sur une collection neuve, configurer `edubot_courses` avec 768 dimensions et la même métrique de distance que la configuration originale ; ne jamais recréer une collection existante sans sauvegarde et autorisation.
4. Importer l'export n8n réel et assainir les références de credentials. Créer les identifiants propres à la nouvelle installation (Header Auth, Gemini, Ollama, Qdrant, Google Sheets et Gmail).
5. Configurer la feuille privée `EduBot - Monitoring & Human Review`, ses colonnes de suivi et les destinataires autorisés de la validation humaine.
6. Vérifier les paramètres du Data Loader, du Vector Store, les prompts, la mémoire, le parser JSON et les conditions de décision. Utiliser un modèle Gemini texte compatible, disponible pour le compte API.
7. Publier ou activer le workflow selon la version n8n ; configurer les URL de production dans Django.
8. Sur un environnement neuf uniquement, indexer les documents autorisés si la collection est vide. Sur l'environnement existant, réutiliser les 29 PDF déjà indexés sans nouvelle ingestion.
9. Tester les API, le cas normal sans email, puis la validation humaine avec un destinataire consentant.

**À confirmer :** versions exactes des conteneurs, paramètres de découpage, métrique Qdrant, export JSON final, prompts intégraux et modèle Gemini opérationnel. Gemini 2.5 Flash était utilisé lors des tests initiaux ; le remplacement est en cours de vérification. Aucun modèle conversationnel de secours local n'est présenté comme implémenté.

## API et intégration Django ↔ n8n

Base locale : `http://localhost:5678`.

| Méthode | Endpoint de production | Objectif |
| :---: | :--- | :--- |
| `POST` | `/webhook/edubot/chat` | Générer une réponse ou créer une demande de validation. |
| `POST` | `/webhook/edubot/ingest` | Alimenter la base documentaire. |
| `GET` | `/webhook/edubot/status` | Consulter une demande existante. |

Les trois webhooks utilisent l'authentification par header `X-EDUBOT-KEY`. Les URL `/webhook-test/` sont réservées aux essais dans l'éditeur n8n.

### Exemple de demande chat

```json
{
  "message": "Explique-moi les fonctions en Python avec un exemple.",
  "session_id": "session_exemple",
  "request_human_review": false
}
```

Cet exemple est fictif : en utilisation normale, Django crée et gère l'identifiant de session côté serveur.

### Statuts et codes HTTP

| Statut métier | Comportement | HTTP attendu |
| :--- | :--- | :---: |
| `answered` | Réponse directement disponible | 200 |
| `pending_review` | Brouillon masqué ; validation demandée | 202 (chat) |
| `approved` | Réponse approuvée disponible | 200 (status) |
| `rejected` | Décision enregistrée ; réponse masquée | 200 (status) |
| `service_unavailable` | Erreur de génération prise en charge | 503 (chat) |
| Paramètres manquants | Requête de statut invalide | 400 |
| Demande introuvable ou session incorrecte | Accès à la demande non accordé | 404 |

Le contrat détaillé et ses écarts connus sont disponibles dans [API.md](documentation/API.md) et [AUDIT.md](documentation/AUDIT.md). La disponibilité des fournisseurs externes peut affecter le résultat réel.

### Journalisation Google Sheets

Le journal contient 17 champs de suivi :

```text
request_id · session_id · created_at · question · draft_answer
final_answer · quality_score · quality_threshold · is_grounded
rag_used · sources_count · sources · requires_human_review
review_reason · status · human_decision · reviewed_at
```

`request_id` identifie la ligne à mettre à jour après la décision humaine. Les données du journal doivent rester réservées aux personnes autorisées.

## Structure du projet

Arborescence simplifiée des fichiers présents dans le premier commit :

```text
EduBot/
├── backend/
│   ├── accounts/       # Comptes et rôles
│   ├── analytics/      # Tableaux de bord et statistiques
│   ├── chatbot/        # Conversations et API
│   ├── config/         # Configuration Django
│   ├── core/           # Logique transversale
│   ├── documents/      # Bibliothèque et métadonnées
│   ├── learning/       # QCM, examens, exercices, fiches, planning
│   ├── reviews/        # Suivi des validations
│   ├── services/       # Intégration n8n et Markdown
│   ├── locale/         # Catalogues de traduction
│   ├── static/         # CSS, JavaScript et ressources statiques
│   ├── templates/      # Interfaces HTML
│   └── manage.py
├── datasets/           # Corpus (distribution soumise aux droits)
├── documentation/      # Contrats, audit, production, limites
├── scripts/            # Scripts de démarrage
├── tests/              # Documentation des tests
├── .env.example        # Configuration fictive à adapter
├── .gitignore
├── requirements.txt
└── README.md
```

L'export workflow n8n nettoyé et la configuration Docker reproductible doivent être ajoutés au dépôt si leur diffusion est autorisée ; ils ne figuraient pas dans la liste du premier commit communiqué.

## Tests et résultats

### Tests automatisés Django

```powershell
.\.venv\Scripts\python.exe backend\manage.py test core accounts chatbot documents learning reviews
```

Selon la documentation du projet, la suite utilise la simulation ou un client HTTP fictif ; elle ne contacte pas Gemini et n'envoie pas d'email. Un appel réel au workflow n'en fait pas partie.

### Résultats observés lors du développement

| Scénario | Observation |
| :--- | :--- |
| Ingestion documentaire | Corpus de 29 PDF, 12 matières et 5 592 vecteurs. |
| Recherche RAG | Récupération et agrégation de cinq fragments lors des essais. |
| Génération pédagogique | Réponse sur les fonctions Python avec référence documentaire. |
| QCM | Production de contenu structuré au format JSON. |
| Validation humaine | Décisions d'approbation et de refus observées. |
| Consultation du statut | Retours 200, 400 et 404 observés selon les cas testés. |
| Défaillances externes | Erreurs Gemini 429 et 503 observées. |

Les tests ci-dessus décrivent des observations réalisées pendant le développement, et non une nouvelle exécution automatisée ni une garantie de fonctionnement actuel. La transformation finale des QCM approuvés, l'ensemble des scénarios de sécurité, la disponibilité du modèle de remplacement et les tests de charge restent à confirmer par des résultats détaillés.

## Mode réel et mode simulation

| Mode | Comportement |
| :--- | :--- |
| `EDUBOT_MOCK_MODE=false` | Appels aux webhooks de production ; les erreurs réelles restent visibles. |
| `EDUBOT_MOCK_MODE=true` | Scénarios de simulation destinés aux tests ; contenus fictifs. |

Le mode simulation ne constitue pas un fallback de production. Une erreur n8n, un quota épuisé ou une clé absente ne doit jamais faire basculer automatiquement une réponse réelle en réponse fictive.

## Langues et accessibilité

L'application propose le français, l'anglais et l'arabe. Le sélecteur utilise un cookie de langue Django ; l'arabe active la direction RTL. Les catalogues couvrent la navigation principale, tandis que les libellés non encore traduits restent en français.

## Dépannage

| Symptôme | Vérification / action |
| :--- | :--- |
| Port 8000 occupé | Utiliser le port 8010 et ouvrir l'adresse correspondante. |
| Gemini 429 | Vérifier quota et disponibilité du modèle pour le projet API. |
| Gemini 503 | Vérifier l'état du fournisseur et réessayer ultérieurement de manière limitée. |
| `fetch failed` | Vérifier l'accès réseau du conteneur et le credential. |
| Recherche documentaire insuffisante | Contrôler les fragments, métadonnées et paramètres de recherche ; ne pas réindexer automatiquement. |
| Webhook introuvable | Vérifier la publication du workflow et les URL `/webhook/`. |
| Authentification refusée | Vérifier la correspondance du header et des secrets locaux, sans les afficher. |
| JSON invalide | Vérifier le prompt, le parser et le traitement du résultat ; ne pas afficher le JSON brut à l'étudiant. |
| Validation en attente | Vérifier la décision dans Gmail/Sheets et la consultation du statut ; ne pas renvoyer un email sans demande. |

Commandes de diagnostic non destructives :

```powershell
docker ps
ollama list
.\.venv\Scripts\python.exe backend\manage.py check
```

## Sécurité et confidentialité

- Ne jamais versionner `.env`, clés API, tokens OAuth, exports de credentials, bases de données contenant des données personnelles ou volumes Docker.
- Nettoyer l'export JSON n8n, les captures d'écran, le fichier `.env.example`, les documents et les scripts avant tout partage.
- Maintenir le dépôt privé jusqu'à la vérification des secrets et des droits de diffusion des PDF.
- Renouveler les secrets précédemment exposés avant toute publication publique.
- Vérifier la propriété des conversations, des demandes et des questionnaires ; ne pas exposer les brouillons non validés ni les corrections avant soumission.
- Limiter les accès à Google Sheets et Gmail ; prévoir HTTPS, configuration de production et audit des permissions avant un déploiement public.

Le `.gitignore` ne retire pas les fichiers déjà présents dans l'historique Git. L'absence de secrets n'est pas établie par ce README : une revue du dépôt reste nécessaire.

## Limites et perspectives

| Limite identifiée | Piste d'amélioration |
| :--- | :--- |
| Dépendance à Gemini et à ses quotas | Modèle de langage local de secours, à implémenter. |
| Pertinence variable des résultats RAG | Filtrage par matière, reranking et recherche hybride. |
| Évaluation IA parfois trop généreuse | Corpus de tests de référence et évaluation humaine comparative. |
| Mémoire pouvant inclure des brouillons | Limiter la mémoire aux contenus autorisés. |
| Journalisation via Google Sheets | Stockage transactionnel plus robuste à grande échelle. |
| Prototype local | Tests de charge, audit de sécurité et déploiement supervisé. |

## Documentation

| Ressource | Contenu |
| :--- | :--- |
| [API.md](documentation/API.md) | Contrats des webhooks et routes Django. |
| [AUDIT.md](documentation/AUDIT.md) | État du projet et contrats observés. |
| [PRODUCTION.md](documentation/PRODUCTION.md) | Recommandations de mise en production. |
| [LIMITATIONS.md](documentation/LIMITATIONS.md) | Limites assumées du prototype. |
| [tests/README.md](tests/README.md) | Documentation des tests. |

Ressources externes officielles : [Django](https://docs.djangoproject.com/) · [n8n](https://docs.n8n.io/) · [Qdrant](https://qdrant.tech/documentation/) · [Ollama](https://ollama.com/) · [Gemini API](https://ai.google.dev/gemini-api/docs) · [Docker](https://docs.docker.com/).



Projet académique d'intelligence artificielle générative et d'automatisation des processus.

## Licence et droits d'utilisation

Aucune licence de redistribution n'est déclarée dans ce README. La réutilisation du code et la diffusion des documents pédagogiques doivent respecter les droits applicables et les autorisations de leurs titulaires.

---

<div align="center">

**EduBot — De la connaissance documentaire à l'assistance pédagogique intelligente.**

*RAG · Generative AI · Workflow Automation · Human-in-the-Loop*

</div>
