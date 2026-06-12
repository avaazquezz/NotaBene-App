# NotaBene — AI Development Guide

> **Purpose of this document:** This is the master reference for any AI assistant developing features for NotaBene. It contains every architectural decision, every convention, every schema, and every module specification in full detail. When developing any feature, read this document first. Follow it exactly. Do not deviate without explicit instruction.

---

## 1. Project Overview

**NotaBene** is a digital laboratory notebook for scientific research teams. It is used by university researchers (primarily in Belgium — ULiège) to manage experiments, inventory, lab animals, protocols, alerts, and team collaboration in real-time.

### Origin

The application was originally built as a single monolithic HTML file (~7,300 lines, ~491KB) using Firebase (Auth + Firestore + client-side logic). It is now being rebuilt as a professional full-stack application with a proper backend, relational database, file storage, and real-time capabilities — all self-hosted and GDPR-compliant.

### Core Principles

1. **On-premise first** — Zero cloud dependency. All data stays on the server.
2. **GDPR compliant by design** — Research data sovereignty for European institutions.
3. **Real-time collaboration** — Multiple researchers work simultaneously in the same lab.
4. **Feature parity** — Every feature from the original HTML must be replicated. Nothing is dropped.
5. **Same visual identity** — The dark theme with cyan accents is preserved exactly.

---

## 2. Tech Stack

| Layer | Technology | Version | Purpose |
|-------|-----------|---------|---------|
| Frontend | Nuxt 3 (SSR) | 3.x | Vue 3 framework with server-side rendering |
| State | Pinia | latest | Global state management |
| i18n | @nuxtjs/i18n | latest | French + English internationalization |
| CSS | Pure CSS + CSS variables | — | Migrated from original HTML design system |
| Backend | FastAPI | 0.11x | Python async REST API + WebSocket |
| ORM | SQLAlchemy (async) | 2.x | Database models and queries |
| Migrations | Alembic | latest | Database schema versioning |
| Validation | Pydantic v2 | latest | Request/response schemas |
| Tests | pytest + httpx | latest | Backend endpoint testing |
| Database | PostgreSQL | 16 | Relational data storage |
| Cache / PubSub | Redis | 7 | JWT sessions + WebSocket pub/sub |
| File Storage | MinIO | latest | S3-compatible object storage (on-premise) |
| Reverse Proxy | Traefik | **v2.11** | HTTPS, routing, Let's Encrypt |
| Containers | Docker Compose | latest | Service orchestration |
| Auth | JWT (access + refresh) | — | Email/password authentication |

### Critical Constraints

- **Traefik MUST be v2.11** — v3.x has a confirmed bug with Docker 29.x. Never upgrade.
- **No Firebase** — Firebase has been completely removed. Zero Google Cloud dependency.
- **No localStorage for auth** — JWT tokens are stored in httpOnly cookies or Pinia memory + refresh token rotation.
- **Files NEVER go in the database** — All files (images, PDFs, data) go to MinIO. The database stores only the `minio_key` reference.

---

## 3. Repository Structure

