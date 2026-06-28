<p align="center">
  <img src="https://img.shields.io/badge/Nuxt_3-00DC82?style=for-the-badge&logo=nuxt.js&logoColor=white" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/PostgreSQL_16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" />
  <img src="https://img.shields.io/badge/Redis_7-DC382D?style=for-the-badge&logo=redis&logoColor=white" />
  <img src="https://img.shields.io/badge/MinIO-C72E49?style=for-the-badge&logo=minio&logoColor=white" />
  <img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white" />
  <img src="https://img.shields.io/badge/Traefik_v2-24A1C1?style=for-the-badge&logo=traefikproxy&logoColor=white" />
</p>

<h1 align="center">NotaBene — Cahier de laboratoire numérique</h1>

<p align="center">
  <strong>Une plateforme auto-hébergée et respectueuse de la vie privée pour les équipes de recherche scientifique.</strong><br/>
  Gérez vos expériences, stocks, protocoles et animaux de laboratoire — en temps réel, sur votre propre infrastructure.
</p>

<p align="center">
  <a href="README.md">English</a> &nbsp;|&nbsp;
  <a href="README.fr.md">Français</a> &nbsp;|&nbsp;
  <a href="README.es.md">Español</a>
</p>

---

## Qu'est-ce que NotaBene ?

Les laboratoires de recherche génèrent des quantités considérables de données — journaux d'expériences, stocks de réactifs, dossiers d'animaux, versions de protocoles, observations d'équipe. Aujourd'hui, la majeure partie de ces informations vit dans des cahiers papier, des tableurs dispersés ou des services cloud grand public qui n'ont jamais été conçus pour la rigueur scientifique ni pour la protection des données.

**NotaBene** est conçu pour changer cela. C'est un cahier de laboratoire numérique spécialement développé pour les équipes de recherche universitaires et institutionnelles, offrant aux chercheurs un espace unique et structuré pour enregistrer tout ce qui se passe dans le laboratoire — de la première hypothèse au résultat final — tout en conservant toutes les données sur une infrastructure qu'ils possèdent et contrôlent.

### Pour qui est-il conçu ?

NotaBene est destiné aux **équipes de recherche en laboratoire humide** des universités et instituts de recherche, notamment ceux opérant sous les réglementations européennes de protection des données (RGPD). Il a été initialement conçu à l'Université de Liège (Belgique) et façonné autour des réalités quotidiennes de la recherche biomédicale et en sciences de la vie.

### Principes fondamentaux

- **Souveraineté des données** — Chaque octet réside sur votre propre serveur. Aucun cloud tiers, aucun abonnement SaaS, aucune donnée ne quitte votre institution.
- **Conformité RGPD par conception** — L'architecture auto-hébergée élimine le besoin d'accords de traitement des données avec des prestataires externes.
- **Collaboration en temps réel** — Plusieurs chercheurs peuvent travailler simultanément dans la même expérience, les modifications apparaissant en direct chez tous les clients connectés.
- **Rigueur scientifique** — Les instantanés immuables de protocoles, les pistes d'audit complètes et la saisie de données structurée imposent de bonnes pratiques de documentation.
- **Contrôle d'accès centré sur l'équipe** — Les permissions sont accordées au niveau du module par membre de l'équipe, de sorte que chacun ne voit que ce dont il a besoin.

---

## Fonctionnalités

### Expériences

L'expérience est l'unité centrale de NotaBene. Chaque expérience suit un cycle de vie structuré avec suivi de statut (`brouillon → actif → terminé → archivé`) et peut être regroupée sous des projets.

- Gestion complète du cycle de vie des expériences avec titre, type, objectif et statut
- Étapes de protocole avec cases à cocher collaboratives en temps réel — n'importe quel membre de l'équipe peut cocher une étape et tout le monde le voit instantanément
- Notes collaboratives en trois catégories : **observation**, **résultat** et **incident** — avec saisie vocale via l'API Web Speech
- Pièces jointes pour les PDFs, images et données brutes — stockées dans MinIO avec validation du type et une limite de 50 Mo
- Import de protocoles PDF avec extraction automatique des champs
- Suivi des anticorps et réactifs par expérience
- Gestion des figures pour images de microscopie et graphiques de données
- Organisation par tags et recherche plein texte
- Protocoles liés avec instantanés immuables au moment de la liaison
- Export en PDF, Word et Excel

