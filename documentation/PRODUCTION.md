# Passage en production

1. Remplacer les clés d'en-tête n8n qui ont pu apparaître dans des captures, puis mettre les nouvelles valeurs uniquement dans l'environnement du serveur.
2. Générer un `DJANGO_SECRET_KEY` long et aléatoire.
3. Poser `DJANGO_DEBUG=false`, `EDUBOT_MOCK_MODE=false` et `DJANGO_ALLOWED_HOSTS` sur le domaine réel.
4. Utiliser PostgreSQL :

```text
DATABASE_URL=postgresql://utilisateur:mot-de-passe@hôte:5432/edubot
```

5. Servir Django derrière HTTPS. Activer `DJANGO_SECURE_SSL=true` seulement quand le proxy TLS est en place. Régler `DJANGO_HSTS_SECONDS` après vérification.
6. Installer les dépendances dans un virtualenv, appliquer `migrate`, puis `collectstatic`.
7. Lancer l'application avec un serveur WSGI, par exemple Gunicorn sur Linux. WhiteNoise sert les fichiers statiques collectés. Gunicorn n'est pas requis pour le développement Windows.
8. Ne pas exposer les ports n8n et Qdrant sur Internet. Django doit les joindre par le réseau interne.
9. Désactiver ou restreindre Simple Memory dans n8n avant d'ouvrir le service aux étudiants. Django masque les brouillons, mais la mémoire du workflow peut encore les restituer.
10. Conserver Google Sheets comme journal du workflow. Django est la base applicative : comptes, conversations, notes pédagogiques et métadonnées documentaires.
11. Ne pas réindexer les 29 PDF déjà présents. Utiliser l'ingestion seulement pour un nouveau document.
12. Vérifier les sauvegardes de PostgreSQL et l'accès d'administration Django, réservé aux comptes personnel.

Les erreurs internes de n8n et de Gemini ne sont pas affichées aux étudiants. Les journaux Django enregistrent la méthode et le code HTTP, pas le message ni la clé.