```
notabene/
│
├── frontend/                          # Nuxt 3 application
│   ├── assets/
│   │   └── css/
│   │       ├── main.css               # Global CSS variables (--bg, --cyan, --surface, etc.)
│   │       └── animations.css         # Keyframe animations (spin, pulse, circuit-bg)
│   ├── components/
│   │   ├── ui/                        # Reusable UI primitives
│   │   │   ├── AppModal.vue           # Base modal component (open/close, backdrop, ESC key)
│   │   │   ├── AppBadge.vue           # Status badge (blue, green, red, yellow, grey)
│   │   │   ├── AppButton.vue          # Button with loading state
│   │   │   ├── AppTable.vue           # Sortable, filterable table
│   │   │   ├── AppDropdown.vue        # Select dropdown with custom option support
│   │   │   ├── AppFileUpload.vue      # Drag-and-drop + click file upload
│   │   │   ├── AppToast.vue           # Toast notifications (success, error, warning)
│   │   │   ├── AppConfirm.vue         # Confirmation dialog
│   │   │   ├── AppEmptyState.vue      # Empty state with icon + message + action
│   │   │   └── AppTagInput.vue        # Tag input with chips (for experiment tags)
│   │   ├── layout/
│   │   │   ├── TheSidebar.vue         # Sidebar with nav-grid icons + alert badge
│   │   │   └── TheTopbar.vue          # Topbar with user info + team name + lang switch
│   │   └── modules/
│   │       ├── experiments/
│   │       │   ├── ExperimentCard.vue
│   │       │   ├── ExperimentModal.vue         # Create/edit experiment
│   │       │   ├── ExperimentDetail.vue        # Full detail view with tabs
│   │       │   ├── ExperimentNotes.vue         # Real-time notes panel
│   │       │   ├── ExperimentResults.vue       # Results tab
│   │       │   ├── ExperimentFiles.vue         # File attachments panel
│   │       │   ├── ExperimentSteps.vue         # Protocol steps with checkboxes
│   │       │   ├── ExperimentPdfImport.vue     # PDF drop zone + auto-fill
│   │       │   ├── ExperimentVoiceInput.vue    # Speech-to-text for notes
│   │       │   └── AntibodyTable.vue           # Antibodies/reactives sub-table
│   │       ├── inventory/
│   │       │   ├── InventoryTable.vue
│   │       │   ├── InventoryModal.vue
│   │       │   ├── OrdersTable.vue
│   │       │   ├── OrderModal.vue
│   │       │   └── InventoryAlerts.vue
│   │       ├── animals/
│   │       │   ├── AnimalsTable.vue
│   │       │   └── AnimalModal.vue
│   │       ├── protocols/
│   │       │   ├── ProtocolGrid.vue
│   │       │   ├── ProtocolModal.vue
│   │       │   ├── ProtocolPreview.vue
│   │       │   └── ProtocolImport.vue
│   │       ├── team/
│   │       │   ├── TeamMembers.vue
│   │       │   ├── TeamCreate.vue
│   │       │   ├── TeamJoin.vue
│   │       │   └── TeamPermissions.vue
│   │       ├── alerts/
│   │       │   ├── AlertsList.vue
│   │       │   ├── AlertCard.vue
│   │       │   └── AlertModal.vue
│   │       └── dashboard/
│   │           ├── StatCards.vue
│   │           ├── RecentExperiments.vue
│   │           └── DashboardCharts.vue
│   ├── composables/
│   │   ├── useAuth.ts                 # Auth logic wrapping the Pinia store
│   │   ├── useApi.ts                  # Configured fetch/ofetch with JWT headers
│   │   ├── useWebSocket.ts            # WebSocket connection with auto-reconnect
│   │   ├── useFileUpload.ts           # MinIO upload via backend API
│   │   ├── useSpeechRecognition.ts    # Web Speech API wrapper
│   │   └── usePdfParser.ts            # pdf.js wrapper for protocol auto-fill
│   ├── pages/
│   │   ├── auth.vue                   # Login + Signup (tabs)
│   │   ├── index.vue                  # Dashboard
│   │   ├── experiments/
│   │   │   ├── index.vue              # Experiments list (filterable table)
│   │   │   └── [id].vue              # Experiment detail (tabs: protocol, notes, results, files)
│   │   ├── inventory.vue              # Inventory + Orders (tabs)
│   │   ├── animals.vue                # Animal facility
│   │   ├── protocols.vue              # Protocol library
│   │   ├── team.vue                   # Team management
│   │   ├── alerts.vue                 # Alerts center
│   │   └── settings.vue               # User profile + language
│   ├── stores/
│   │   ├── auth.ts                    # User, tokens, login(), logout(), fetchMe()
│   │   ├── team.ts                    # Team, members, permissions
│   │   ├── experiments.ts             # Experiments CRUD + filters
│   │   ├── inventory.ts               # Inventory + orders
│   │   ├── animals.ts                 # Animals CRUD
│   │   ├── protocols.ts               # Protocols CRUD
│   │   └── alerts.ts                  # Alerts + unread count for sidebar badge
│   ├── types/
│   │   └── index.ts                   # All TypeScript interfaces
│   ├── middleware/
│   │   └── auth.ts                    # Route guard — redirect to /auth if not authenticated
│   ├── plugins/
│   │   └── api.ts                     # Global $api plugin (ofetch with base URL + auth headers)
│   ├── locales/
│   │   ├── fr.json                    # French translations (complete)
│   │   └── en.json                    # English translations (complete)
│   ├── public/
│   │   └── favicon.ico
│   ├── nuxt.config.ts
│   ├── Dockerfile
│   ├── tsconfig.json
│   └── package.json
│
├── backend/                           # FastAPI application
│   ├── app/
│   │   ├── api/                       # Route handlers (one file per module)
│   │   │   ├── auth.py
│   │   │   ├── users.py
│   │   │   ├── teams.py
│   │   │   ├── experiments.py
│   │   │   ├── notes.py               # Experiment notes (separate for clarity)
│   │   │   ├── inventory.py
│   │   │   ├── orders.py
│   │   │   ├── animals.py
│   │   │   ├── protocols.py
│   │   │   ├── alerts.py
│   │   │   ├── dashboard.py
│   │   │   ├── files.py               # MinIO upload/download/delete
│   │   │   └── ws.py                  # WebSocket endpoints
│   │   ├── models/                    # SQLAlchemy ORM models
│   │   │   ├── __init__.py            # Import all models here for Alembic
│   │   │   ├── user.py
│   │   │   ├── team.py
│   │   │   ├── experiment.py
│   │   │   ├── inventory.py
│   │   │   ├── order.py
│   │   │   ├── animal.py
│   │   │   ├── protocol.py
│   │   │   ├── alert.py
│   │   │   └── refresh_token.py
│   │   ├── schemas/                   # Pydantic v2 request/response schemas
│   │   │   ├── auth.py
│   │   │   ├── user.py
│   │   │   ├── team.py
│   │   │   ├── experiment.py
│   │   │   ├── note.py
│   │   │   ├── inventory.py
│   │   │   ├── order.py
│   │   │   ├── animal.py
│   │   │   ├── protocol.py
│   │   │   ├── alert.py
│   │   │   ├── dashboard.py
│   │   │   └── file.py
│   │   ├── services/                  # Business logic layer
│   │   │   ├── auth_service.py        # JWT creation, verification, password hashing
│   │   │   ├── minio_service.py       # MinIO client: upload, presigned URL, delete
│   │   │   ├── redis_service.py       # Redis client: pub/sub, cache
│   │   │   ├── alert_engine.py        # Automatic alert generation logic
│   │   │   └── ws_manager.py          # WebSocket connection manager + Redis pub/sub bridge
│   │   ├── core/
│   │   │   ├── config.py              # pydantic-settings: reads all env vars
│   │   │   ├── database.py            # Async SQLAlchemy engine + sessionmaker
│   │   │   ├── security.py            # bcrypt + JWT encode/decode helpers
│   │   │   └── deps.py                # FastAPI Depends: get_db, get_current_user, get_team_member
│   │   └── main.py                    # FastAPI app: CORS, routers, startup/shutdown events
│   ├── alembic/
│   │   ├── versions/                  # Migration files
│   │   └── env.py                     # Configured for async SQLAlchemy
│   ├── tests/
│   │   ├── conftest.py                # Test DB setup, test client, auth fixtures
│   │   ├── test_auth.py
│   │   ├── test_experiments.py
│   │   ├── test_inventory.py
│   │   └── test_teams.py
│   ├── alembic.ini
│   ├── requirements.txt
│   └── Dockerfile
│
├── docker/
│   ├── docker-compose.yml             # Development (all services)
│   ├── docker-compose.prod.yml        # Production (Traefik labels, no exposed ports)
│   └── traefik/
│       ├── traefik.yml                # Static config: entrypoints, certresolver
│       └── dynamic.yml                # Dynamic config: middlewares
│
├── .env.example                       # All environment variables documented
├── .env                               # NEVER committed (.gitignore)
├── .gitignore
├── Makefile                           # dev, prod, rebuild, logs, migrate, test, backup
└── README.md
```