### Gestion des stocks

- Réactifs et consommables suivis avec numéro de lot, fournisseur, référence et conditions de stockage
- Alertes automatiques de stock faible lorsque la quantité est inférieure ou égale au seuil configuré
- Alertes de péremption imminente pour les articles expirant dans les 14 jours
- Workflow de commande : `en attente → commandé → reçu` — la réception d'une commande met automatiquement à jour les quantités en stock correspondantes
- Suivi des lots par produit

### Animalerie

- Fiches animaux de laboratoire : espèce, génotype, identifiant de cage, sexe, date de naissance et d'entrée
- Cycle de vie de statut : `vivant`, `euthanasié`, `mort naturelle`, `transféré`
- Alertes automatiques pour les animaux en sevrage depuis plus de 21 jours
- Liens directs depuis les fiches animaux vers les expériences concernées

### Bibliothèque de protocoles

- Bibliothèque centralisée de protocoles réutilisables avec catégories et tags
- Archivage et duplication de protocoles sans perte d'historique
- Liaison de protocoles aux expériences — un instantané du protocole est sauvegardé au moment de la liaison
- Import et export JSON pour le partage entre équipes
- Compteur d'utilisation par protocole

### Collaboration d'équipe

- Créer une équipe et inviter des membres via un code d'invitation unique à 6 caractères
- Permissions par module par membre : expériences, stocks, animaux, protocoles et alertes peuvent chacun être accordés ou restreints indépendamment
- Mises à jour en temps réel : toute modification effectuée par un utilisateur se propage instantanément à tous les membres de l'équipe connectés via WebSocket
- Navigation et consultation des cahiers d'expériences des membres de l'équipe

### Alertes

- Alertes générées automatiquement par des tâches de fond : stock faible, articles périmés, commandes en attente, sevrages d'animaux en retard
- Alertes manuelles avec trois niveaux de gravité : `info`, `avertissement`, `critique`
- Filtrage par catégorie et workflow de résolution
- Compteur de badge en temps réel dans la barre de navigation, mis à jour sans rechargement de page
- Déduplication des alertes via une clé unique (`team_id + catégorie + source_entity_id`)

### Tableau de bord

- Quatre indicateurs clés : expériences actives, articles en stock faible, animaux vivants, alertes en attente
- Graphique de distribution des expériences par statut
- Chronologie d'activité des 30 derniers jours
- Tableau des expériences récentes avec liens directs

### Administration

- Gestion des utilisateurs et des équipes à l'échelle de la plateforme
- Annonces système visibles par tous les utilisateurs
- Journal d'audit complet des actions administratives
- Tableau de bord de santé système (connectivité base de données, Redis, MinIO)
- Commande d'initialisation pour créer le premier compte administrateur

---

## Architecture

```
                         INTERNET
                             │
                      ┌──────▼──────┐
                      │   Traefik   │  Proxy inverse + terminaison TLS
                      │   v2.11     │  HTTPS automatique (Let's Encrypt)
                      └──────┬──────┘
                             │
               ┌─────────────┼─────────────┐
               │             │             │
        ┌──────▼──────┐ ┌────▼─────┐ ┌────▼──────┐
        │  Frontend   │ │ Backend  │ │   MinIO   │
        │  Nuxt 3     │ │ FastAPI  │ │  Console  │
        │  SSR :3000  │ │  :8000   │ │   :9001   │
        └─────────────┘ └────┬─────┘ └───────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
       ┌──────▼──────┐ ┌─────▼─────┐ ┌────▼──────┐
       │ PostgreSQL  │ │   Redis   │ │   MinIO   │
       │     16      │ │     7     │ │  Stockage │
       │   :5432     │ │   :6379   │ │   :9000   │
       └─────────────┘ └───────────┘ └───────────┘
          Base de        Pub/Sub +     Stockage
          données        broker WS     fichiers
```