---

## 4. Database Schema (PostgreSQL 16)

### Design Decisions
- All primary keys are `UUID` (generated server-side via `gen_random_uuid()`)
- All timestamps are `TIMESTAMPTZ` (timezone-aware)
- Soft deletes are NOT used — hard deletes with `ON DELETE CASCADE` where appropriate
- `JSONB` is used only for flexible structures (permissions, antibodies)
- Arrays (`TEXT[]`) are used for tags

### Complete Schema

```sql
-- ============================================================
-- USERS
-- ============================================================
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    role VARCHAR(100) DEFAULT 'Chercheur',      -- Chercheur, Technicien, PI, Étudiant
    lab VARCHAR(255),                            -- Laboratory name
    hashed_password VARCHAR(255) NOT NULL,
    team_id UUID,                                -- FK added after teams table exists
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- TEAMS
-- ============================================================
CREATE TABLE teams (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    invite_code VARCHAR(10) UNIQUE NOT NULL,     -- 6-char uppercase alphanumeric
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

ALTER TABLE users ADD CONSTRAINT fk_users_team
    FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE SET NULL;

-- ============================================================
-- TEAM MEMBERS (junction table with permissions)
-- ============================================================
CREATE TABLE team_members (
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    permissions JSONB DEFAULT '{
        "experiments": true,
        "inventory": true,
        "animals": true,
        "protocols": true,
        "alerts": true
    }',
    joined_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (team_id, user_id)
);

-- ============================================================
-- PROJECTS (experiment grouping)
-- ============================================================
CREATE TABLE projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- EXPERIMENTS
-- ============================================================
CREATE TABLE experiments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    project_id UUID REFERENCES projects(id) ON DELETE SET NULL,
    title VARCHAR(500) NOT NULL,
    type VARCHAR(255),                           -- Western Blot, qPCR, Immunofluorescence, etc.
    goal TEXT,
    readout TEXT,
    description TEXT,
    protocol_text TEXT,                           -- Full protocol as text
    status VARCHAR(50) DEFAULT 'En cours',       -- En cours, Terminée, Suspendue, Brouillon
    tags TEXT[] DEFAULT '{}',
    antibodies JSONB DEFAULT '[]',               -- [{type, name, supplier, species, dilution, channel, conditions}]
    linked_protocol_id UUID,
    linked_protocol_name VARCHAR(255),
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_experiments_team ON experiments(team_id);
CREATE INDEX idx_experiments_status ON experiments(status);

-- ============================================================
-- EXPERIMENT STEPS (protocol checklist)
-- ============================================================
CREATE TABLE exp_steps (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    exp_id UUID REFERENCES experiments(id) ON DELETE CASCADE NOT NULL,
    step_order INTEGER NOT NULL,
    description TEXT NOT NULL,
    completed BOOLEAN DEFAULT FALSE,
    completed_by UUID REFERENCES users(id) ON DELETE SET NULL,
    completed_at TIMESTAMPTZ
);

CREATE INDEX idx_exp_steps_exp ON exp_steps(exp_id);

-- ============================================================
-- EXPERIMENT NOTES (real-time collaborative)
-- ============================================================
CREATE TABLE exp_notes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    exp_id UUID REFERENCES experiments(id) ON DELETE CASCADE NOT NULL,
    author_id UUID REFERENCES users(id) ON DELETE SET NULL,
    author_name VARCHAR(255) NOT NULL,           -- Denormalized for display speed
    text TEXT NOT NULL,
    note_type VARCHAR(50) DEFAULT 'note',        -- 'note', 'result', 'incident'
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_exp_notes_exp ON exp_notes(exp_id);

-- ============================================================
-- EXPERIMENT FILES (references to MinIO objects)
-- ============================================================
CREATE TABLE exp_files (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    exp_id UUID REFERENCES experiments(id) ON DELETE CASCADE NOT NULL,
    filename VARCHAR(500) NOT NULL,              -- Original filename
    minio_key VARCHAR(1000) NOT NULL,            -- Full path in MinIO bucket
    category VARCHAR(100) DEFAULT 'Autre',       -- Photo, Gel/Blot, Graphique, Fichier brut, Autre
    size_bytes BIGINT,
    content_type VARCHAR(255),                   -- MIME type
    uploaded_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- PROTOCOLS
-- ============================================================
CREATE TABLE protocols (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    name VARCHAR(500) NOT NULL,
    category VARCHAR(255),                       -- Biologie Moléculaire, Culture Cellulaire, etc.
    description TEXT,
    steps TEXT,                                  -- Full steps as text or JSON string
    tags TEXT[] DEFAULT '{}',
    archived BOOLEAN DEFAULT FALSE,
    usage_count INTEGER DEFAULT 0,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_protocols_team ON protocols(team_id);

-- ============================================================
-- INVENTORY
-- ============================================================
CREATE TABLE inventory (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    name VARCHAR(500) NOT NULL,
    category VARCHAR(255),                       -- Réactif, Anticorps, Consommable, Milieu, Enzyme, Autre
    supplier VARCHAR(255),
    reference VARCHAR(255),                      -- Catalog/product reference
    quantity INTEGER DEFAULT 0,
    threshold INTEGER DEFAULT 2,                 -- Alert threshold
    location VARCHAR(255),                       -- Storage location in the lab
    lot VARCHAR(255),                            -- Lot/batch number
    batch VARCHAR(255),
    conditions VARCHAR(255),                     -- Storage conditions (4°C, -20°C, RT, etc.)
    date_reception DATE,
    date_ouverture DATE,                         -- Opening date
    date_expiry DATE,
    status VARCHAR(50) DEFAULT 'Neuf',           -- Neuf, Ouvert, Proche péremption, Expiré
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_inventory_team ON inventory(team_id);

-- ============================================================
-- ORDERS
-- ============================================================
CREATE TABLE orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    inventory_id UUID REFERENCES inventory(id) ON DELETE SET NULL,
    product_name VARCHAR(500),
    supplier VARCHAR(255),
    reference VARCHAR(255),
    quantity INTEGER DEFAULT 1,
    unit_price DECIMAL(10,2),
    status VARCHAR(50) DEFAULT 'en_attente',     -- en_attente, commandé, reçu
    urgency VARCHAR(50),                         -- normale, urgent, critique
    notes TEXT,
    ordered_at TIMESTAMPTZ,
    received_at TIMESTAMPTZ,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- ANIMALS
-- ============================================================
CREATE TABLE animals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    animal_id VARCHAR(100) NOT NULL,             -- Lab identifier (e.g., M-001)
    species VARCHAR(255),                        -- Souris, Rat, Zebrafish, Drosophile, etc.
    sex VARCHAR(50),                             -- Mâle, Femelle, Inconnu
    genotype VARCHAR(500),
    cage VARCHAR(100),
    birth_date DATE,
    entry_date DATE,
    status VARCHAR(50) DEFAULT 'Vivant',         -- Vivant, Euthanasié, Décès naturel, Transféré
    exp_id UUID REFERENCES experiments(id) ON DELETE SET NULL,
    notes TEXT,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_animals_team ON animals(team_id);

-- ============================================================
-- ALERTS
-- ============================================================
CREATE TABLE alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    message TEXT NOT NULL,
    level VARCHAR(50) DEFAULT 'info',            -- info, warning, critical
    category VARCHAR(100),                       -- inventaire, expérience, animalerie, protocole, équipe, commande
    source VARCHAR(100),                         -- Which module generated this
    resolved BOOLEAN DEFAULT FALSE,
    resolved_at TIMESTAMPTZ,
    resolved_by UUID REFERENCES users(id) ON DELETE SET NULL,
    target_users UUID[] DEFAULT '{}',            -- Specific users this alert targets (empty = whole team)
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_alerts_team ON alerts(team_id);
CREATE INDEX idx_alerts_resolved ON alerts(resolved);

-- ============================================================
-- REFRESH TOKENS (JWT rotation)
-- ============================================================
CREATE TABLE refresh_tokens (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE NOT NULL,
    token VARCHAR(500) UNIQUE NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_refresh_tokens_user ON refresh_tokens(user_id);
CREATE INDEX idx_refresh_tokens_token ON refresh_tokens(token);
```

---

## 5. API Endpoints (Complete)

### Auth
```
POST   /api/auth/register          Body: {email, password, name, role?, lab?}
                                   Returns: {access_token, refresh_token, user}
POST   /api/auth/login             Body: {email, password}
                                   Returns: {access_token, refresh_token, user}
POST   /api/auth/refresh           Body: {refresh_token}
                                   Returns: {access_token, refresh_token}
POST   /api/auth/logout            Body: {refresh_token}
                                   Returns: {message: "ok"}
GET    /api/auth/me                Headers: Authorization: Bearer <token>
                                   Returns: {user}
PATCH  /api/auth/me                Body: {name?, role?, lab?}
                                   Returns: {user}
```

### Teams
```
POST   /api/teams                  Body: {name}
                                   Returns: {team} — auto-generates invite_code
POST   /api/teams/join             Body: {invite_code}
                                   Returns: {team}
GET    /api/teams/me               Returns: {team, members[]}
GET    /api/teams/:id/members      Returns: {members[]} with permissions
PATCH  /api/teams/:id/members/:uid/permissions
                                   Body: {permissions: {experiments: bool, ...}}
DELETE /api/teams/:id/members/:uid Kick member (only team creator)
POST   /api/teams/:id/leave        Current user leaves the team
DELETE /api/teams/:id              Disband team (only creator, removes all members)
```