**Isolation réseau en production :** Traefik, le frontend et le backend se trouvent sur le réseau `web` orienté vers le public. La base de données, Redis et MinIO se trouvent exclusivement sur un réseau `internal` — ils ne sont jamais directement accessibles depuis internet.

---

## Stack technologique

| Couche | Technologie | Rôle |
|---|---|---|
| Framework frontend | Nuxt 3 (Vue 3, SSR) | Rendu côté serveur, routage basé sur les fichiers |
| Gestion d'état | Pinia | Un store par module, réactif entre les composants |
| Framework backend | FastAPI 0.115 | Python asynchrone, docs OpenAPI auto-générées |
| ORM | SQLAlchemy 2.0 (async) | Accès base de données typé avec asyncpg |
| Base de données | PostgreSQL 16 | Intégrité relationnelle, JSONB, clés UUID |
| Temps réel | WebSocket + Redis pub/sub | Diffusion multi-serveur, collaboration en direct |
| Stockage fichiers | MinIO | Compatible S3, entièrement auto-hébergé |
| Authentification | JWT (HS256) + bcrypt | Tokens d'accès courts, refresh tokens rotatifs |
| Tâches de fond | APScheduler | Moteur d'alertes toutes les 6 heures |
| Migrations | Alembic | Évolution du schéma versionnée |
| Proxy inverse | Traefik v2.11 | TLS automatique, découverte de services Docker |
| Conteneurisation | Docker + Docker Compose | Déploiement en une seule commande |
| Internationalisation | @nuxtjs/i18n | Français, Anglais, Espagnol (1 204 clés par langue) |
| Journalisation | structlog | Logs JSON structurés en production |
| Suivi d'erreurs | Sentry SDK (optionnel) | Monitoring des exceptions |

---

## Frontend

Le frontend est une application **Nuxt 3** utilisant le rendu côté serveur (SSR) avec Vue 3 Composition API dans tout le projet. Il communique avec le backend exclusivement via un composable `$api` typé qui injecte le token JWT d'accès et gère le rafraîchissement automatique du token sur les réponses 401.

### Structure des répertoires

```
frontend/
├── pages/                     # Routage basé sur les fichiers (convention Nuxt)
│   ├── index.vue              # Tableau de bord
│   ├── auth.vue               # Connexion / inscription
│   ├── experiments/
│   │   ├── index.vue          # Liste des expériences
│   │   └── [id].vue           # Détail d'expérience (vue collaborative)
│   ├── inventory.vue
│   ├── animals.vue
│   ├── protocols.vue
│   ├── alerts.vue
│   ├── team.vue
│   ├── settings.vue
│   └── admin/                 # Pages réservées aux administrateurs
├── components/
│   ├── ui/                    # Primitives génériques réutilisables
│   ├── layout/                # AppHeader, AppSidebar, shells de mise en page
│   └── modules/               # Composants spécifiques à chaque fonctionnalité
│       ├── experiments/       # Cartes de notes, liste d'étapes, panel fichiers
│       ├── inventory/         # Cartes réactifs, formulaires commandes
│       ├── animals/           # Tableau animaux, badges statut, vue animalerie
│       ├── protocols/         # Liste protocoles, éditeur d'étapes, import/export
│       ├── alerts/            # Liste alertes, badges gravité, modal résolution
│       └── team/              # Liste membres, éditeur permissions, flux invitation
├── stores/                    # Stores Pinia — un par domaine
│   ├── auth.ts                # Session, utilisateur, logique de rafraîchissement
│   ├── experiments.ts
│   ├── inventory.ts
│   ├── animals.ts
│   ├── protocols.ts
│   ├── alerts.ts
│   ├── team.ts
│   ├── dashboard.ts
│   └── admin.ts
├── composables/
│   ├── useAuth.ts             # État auth, helpers connexion/déconnexion
│   ├── useWebSocket.ts        # Client WebSocket au niveau de l'expérience
│   ├── useWsBase.ts           # Cycle de vie de connexion WS partagé
│   ├── useToast.ts            # Système de notifications global
│   ├── useConfirm.ts          # Composable de dialogue de confirmation
│   └── useI18nDate.ts         # Formatage de dates selon la locale
├── locales/
│   ├── en.json                # 1 204 clés de traduction
│   ├── fr.json
│   └── es.json
├── types/
│   └── index.ts               # Définitions d'interfaces TypeScript (560 lignes)
└── nuxt.config.ts
```