### Experiments
```
GET    /api/experiments             Query: ?project_id=&status=&search=&page=&limit=
                                   Returns: {items[], total, page, pages}
POST   /api/experiments             Body: {title, type?, goal?, ...all fields}
                                   Returns: {experiment}
GET    /api/experiments/:id         Returns: {experiment} with steps, notes, files
PATCH  /api/experiments/:id         Body: partial update
DELETE /api/experiments/:id
PATCH  /api/experiments/:id/status  Body: {status}
```

### Experiment Steps
```
POST   /api/experiments/:id/steps          Body: {description, step_order}
PATCH  /api/experiments/:id/steps/:sid/toggle
                                           Returns: {step} — toggles completed
DELETE /api/experiments/:id/steps/:sid
```

### Experiment Notes
```
GET    /api/experiments/:id/notes          Query: ?type=note|result|incident
POST   /api/experiments/:id/notes          Body: {text, note_type}
                                           → Also broadcasts via WebSocket
DELETE /api/experiments/:id/notes/:nid
```

### Experiment Files
```
POST   /api/experiments/:id/files          Multipart upload → stored in MinIO
                                           Returns: {file} with minio_key + presigned URL
GET    /api/experiments/:id/files          Returns: {files[]}
PATCH  /api/experiments/:id/files/:fid     Body: {category}
DELETE /api/experiments/:id/files/:fid     Deletes from MinIO + DB
```

### Files (generic MinIO operations)
```
POST   /api/files/upload                   Multipart → MinIO
                                           Returns: {minio_key, url, filename, size}
GET    /api/files/:key/url                 Returns: {url} — presigned (15 min TTL)
DELETE /api/files/:key                     Deletes from MinIO
```

### Inventory
```
GET    /api/inventory                      Query: ?category=&search=&status=
POST   /api/inventory                      Body: {name, category, supplier, ...}
GET    /api/inventory/:id
PATCH  /api/inventory/:id
DELETE /api/inventory/:id
GET    /api/inventory/alerts               Returns items with low stock or near expiry
```

### Orders
```
GET    /api/orders                         Query: ?status=&search=
POST   /api/orders                         Body: {product_name, supplier, quantity, ...}
GET    /api/orders/:id
PATCH  /api/orders/:id
DELETE /api/orders/:id
POST   /api/orders/:id/receive             Marks as received, updates inventory quantity
```

### Animals
```
GET    /api/animals                        Query: ?species=&status=&search=
POST   /api/animals
GET    /api/animals/:id
PATCH  /api/animals/:id
DELETE /api/animals/:id
```

### Protocols
```
GET    /api/protocols                      Query: ?category=&search=&archived=
POST   /api/protocols
GET    /api/protocols/:id
PATCH  /api/protocols/:id
DELETE /api/protocols/:id
POST   /api/protocols/:id/archive          Toggles archived status
POST   /api/protocols/:id/duplicate        Creates a copy
POST   /api/experiments/:eid/link-protocol/:pid
                                           Links a protocol to an experiment
```

### Alerts
```
GET    /api/alerts                         Query: ?level=&resolved=&category=
POST   /api/alerts                         Body: {message, level, category, target_users[]}
PATCH  /api/alerts/:id/resolve
DELETE /api/alerts/:id
GET    /api/alerts/count                   Returns: {unresolved: number} — for sidebar badge
POST   /api/alerts/auto-check              Triggers automatic alert generation
```

### Dashboard
```
GET    /api/dashboard/stats                Returns: {
                                             active_experiments: number,
                                             low_stock_items: number,
                                             live_animals: number,
                                             pending_alerts: number,
                                             experiments_by_status: {},
                                             recent_experiments: [],
                                             activity_last_30_days: []
                                           }
```

### WebSocket
```
WS     /ws/experiments/:id                 Real-time: notes, step toggles, status changes
WS     /ws/alerts                          Real-time: new alerts → sidebar badge update
```

### Health
```
GET    /api/health                         Returns: {status, db, redis, minio}
```

---

## 6. Authentication Flow

### Registration
1. Client sends `POST /api/auth/register` with `{email, password, name}`
2. Backend validates email uniqueness
3. Password is hashed with `bcrypt`
4. User is created in PostgreSQL
5. Access token (JWT, 60 min) + Refresh token (7 days) are generated
6. Refresh token is stored in `refresh_tokens` table
7. Both tokens returned to client

### Login
1. Client sends `POST /api/auth/login` with `{email, password}`
2. Backend verifies password against stored bcrypt hash
3. New access + refresh tokens generated
4. Old refresh tokens for this user are cleaned up

### Token Refresh
1. Client sends `POST /api/auth/refresh` with `{refresh_token}`
2. Backend validates refresh token exists in DB and is not expired
3. Old refresh token is deleted (rotation)
4. New access + refresh tokens generated and returned

### Protected Routes
1. Every API request includes `Authorization: Bearer <access_token>`
2. `get_current_user` dependency decodes the JWT and fetches the user
3. `get_team_member` dependency additionally verifies the user belongs to a team

### JWT Payload
```json
{
  "sub": "user-uuid",
  "email": "user@example.com",
  "exp": 1234567890,
  "iat": 1234567890
}
```

---

## 7. WebSocket Architecture

### Connection Flow
1. Client connects to `ws://host/ws/experiments/{exp_id}?token=<jwt>`
2. Backend validates the JWT from query param
3. Connection is added to the `WSManager` for that experiment room
4. Redis pub/sub channel `exp:{exp_id}` is subscribed

### Event Types
```json
// Note added
{"event": "note_added", "data": {"id": "uuid", "text": "...", "author_name": "...", "note_type": "note", "created_at": "..."}}

// Step toggled
{"event": "step_toggled", "data": {"step_id": "uuid", "completed": true, "completed_by": "User Name"}}

// Status changed
{"event": "status_changed", "data": {"status": "Terminée"}}

// File added
{"event": "file_added", "data": {"id": "uuid", "filename": "...", "category": "..."}}
```

### WSManager (backend)
```python
class WSManager:
    def __init__(self):
        self.rooms: dict[str, list[WebSocket]] = {}

    async def connect(self, room_id: str, ws: WebSocket):
        await ws.accept()
        self.rooms.setdefault(room_id, []).append(ws)

    async def disconnect(self, room_id: str, ws: WebSocket):
        self.rooms[room_id].remove(ws)

    async def broadcast(self, room_id: str, message: dict):
        for ws in self.rooms.get(room_id, []):
            await ws.send_json(message)
```

### Client Composable (frontend)
```typescript
// composables/useWebSocket.ts
export function useWebSocket(url: string) {
  const ws = ref<WebSocket | null>(null)
  const isConnected = ref(false)
  let reconnectTimer: ReturnType<typeof setTimeout>

  function connect() {
    ws.value = new WebSocket(url)
    ws.value.onopen = () => { isConnected.value = true }
    ws.value.onclose = () => {
      isConnected.value = false
      reconnectTimer = setTimeout(connect, 3000) // Auto-reconnect
    }
    ws.value.onmessage = (event) => {
      const data = JSON.parse(event.data)
      // Emit to Pinia store based on data.event
    }
  }

  function disconnect() {
    clearTimeout(reconnectTimer)
    ws.value?.close()
  }

  return { connect, disconnect, isConnected }
}
```

---

## 8. MinIO File Storage

### Bucket Structure
```
notabene-files/
├── experiments/
│   └── {exp_id}/
│       ├── {uuid}_{original_filename}
│       └── ...
└── protocols/
    └── {proto_id}/
        └── {uuid}_{original_filename}
```

### Upload Flow
1. Frontend sends file via `POST /api/experiments/:id/files` (multipart/form-data)
2. Backend generates a unique `minio_key`: `experiments/{exp_id}/{uuid}_{filename}`
3. File is uploaded to MinIO using the `minio` Python client
4. Metadata is saved in `exp_files` table (filename, minio_key, size, content_type)
5. A presigned URL (15 min TTL) is generated and returned to the client

### Allowed File Types
```python
ALLOWED_TYPES = {
    "application/pdf",
    "image/png", "image/jpeg", "image/webp",
    "text/csv", "text/plain",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",  # .xlsx
}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB
```

---

## 9. Automatic Alert Engine

The alert engine runs as a background task (APScheduler, every 6 hours) and generates alerts based on:

### Inventory Alerts
| Condition | Level | Message Pattern |
|-----------|-------|----------------|
| `quantity <= threshold` | `warning` | "Stock bas: {name} ({quantity} restant)" |
| `date_expiry` within 7 days | `warning` | "Proche péremption: {name} expire le {date}" |
| `date_expiry` is past | `critical` | "Expiré: {name} a expiré le {date}" |

### Order Alerts
| Condition | Level | Message Pattern |
|-----------|-------|----------------|
| Status `en_attente` for > 14 days | `warning` | "Commande en attente depuis 14j: {product}" |
| Status `commandé` for > 30 days | `warning` | "Commande non reçue depuis 30j: {product}" |