### Gestion d'état

Chaque module applicatif dispose d'un store Pinia dédié. Les stores sont responsables de tous les appels API, des mutations d'état locales et du cache. Les composants n'appellent jamais l'API directement — ils dispatchent des actions vers le store approprié, ce qui centralise la surface API et facilite les tests.

Le store `auth` gère le cycle de vie des tokens : il stocke le token d'accès en mémoire (jamais dans `localStorage`) et le refresh token dans `localStorage` sous la clé `nb_rt`. Sur toute réponse 401 de l'API, l'instance `$api` appelle automatiquement l'endpoint de rafraîchissement, effectue la rotation du token et retente la requête originale de manière transparente.

### Collaboration en temps réel

Les connexions WebSocket sont établies par expérience lorsqu'un utilisateur ouvre la vue détaillée (`/experiments/[id]`). Le composable `useWebSocket` gère le cycle de vie de la connexion, la logique de reconnexion et la distribution des messages. Les événements entrants (note ajoutée, étape cochée, fichier uploadé) sont routés vers le store Pinia correspondant pour mettre à jour l'état local sans rechargement complet de la page.

### Internationalisation

L'application supporte le **français**, l'**anglais** et l'**espagnol** avec 1 204 clés de traduction par langue. La locale par défaut est le français (`fr`). La préférence de langue est persistée par compte utilisateur et appliquée après l'hydratation pour éviter les décalages SSR/client. Les chemins d'URL ne sont pas préfixés par le code de locale (`strategy: 'no_prefix'`), ce qui assure une expérience fluide quelle que soit la langue.

---

## Backend

Le backend est une application **FastAPI** fonctionnant sur Uvicorn (ASGI). Toutes les I/O base de données sont entièrement asynchrones via SQLAlchemy 2.0 avec le driver `asyncpg`, permettant au serveur de gérer de nombreuses connexions simultanées sans threads.

### Structure des répertoires

```
backend/
├── app/
│   ├── main.py                # Fabrique FastAPI, enregistrement des routeurs, hooks lifespan
│   ├── api/                   # Gestionnaires de routes HTTP
│   │   ├── auth.py            # /api/auth — connexion, inscription, refresh, déconnexion
│   │   ├── teams.py           # /api/teams — CRUD équipes, membres, codes d'invitation
│   │   ├── experiments.py     # /api/experiments — cycle de vie complet des expériences
│   │   ├── projects.py        # /api/projects — regroupement d'expériences
│   │   ├── inventory.py       # /api/inventory — réactifs, lots, commandes
│   │   ├── animals.py         # /api/animals — animalerie et fiches animaux
│   │   ├── protocols.py       # /api/protocols — bibliothèque de protocoles
│   │   ├── alerts.py          # /api/alerts — gestion des alertes
│   │   ├── dashboard.py       # /api/dashboard — agrégations KPI
│   │   ├── files.py           # /api/files — upload, téléchargement, suppression
│   │   ├── admin.py           # /api/admin — gestion utilisateurs/équipes, audit, système
│   │   └── ws.py              # /api/ws/experiments/{id} — endpoint WebSocket
│   ├── models/                # Définitions des modèles ORM SQLAlchemy
│   ├── schemas/               # Schémas Pydantic de validation requête/réponse
│   ├── services/              # Logique métier (classes de service sans état)
│   │   ├── minio_service.py   # Upload, téléchargement, génération d'URLs présignées
│   │   ├── ws_manager.py      # Registre de connexions WS + bridge Redis pub/sub
│   │   ├── alert_engine.py    # Tâche APScheduler — s'exécute toutes les 6 heures
│   │   ├── export_service.py  # PDF (WeasyPrint), Word (python-docx), Excel
│   │   ├── bootstrap.py       # Création du compte administrateur initial
│   │   └── cache_service.py   # Helpers Redis get/set/delete
│   ├── repositories/          # Couche d'accès aux données
│   └── core/
│       ├── config.py          # Pydantic Settings — toutes les variables d'env typées
│       ├── database.py        # Moteur async, fabrique de session, dépendance
│       ├── security.py        # Création/vérification JWT, hachage bcrypt
│       ├── deps.py            # Injection de dépendances FastAPI
│       └── exceptions.py      # Classes d'exceptions HTTP personnalisées
├── alembic/                   # Scripts de migration base de données
├── tests/                     # Suite de tests pytest + pytest-asyncio
└── requirements.txt
```

### Architecture en couches

Le backend suit un pattern en couches strict :

```
Requête HTTP
    │
    ▼
Couche API (app/api/)              — Gestionnaires de routes, parsing, formatage réponses
    │
    ▼
Couche Service (app/services/)     — Logique métier, préoccupations transversales
    │
    ▼
Couche Repository (app/repos/)     — Toutes les requêtes BDD, abstraites derrière des méthodes typées
    │
    ▼
SQLAlchemy + asyncpg
    │
    ▼
PostgreSQL 16
```

### Flux d'authentification

1. **Inscription / Connexion** — Le client envoie les identifiants en POST à `/api/auth/login`. Le mot de passe est vérifié contre le hash bcrypt. En cas de succès, le serveur génère une paire de tokens : un token d'accès de 60 minutes (JWT HS256) et un refresh token de 7 jours, tous deux contenant un `jti` unique. Le refresh token est persisté dans la table `refresh_tokens`.

2. **Requêtes authentifiées** — Le client envoie le token d'accès dans l'en-tête `Authorization: Bearer`. La dépendance `get_current_user` (injectée dans chaque route protégée) décode et vérifie la signature et l'expiration du token.

3. **Rotation des tokens** — Lorsque le token d'accès expire, le client envoie le refresh token en POST à `/api/auth/refresh`. Le serveur valide la signature, vérifie la table `refresh_tokens` (s'assurant qu'il n'a pas été révoqué), et retourne une nouvelle paire de tokens. Les refresh tokens expirés pour cet utilisateur sont purgés à chaque appel de rafraîchissement.

4. **Authentification WebSocket** — L'endpoint WS `/api/ws/experiments/{id}` accepte le token d'accès en paramètre de requête (`?token=...`). Le serveur le décode et le vérifie avant d'upgrader la connexion.

### Architecture temps réel