### Deduplication
Before creating an alert, check if an identical unresolved alert already exists (same message + same team + resolved=false). If it does, skip creation.

---

## 10. Internationalization (i18n)

### Configuration
```typescript
// nuxt.config.ts
export default defineNuxtConfig({
  modules: ['@nuxtjs/i18n'],
  i18n: {
    locales: [
      { code: 'fr', file: 'fr.json', name: 'Français' },
      { code: 'en', file: 'en.json', name: 'English' }
    ],
    defaultLocale: 'fr',
    lazy: true,
    langDir: 'locales/',
    strategy: 'no_prefix'  // No URL prefix — language is a user preference
  }
})
```

### Key Naming Convention
```json
{
  "nav": {
    "dashboard": "Tableau de bord",
    "experiments": "Expériences",
    "inventory": "Inventaire",
    "animals": "Animalerie",
    "protocols": "Protocoles",
    "team": "Équipe",
    "alerts": "Alertes",
    "settings": "Paramètres"
  },
  "experiments": {
    "title": "Mes Expériences",
    "new": "Nouvelle Expérience",
    "status": {
      "en_cours": "En cours",
      "terminee": "Terminée",
      "suspendue": "Suspendue",
      "brouillon": "Brouillon"
    }
  }
}
```

### Rule
**Never modify key names in i18n files — only values.** Keys are referenced throughout the codebase.

---

## 11. CSS Design System

### Global Variables (from original HTML)
```css
/* assets/css/main.css */
:root {
  --bg: #0e1117;
  --surface: #161b22;
  --surface2: #1c2333;
  --border: #2a3142;
  --text: #e6edf3;
  --text2: #8b949e;
  --cyan: #00e5ff;
  --cyan-dim: rgba(0,229,255,.12);
  --green: #3fb950;
  --red: #f85149;
  --yellow: #d29922;
  --blue: #58a6ff;
  --purple: #bc8cff;
}
```

### Badge Classes
```css
.badge-blue   { background: rgba(88,166,255,.15); color: var(--blue); }
.badge-green  { background: rgba(63,185,80,.15);  color: var(--green); }
.badge-red    { background: rgba(248,81,73,.15);  color: var(--red); }
.badge-yellow { background: rgba(210,153,34,.15); color: var(--yellow); }
.badge-grey   { background: rgba(139,148,158,.15); color: var(--text2); }
```

### Scoped Styles
Every Vue component uses `<style scoped>`. Global variables from `main.css` are accessible everywhere. Component-specific styles are scoped to avoid collisions.

---

## 12. Coding Conventions

### Backend (Python / FastAPI)

```python
# Imports: stdlib → third-party → local, alphabetical within each group
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_db
from app.models.experiment import Experiment
from app.schemas.experiment import ExperimentCreate, ExperimentResponse

# Router naming
router = APIRouter(prefix="/api/experiments", tags=["experiments"])

# Endpoint pattern
@router.post("/", response_model=ExperimentResponse, status_code=status.HTTP_201_CREATED)
async def create_experiment(
    data: ExperimentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new experiment for the current user's team."""
    if not current_user.team_id:
        raise HTTPException(status_code=400, detail="User must belong to a team")

    experiment = Experiment(**data.model_dump(), team_id=current_user.team_id, created_by=current_user.id)
    db.add(experiment)
    await db.commit()
    await db.refresh(experiment)
    return experiment

# Error handling: always use HTTPException with clear detail messages
# Never return raw 500 errors — catch and wrap

# Naming: snake_case for everything (functions, variables, files)
# Type hints on every function signature
```

### Frontend (TypeScript / Vue 3)

```vue
<!-- Component template -->
<script setup lang="ts">
// Imports
import { ref, onMounted } from 'vue'
import { useExperimentsStore } from '~/stores/experiments'
import type { Experiment } from '~/types'

// Props & Emits
const props = defineProps<{ experimentId: string }>()
const emit = defineEmits<{ (e: 'updated', exp: Experiment): void }>()

// Store
const store = useExperimentsStore()

// State
const loading = ref(false)

// Methods
async function loadExperiment() {
  loading.value = true
  try {
    await store.fetchExperiment(props.experimentId)
  } finally {
    loading.value = false
  }
}

onMounted(loadExperiment)
</script>

<template>
  <div class="experiment-detail">
    <!-- Template uses kebab-case for custom components -->
    <app-badge :variant="statusColor(store.current?.status)" />
  </div>
</template>

<style scoped>
.experiment-detail {
  /* Component-specific styles using global CSS variables */
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 1.5rem;
}
</style>
```

### Naming Conventions

| Context | Convention | Example |
|---------|-----------|---------|
| Python files | snake_case | `auth_service.py` |
| Python classes | PascalCase | `ExperimentCreate` |
| Python functions/variables | snake_case | `get_current_user` |
| Vue components | PascalCase | `ExperimentModal.vue` |
| Vue pages | kebab-case | `experiments/index.vue` |
| Pinia stores | camelCase with `use` prefix | `useExperimentsStore` |
| Composables | camelCase with `use` prefix | `useWebSocket` |
| CSS classes | kebab-case | `.experiment-card` |
| API routes | kebab-case | `/api/experiments/:id/notes` |
| DB columns | snake_case | `created_at`, `team_id` |
| Git commits | Conventional Commits | `feat: add experiment notes endpoint` |
| Git branches | feature/ prefix | `feature/experiments` |
| Env vars | UPPER_SNAKE | `POSTGRES_PASSWORD` |