Le service `WebSocketManager` maintient un registre en mémoire des connexions actives, indexées par ID d'expérience. Lorsqu'un utilisateur effectue une modification (ajout de note, cochage d'étape, upload de fichier), le gestionnaire de route publie un message JSON sur un canal Redis (`experiment:{id}`). Le `WebSocketManager` souscrit à ce canal et diffuse le message à tous les clients connectés pour cette expérience.

### Moteur d'alertes

Le `AlertEngine` est une tâche APScheduler qui s'exécute toutes les 6 heures. Il analyse toutes les équipes et génère des alertes pour :

- Les articles en stock dont `quantité ≤ seuil_alerte`
- Les articles expirant dans les 14 jours
- Les commandes en statut `en attente` depuis plus de 7 jours
- Les animaux en sevrage depuis plus de 21 jours

Chaque alerte possède une `alert_key` unique composée de `team_id + catégorie + source_entity_id`, ce qui empêche la création d'alertes en double lors des exécutions successives.

---

## Base de données

PostgreSQL 16 avec clés primaires UUID (`gen_random_uuid()`), colonnes JSONB pour les données structurées flexibles, et colonnes `ARRAY` pour les tags. Toutes les migrations sont gérées par Alembic.

| Table | Description |
|---|---|
| `users` | Comptes utilisateurs : email, nom, rôle (`user` / `admin`), labo, préférence de langue |
| `teams` | Équipes de recherche avec code d'invitation unique à 6 caractères |
| `team_members` | Table de jonction entre utilisateurs et équipes ; colonne JSONB `permissions` pour l'accès par module |
| `projects` | Regroupements d'expériences (nom, description, couleur) |
| `experiments` | Entité centrale : titre, type, objectif, statut, tags (ARRAY), anticorps (JSONB) |
| `exp_steps` | Éléments de liste d'étapes avec `completed_by` et `completed_at` |
| `exp_notes` | Notes collaboratives avec type (`observation`, `résultat`, `incident`) |
| `exp_files` | Métadonnées de fichiers (clé MinIO, nom, type MIME, taille) |
| `protocols` | Bibliothèque de protocoles : titre, catégorie, tags, étapes (JSONB), compteur d'utilisation |
| `inventory` | Réactifs et consommables avec stock, seuil, expiration, lot, fournisseur |
| `inventory_batch` | Enregistrements de suivi de lots par article d'inventaire |
| `orders` | Commandes liées aux articles d'inventaire avec workflow de statut |
| `animals` | Fiches animaux : espèce, génotype, cage, sexe, dates naissance/entrée/mort, statut |
| `alerts` | Alertes système et manuelles avec `alert_key` pour la déduplication |
| `admin_audit_log` | Journal append-only de toutes les actions administratives |
| `system_announcements` | Messages à l'échelle de la plateforme postés par les administrateurs |
| `refresh_tokens` | Store des refresh tokens JWT : `jti`, `user_id`, `expires_at` |

---

## Infrastructure et déploiement

### Environnement de développement

```bash
# Démarrer la stack de développement
make dev

# Consulter les logs agrégés
make logs

# Appliquer une nouvelle migration
make migrate

# Ouvrir un shell dans le container backend
make shell-backend

# Ouvrir une session psql
make shell-db
```

### Environnement de production

La stack de production introduit une séparation réseau stricte :

- **Réseau `web`** — Traefik, frontend Nuxt et backend FastAPI. Seuls ces services sont accessibles depuis internet.
- **Réseau `internal`** — PostgreSQL, Redis et MinIO. Isolés d'internet ; seul le backend peut les atteindre.

```bash
# Configuration initiale
cp .env.example .env
# Remplir APP_DOMAIN, API_DOMAIN, ADMIN_PANEL_DOMAIN,
# ACME_EMAIL, SECRET_KEY, identifiants BDD

docker network create traefik_net

make prod
make migrate
make create-admin EMAIL=admin@votreinstitution.edu
```

### Référence des commandes Makefile

| Commande | Description |
|---|---|
| `make dev` | Démarrer tous les services en mode développement |
| `make prod` | Démarrer tous les services en mode production |
| `make rebuild` | Reconstruire les images et redémarrer |
| `make migrate` | Appliquer toutes les migrations Alembic en attente |
| `make logs` | Suivre les logs de tous les containers |
| `make test` | Exécuter la suite de tests backend complète |
| `make backup` | Dump PostgreSQL vers `backups/notabene_YYYYMMDD_HHMMSS.sql` |
| `make create-admin EMAIL=x` | Initialiser le premier administrateur de la plateforme |
| `make down` | Arrêter tous les services |
| `make down-volumes` | Arrêter tous les services et supprimer les volumes persistants |

---

## Sécurité

| Préoccupation | Approche |
|---|---|
| Stockage des mots de passe | bcrypt avec salage 12 tours — texte clair jamais persisté |
| Tokens d'accès | JWT HS256, TTL 60 minutes, `jti` unique par token |
| Refresh tokens | TTL 7 jours, stockés en BDD, invalidés à la rotation |
| Isolation des données | Toutes les requêtes sont scopées par `team_id` ; contraintes de clés étrangères |
| Upload de fichiers | Liste blanche extension + type MIME, limite stricte de 50 Mo |
| Sécurité du transport | HTTPS imposé via Traefik + Let's Encrypt en production |
| CORS | Restreint aux `APP_DOMAIN` et `ADMIN_PANEL_DOMAIN` configurés |
| Limitation de débit | Appliquée à tous les endpoints `/api/auth` via slowapi |
| Isolation réseau | BDD, Redis et MinIO sur réseau interne inaccessible depuis internet |
| Infrastructure | Aucun service cloud externe — toutes les données restent sur votre serveur |

---

## Configuration

Copiez `.env.example` vers `.env` et renseignez les variables suivantes :

```bash
# ── Domaines ────────────────────────────────────────────────────────────────
APP_DOMAIN=app.votredomaine.com
API_DOMAIN=api.votredomaine.com
ADMIN_PANEL_DOMAIN=admin.votredomaine.com

# ── TLS ─────────────────────────────────────────────────────────────────────
ACME_EMAIL=ssl@votredomaine.com

# ── Sécurité ─────────────────────────────────────────────────────────────────
SECRET_KEY=votre-clé-secrète-256-bits

# ── Base de données ──────────────────────────────────────────────────────────
POSTGRES_USER=notabene
POSTGRES_PASSWORD=mot-de-passe-fort
POSTGRES_DB=notabene_db

# ── Redis ─────────────────────────────────────────────────────────────────────
REDIS_URL=redis://redis:6379

# ── MinIO ────────────────────────────────────────────────────────────────────
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=mot-de-passe-minio-fort
MINIO_ENDPOINT=minio:9000

# ── Optionnel : suivi d'erreurs ───────────────────────────────────────────────
SENTRY_DSN=https://...@sentry.io/...
```

---

## Documentation API

Lorsque le backend est en cours d'exécution, la documentation API interactive est disponible sur :

- **Swagger UI :** `https://API_DOMAIN/docs`
- **ReDoc :** `https://API_DOMAIN/redoc`

Le schéma OpenAPI est auto-généré par FastAPI à partir des schémas Pydantic et des définitions de routes.

---

## Sauvegarde et restauration

```bash
# Créer une sauvegarde horodatée (stockée dans ./backups/)
make backup

# Restaurer depuis un fichier de sauvegarde
cat backups/notabene_20260628_120000.sql | docker exec -i notabene_postgres psql -U notabene -d notabene_db
```

Les sauvegardes de plus de 7 jours sont automatiquement supprimées par la commande `make backup`.

---

## Contribution

Tous les changements passent par des branches de fonctionnalités et des pull requests. Les commits directs sur `main` ne sont pas autorisés.

```bash
# Créer une branche de fonctionnalité
git checkout -b feature/nom-de-votre-fonctionnalite

# Committer en suivant les Conventional Commits
git commit -m "feat: ajouter l'export en masse vers Excel"

# Pousser et ouvrir une pull request
git push origin feature/nom-de-votre-fonctionnalite
```

Préfixes de messages de commit : `feat:`, `fix:`, `refactor:`, `docs:`, `test:`, `chore:`.

---

## Licence

Ce projet est un logiciel propriétaire. Tous droits réservés.

---

## Développeur

NotaBene a été conçu et développé par **Adrián Vázquez** — architecte de systèmes IA et ingénieur full-stack spécialisé dans les plateformes web de production, les systèmes intégrant l'IA et les infrastructures backend scalables.

Ce projet représente la refonte complète d'un prototype Firebase HTML de 7 300 lignes en une plateforme maintenable et prête pour la production — typée de bout en bout, conteneurisée, et conçue pour fonctionner pendant des années sur une infrastructure institutionnelle sans modification.

<br/>

<p align="center">
  <a href="https://www.vazquezdev.pro">
    <img src="https://img.shields.io/badge/vazquezdev.pro-%20-000000?style=for-the-badge&logo=google-chrome&logoColor=white" />
  </a>
</p>

<p align="center">
  Disponible pour des projets freelance, du conseil technique et de l'architecture de systèmes IA.<br/>
  <a href="https://www.vazquezdev.pro"><strong>www.vazquezdev.pro</strong></a>
</p>

---

<p align="center">
  <strong>NotaBene</strong> — Vos données de laboratoire, votre serveur, votre contrôle.
</p>