### Git Workflow (GitHub Flow)
```bash
git checkout main
git pull origin main
git checkout -b feature/branch-name
# develop...
git add .
git commit -m "feat: description"
git push origin feature/branch-name
# Open PR → review → merge → delete branch
git checkout main && git pull origin main
```

### Commit Convention
```
feat:     New feature
fix:      Bug fix
refactor: Code change that neither fixes a bug nor adds a feature
chore:    Build process, dependencies, config
docs:     Documentation only
test:     Adding or updating tests
style:    Formatting, missing semicolons (no code change)
```

---

## 13. Development Branch Order

**Each branch must be completed and merged before starting the next one. Dependencies are strict.**

| # | Branch | Depends On | Estimated Effort |
|---|--------|-----------|-----------------|
| 0 | `feature/infra-docker` | nothing | 1 day |
| 1 | `feature/backend-foundation` | #0 | 1 day |
| 2 | `feature/auth-backend` | #1 | 1-2 days |
| 3 | `feature/auth-frontend` | #2 | 2 days |
| 4 | `feature/teams` | #3 | 2 days |
| 5 | `feature/files-minio` | #1 | 1 day |
| 6 | `feature/experiments` | #4, #5 | 5-7 days |
| 7 | `feature/inventory` | #4 | 2-3 days |
| 8 | `feature/animals` | #4 | 1-2 days |
| 9 | `feature/protocols` | #4, #6 | 2 days |
| 10 | `feature/alerts` | #7, #8 | 2 days |
| 11 | `feature/dashboard` | #6, #7, #8, #10 | 1-2 days |
| 12 | `feature/settings` | #3 | 0.5 day |
| 13 | `feature/realtime-polish` | #6, #10 | 1-2 days |
| 14 | `feature/prod-hardening` | all | 1-2 days |

**Total estimated:** 6-8 weeks for one developer.

---

## 14. Testing Strategy

### Backend Tests (pytest + httpx)

```python
# tests/conftest.py
import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from app.main import app
from app.core.database import get_db

TEST_DB_URL = "postgresql+asyncpg://test:test@localhost:5433/notabene_test"

@pytest.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac

@pytest.fixture
async def authenticated_client(client):
    """Register a user and return client with auth headers."""
    resp = await client.post("/api/auth/register", json={
        "email": "test@test.com", "password": "TestPass123!", "name": "Test User"
    })
    token = resp.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    yield client
```

### What to Test (Priority)
1. **Auth:** Registration, login, token refresh, protected routes, duplicate email
2. **Experiments:** CRUD, team isolation (user A can't see user B's experiments), status transitions
3. **Teams:** Create, join, permissions, member removal
4. **Inventory:** CRUD, alert generation on low stock
5. **Files:** Upload, presigned URL generation, deletion

### What NOT to Test
- UI rendering (no frontend tests for now)
- Third-party libraries (MinIO SDK, bcrypt)

---

## 15. Deployment

### Production (Hetzner VPS with existing Traefik v2.11)

```bash
# First deployment
git clone https://github.com/YOUR_ORG/notabene.git
cd notabene
cp .env.example .env
# Edit .env with production values
docker network create traefik_net  # if not already existing
make prod
make migrate

# Subsequent deployments
git pull origin main
make rebuild
```

### Backup
```bash
# PostgreSQL backup
make backup
# Runs: docker exec notabene_postgres pg_dump -U $POSTGRES_USER $POSTGRES_DB > backup_$(date +%Y%m%d).sql
```

### Monitoring
- `GET /api/health` — checks PostgreSQL + Redis + MinIO connectivity
- Docker healthchecks on all 5 services
- `make logs` — tail all container logs

---

## 16. Security Checklist

- [ ] Passwords hashed with bcrypt (never stored in plain text)
- [ ] JWT access tokens expire in 60 minutes
- [ ] Refresh tokens rotate on use (old token invalidated)
- [ ] CORS restricted to production domain only
- [ ] Rate limiting on auth endpoints (slowapi: 5 req/min on login)
- [ ] File upload: type validation + size limit (50MB)
- [ ] SQL injection prevented by SQLAlchemy ORM (parameterized queries)
- [ ] XSS prevented by Vue 3's default template escaping
- [ ] All API endpoints require authentication except `/api/auth/register`, `/api/auth/login`, `/api/health`
- [ ] Team data isolation: users can only access their own team's data
- [ ] No secrets in the repository — all in `.env` (gitignored)
- [ ] MinIO presigned URLs expire in 15 minutes
- [ ] Traefik handles HTTPS with Let's Encrypt certificates

---

*Last updated: June 2026*
*Stack: Nuxt 3 + FastAPI + PostgreSQL + Redis + MinIO + Docker + Traefik v2.11*
