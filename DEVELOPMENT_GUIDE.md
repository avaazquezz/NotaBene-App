# NotaBene — AI Development Guide (v2)

> **Purpose:** Master reference for any AI assistant or developer working on NotaBene. It contains every architectural decision, convention, schema, module specification, and business logic detail extracted from the original working prototype. When developing any feature, read this entire document first and follow it exactly.

---

## 1. Project Identity

**NotaBene** is a digital laboratory notebook (cahier de laboratoire) for scientific research teams at European universities (primarily ULiège – GIGA institute, Belgium). Researchers use it to manage experiments, inventory, animal facilities, protocols, team collaboration, alerts, and scientific reporting — all in real-time.

**Origin:** Rebuilt from a single working 7,300-line HTML/Firebase prototype. The prototype is the **source of truth for features and UX**. The rebuild makes it self-hosted, GDPR-compliant, scalable, and production-grade.

**Target users:** Lab researchers (PhD, Postdoc, Technicien, PI, Étudiant, Chercheur) working in small to medium European academic labs (3–25 users per team).

**Critical design constraint:** The UI must faithfully reproduce the dark navy aesthetic of the prototype. Users are attached to it. Every pixel of the original design is intentional.

---

## 2. Tech Stack (Immutable)

| Layer | Technology | Version |
|-------|-----------|---------|
| Frontend | Nuxt 3 (SSR mode) | 3.x |
| State management | Pinia | latest |
| i18n | @nuxtjs/i18n | latest |
| CSS | Pure CSS with CSS custom properties | — |
| Backend | FastAPI | 0.115.x |
| ORM | SQLAlchemy (async) | 2.x |
| Migrations | Alembic | latest |
| Validation | Pydantic v2 | latest |
| Tests | pytest + httpx | latest |
| Database | PostgreSQL | 16 |
| Cache / PubSub | Redis | 7 |
| File storage | MinIO | latest |
| Reverse proxy | Traefik | **v2.11 ONLY** |
| Containers | Docker Compose | latest |
| Auth | JWT (access + refresh tokens) | — |
| Error tracking | Sentry (self-hosted or sentry.io) | latest |

### Hard Constraints
- **Traefik MUST be v2.11** — v3.x has a confirmed bug with Docker 29.x. Never upgrade.
- **Zero Firebase** — No Google Cloud dependency anywhere.
- **Files NEVER in the database** — All files go to MinIO. DB stores only `minio_key` references.
- **No localStorage for auth tokens** — Use httpOnly cookies or Pinia memory with refresh token rotation.
- **No breaking changes to CSS variable names** — Frontend components depend on CSS custom properties by name.
- **Language keys are immutable** — Never rename i18n keys, only change values.
- **Prototype is the UX reference** — When in doubt about a feature, the HTML prototype is the ground truth.
- **Two API base URLs** — Nuxt SSR and the browser need different URLs to reach the backend (see below).
- **Admin bootstrap via `FIRST_ADMIN_EMAIL`** — Never via public endpoint or hardcoded seed.

### Environment Variables — Resolved Decisions

**Frontend URL split (Nuxt SSR inside Docker vs browser outside):**

```env
# .env
NUXT_API_INTERNAL_URL=http://backend:8000   # SSR (Node.js inside Docker)
NUXT_PUBLIC_API_BASE=http://localhost:8000  # Browser (dev) / https://notabene.io (prod)
```

```typescript
// nuxt.config.ts
runtimeConfig: {
  apiInternalUrl: '',        // read from NUXT_API_INTERNAL_URL (server-only)
  public: { apiBase: '' }   // read from NUXT_PUBLIC_API_BASE (client + server)
}

// plugins/api.ts — pick correct URL depending on render context
const baseURL = process.server
  ? useRuntimeConfig().apiInternalUrl
  : useRuntimeConfig().public.apiBase
```

In production with Traefik on one domain: set `NUXT_PUBLIC_API_BASE=https://yourdomain.com` and `NUXT_API_INTERNAL_URL=http://backend:8000`. No CORS issues since browser requests go through Traefik to the same domain.

**Admin bootstrap (idempotent, no manual SQL):**

```env
# .env
FIRST_ADMIN_EMAIL=founder@lab.com   # Set once. Blank in prod after first run.
```

During lifespan startup (after DB connection):
```python
if settings.FIRST_ADMIN_EMAIL:
    admin_count = await db.scalar(select(func.count()).where(User.is_admin == True))
    if admin_count == 0:
        user = await db.scalar(select(User).where(User.email == settings.FIRST_ADMIN_EMAIL))
        if user:
            user.is_admin = True
            await db.commit()
            logger.info(f"✓ First admin promoted: {settings.FIRST_ADMIN_EMAIL}")
```

Flow: founder signs up normally → `.env` has their email → restart backend → they become admin. Fully idempotent: once any admin exists the block is skipped forever.

---

## 3. Repository Structure

```
notabene/
├── frontend/                     # Nuxt 3 (SSR)
│   ├── assets/css/
│   │   ├── main.css              # All CSS variables + complete design system
│   │   └── animations.css        # Keyframes: spin, pulse, circuit-bg
│   ├── components/
│   │   ├── ui/                   # AppModal, AppBadge, AppButton, AppTable,
│   │   │                         # AppDropdown, AppFileUpload, AppToast,
│   │   │                         # AppConfirm, AppEmptyState, AppTagInput,
│   │   │                         # AppLightbox, AppProgressBar, AppChat
│   │   ├── layout/               # TheSidebar, TheTopbar
│   │   └── modules/              # Per-module components
│   │       ├── experiments/      # ExpModal, ExpDetail, ExpStepList,
│   │       │                     # ExpNoteList, ExpFileTable, ExpReagentTable,
│   │       │                     # ExpAnimalTable, ExpFigurePanel, ExpChat
│   │       ├── inventory/        # InvModal, InvEditModal, InvImportWizard,
│   │       │                     # OrderModal, OrderReceiveModal
│   │       ├── animals/          # AnimalModal, AnimalDetailModal,
│   │       │                     # MatingModal, LitterModal, CohortModal,
│   │       │                     # AnimalPickerModal, AnimalStatsView
│   │       ├── protocols/        # ProtocolCard, ProtocolModal,
│   │       │                     # ProtocolImportModal, ProtocolPreview
│   │       ├── team/             # TeamEmpty, TeamView, TeamPermissionsModal,
│   │       │                     # MemberNotebook
│   │       └── alerts/           # AlertCard, AlertModal, ManualAlertModal
│   │   └── admin/                # Admin-only components
│   │       ├── AdminStatCard.vue
│   │       ├── AdminUserTable.vue
│   │       ├── AdminTeamTable.vue
│   │       ├── AdminAuditLog.vue
│   │       ├── AdminAnnouncementModal.vue
│   │       └── AdminSystemHealth.vue
│   ├── composables/
│   │   ├── useAuth.ts
│   │   ├── useApi.ts             # Global $api (ofetch configured)
│   │   ├── useWebSocket.ts       # Auto-reconnect WS
│   │   ├── useFileUpload.ts      # Drag-and-drop + MinIO
│   │   ├── useSpeechRecognition.ts  # Web Speech API fr-FR
│   │   ├── usePdfParser.ts       # pdf.js wrapper
│   │   ├── useExcelParser.ts     # SheetJS (xlsx) wrapper
│   │   └── useToast.ts           # Global toast notifications
│   ├── pages/
│   │   ├── index.vue             # Dashboard
│   │   ├── auth.vue              # Login / Signup
│   │   ├── experiments/
│   │   │   ├── index.vue         # Experiments list + project grid
│   │   │   └── [id].vue          # Experiment detail (6 tabs)
│   │   ├── inventory.vue         # Stock + Orders + Alerts tabs
│   │   ├── animals.vue           # Sub-nav: Registre/Accouplements/Portées/Cohortes/Stats/Archivés
│   │   ├── protocols.vue         # Protocol library
│   │   ├── team.vue              # Team management
│   │   ├── alerts.vue            # Alert center
│   │   ├── settings.vue          # User profile
│   │   └── admin/                # Superadmin panel (is_admin: true required)
│   │       ├── index.vue         # Admin dashboard — platform KPIs
│   │       ├── users.vue         # All users list + detail + actions
│   │       ├── teams.vue         # All teams list + detail + actions
│   │       ├── system.vue        # Infrastructure health + storage + jobs
│   │       ├── announcements.vue # System announcements management
│   │       └── audit-log.vue     # Admin action history
│   ├── stores/
│   │   ├── auth.ts
│   │   ├── team.ts
│   │   ├── experiments.ts
│   │   ├── inventory.ts
│   │   ├── animals.ts
│   │   ├── protocols.ts
│   │   ├── alerts.ts
│   │   └── admin.ts              # Admin store (users, teams, stats, announcements)
│   ├── types/index.ts            # All TypeScript interfaces
│   ├── middleware/auth.ts        # Route guard
│   ├── middleware/admin.ts       # Admin route guard (requires is_admin: true)
│   ├── plugins/api.ts            # Global $api plugin
│   ├── locales/                  # fr.json, en.json
│   ├── nuxt.config.ts
│   └── Dockerfile
├── backend/
│   ├── app/
│   │   ├── api/                  # One file per module
│   │   │   ├── auth.py
│   │   │   ├── teams.py
│   │   │   ├── experiments.py
│   │   │   ├── inventory.py
│   │   │   ├── animals.py
│   │   │   ├── protocols.py
│   │   │   ├── alerts.py
│   │   │   ├── dashboard.py
│   │   │   ├── files.py
│   │   │   ├── ws.py             # WebSocket endpoints
│   │   │   └── admin.py          # Superadmin endpoints (require_admin dep)
│   │   ├── models/               # SQLAlchemy models (one per table)
│   │   ├── schemas/              # Pydantic schemas (one per module)
│   │   ├── repositories/         # Data access layer (all SQLAlchemy queries)
│   │   │   ├── base.py           # Generic CRUD BaseRepository[T]
│   │   │   ├── experiment_repo.py
│   │   │   ├── inventory_repo.py
│   │   │   ├── animal_repo.py
│   │   │   ├── team_repo.py
│   │   │   └── alert_repo.py
│   │   ├── services/             # Business logic (orchestrates repos + Redis + MinIO)
│   │   │   ├── auth_service.py
│   │   │   ├── cache_service.py  # Redis caching helper
│   │   │   ├── minio_service.py
│   │   │   ├── alert_engine.py   # Auto-alert scheduler
│   │   │   └── ws_manager.py     # WebSocket connection manager
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   ├── security.py
│   │   │   ├── deps.py
│   │   │   ├── exceptions.py     # Custom exception hierarchy
│   │   │   ├── middleware.py     # RequestID + Timing middleware
│   │   │   └── unit_of_work.py   # UoW for multi-table transactions
│   │   └── main.py
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/
│   ├── tests/
│   │   ├── conftest.py
│   │   └── test_auth.py
│   ├── requirements.txt
│   └── Dockerfile
├── docker/
│   ├── docker-compose.yml
│   ├── docker-compose.prod.yml
│   └── traefik/
├── .env.example
├── Makefile
├── DEVELOPMENT_GUIDE.md          # This file
└── README.md
```

---

## 4. Complete Database Schema

All primary keys are UUID. All timestamps are TIMESTAMPTZ. No soft deletes (exception: archived flag on protocols and projects).

```sql
-- ─────────────────────────────────────────────────────────────
-- CORE TABLES
-- ─────────────────────────────────────────────────────────────

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    role VARCHAR(100) DEFAULT 'Chercheur',
    lab VARCHAR(255),
    hashed_password VARCHAR(255) NOT NULL,
    team_id UUID,
    is_admin   BOOLEAN NOT NULL DEFAULT false,  -- platform superadmin (startup founder)
    is_active  BOOLEAN NOT NULL DEFAULT true,   -- false = suspended/banned account
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE teams (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    invite_code VARCHAR(10) UNIQUE NOT NULL,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    -- access_grants: {viewerUid: [ownerUid, ...]} — who can read whose notebook
    access_grants JSONB DEFAULT '{}',
    plan VARCHAR(50) NOT NULL DEFAULT 'free',   -- free, pro, enterprise (admin-managed)
    is_active BOOLEAN NOT NULL DEFAULT true,    -- false = team suspended by admin
    last_activity_at TIMESTAMPTZ,               -- updated on any team data write
    created_at TIMESTAMPTZ DEFAULT NOW()
);

ALTER TABLE users ADD CONSTRAINT fk_users_team
    FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE SET NULL;

CREATE TABLE team_members (
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    permissions JSONB DEFAULT '{"experiments":true,"inventory":true,"animals":true,"protocols":true,"alerts":true}',
    joined_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (team_id, user_id)
);

CREATE TABLE refresh_tokens (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE NOT NULL,
    token VARCHAR(500) UNIQUE NOT NULL,
    jti VARCHAR(64) UNIQUE NOT NULL,         -- JWT ID for revocation
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ─────────────────────────────────────────────────────────────
-- PROJECTS
-- ─────────────────────────────────────────────────────────────

CREATE TABLE projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    status VARCHAR(50) DEFAULT 'Actif',  -- Actif, En pause, Terminé, Archivé
    tags TEXT[] DEFAULT '{}',
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ─────────────────────────────────────────────────────────────
-- EXPERIMENTS
-- ─────────────────────────────────────────────────────────────

CREATE TABLE experiments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    project_id UUID REFERENCES projects(id) ON DELETE SET NULL,
    project_name VARCHAR(255),             -- denormalized for display
    title VARCHAR(500) NOT NULL,
    type VARCHAR(255),
    goal TEXT,
    readout TEXT,
    description TEXT,
    protocol_text TEXT,                    -- free-text protocol (alternative to steps)
    status VARCHAR(50) DEFAULT 'En cours', -- Planifiée, En cours, Terminée, Suspendue
    tags TEXT[] DEFAULT '{}',
    antibodies JSONB DEFAULT '[]',         -- [{type, name, supplier, species, dilution, channel, conditions}]
    products_used JSONB DEFAULT '[]',      -- [{id, name, reference, lot, supplier, qty, unit, dilution, channel, conditions, dateExpiry}]
    animals_used JSONB DEFAULT '[]',       -- [{id, animalId, sex, genotype, colony, cage, role, useDate, note}]
    photos JSONB DEFAULT '[]',             -- [{minio_key, caption, time, uid}]
    figures JSONB DEFAULT '[]',            -- [{title, legend, layout, images: [{minio_key, label}]}]
    comments JSONB DEFAULT '[]',           -- [{text, author, uid, time, mentions: [uid]}]
    history JSONB DEFAULT '[]',            -- [{event, date, author, comment}]
    linked_protocol_id UUID,
    linked_protocol_name VARCHAR(255),
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE exp_steps (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    exp_id UUID REFERENCES experiments(id) ON DELETE CASCADE NOT NULL,
    step_order INTEGER NOT NULL,
    description TEXT NOT NULL,
    completed BOOLEAN DEFAULT FALSE,
    completed_by UUID REFERENCES users(id) ON DELETE SET NULL,
    completed_by_name VARCHAR(255),
    completed_at TIMESTAMPTZ
);

CREATE TABLE exp_notes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    exp_id UUID REFERENCES experiments(id) ON DELETE CASCADE NOT NULL,
    author_id UUID REFERENCES users(id) ON DELETE SET NULL,
    author_name VARCHAR(255) NOT NULL,
    text TEXT NOT NULL,
    note_type VARCHAR(50) DEFAULT 'observation',  -- observation, resultat, incident, ecart, essai_rate
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE exp_files (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    exp_id UUID REFERENCES experiments(id) ON DELETE CASCADE NOT NULL,
    filename VARCHAR(500) NOT NULL,
    minio_key VARCHAR(1000) NOT NULL,
    category VARCHAR(100) DEFAULT 'Autre',  -- Photo, Gel/Blot, Graphique, Fichier brut, Protocole, Résultat, Calcul, Image, Autre
    size_bytes BIGINT,
    content_type VARCHAR(255),
    uploaded_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ─────────────────────────────────────────────────────────────
-- PROTOCOLS
-- ─────────────────────────────────────────────────────────────

CREATE TABLE protocols (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    name VARCHAR(500) NOT NULL,
    category VARCHAR(255),
    description TEXT,
    steps TEXT,
    tags TEXT[] DEFAULT '{}',
    reagents TEXT,
    conditions TEXT,
    archived BOOLEAN DEFAULT FALSE,
    usage_count INTEGER DEFAULT 0,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ─────────────────────────────────────────────────────────────
-- INVENTORY & ORDERS
-- ─────────────────────────────────────────────────────────────

CREATE TABLE inventory (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    name VARCHAR(500) NOT NULL,
    category VARCHAR(255),
    supplier VARCHAR(255),
    reference VARCHAR(255),
    quantity INTEGER DEFAULT 0,
    unit VARCHAR(50),
    threshold INTEGER DEFAULT 2,
    location VARCHAR(255),
    lot VARCHAR(255),
    batch VARCHAR(255),
    conditions VARCHAR(255),
    date_reception DATE,
    date_ouverture DATE,
    date_expiry DATE,
    status VARCHAR(50) DEFAULT 'Neuf',  -- Neuf, Ouvert, Proche péremption, Expiré
    notes TEXT,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    inventory_id UUID REFERENCES inventory(id) ON DELETE SET NULL,
    product_name VARCHAR(500),
    supplier VARCHAR(255),
    reference VARCHAR(255),
    quantity INTEGER DEFAULT 1,
    unit VARCHAR(50),
    unit_price DECIMAL(10,2),
    status VARCHAR(50) DEFAULT 'a_commander',  -- a_commander, en_cours, recu, retard, annule
    urgency VARCHAR(50),
    responsible VARCHAR(255),
    order_date DATE,
    delivery_date DATE,
    received_at TIMESTAMPTZ,
    link VARCHAR(1000),
    notes TEXT,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ─────────────────────────────────────────────────────────────
-- ANIMAL FACILITY — Extended Schema
-- ─────────────────────────────────────────────────────────────

CREATE TABLE animals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    animal_id VARCHAR(100),                -- Definitive ID (e.g. M-2024-001). Can be empty initially.
    tmp_id VARCHAR(100),                   -- Temporary ID for newborns before genotyping
    species VARCHAR(255) NOT NULL,
    sex VARCHAR(50),                       -- Mâle, Femelle, Inconnu
    genotype VARCHAR(500),
    lineage VARCHAR(255),                  -- C57BL/6, BALB/c…
    colony VARCHAR(255),
    generation VARCHAR(50),               -- F1, F2…
    cage VARCHAR(100),
    father VARCHAR(100),                  -- Father's animal_id (text reference)
    mother VARCHAR(100),                  -- Mother's animal_id (text reference)
    father_animal_id UUID REFERENCES animals(id) ON DELETE SET NULL,
    mother_animal_id UUID REFERENCES animals(id) ON DELETE SET NULL,
    litter_id UUID,                       -- FK set later (circular ref resolved by alter)
    dob_approx BOOLEAN DEFAULT FALSE,     -- Is the birth date approximate?
    birth_date DATE,
    entry_date DATE,
    -- Vital status
    status VARCHAR(50) DEFAULT 'Vivant',  -- Vivant, Euthanasié, Décédé, Transféré, Perdu, Exclu, Archivé
    -- Tracking status (workflow state)
    tracking_status VARCHAR(100) DEFAULT 'Disponible',
    -- Values: Nouveau-né, À sevrer, ID à attribuer, Sevré, À génotyper,
    --         Génotypage en cours, Génotype confirmé, Disponible, Réservé,
    --         En expérience, Suivi terminé
    usage VARCHAR(255),                   -- Last known usage type
    project VARCHAR(255),                 -- Associated project name
    notes TEXT,
    -- Team notes: [{time, author, uid, level, text, status}]  level: info/warning/critique  status: active/resolved
    team_notes JSONB DEFAULT '[]',
    -- History: [{event, date, author, comment}]
    history JSONB DEFAULT '[]',
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE matings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    male VARCHAR(100) NOT NULL,           -- animal_id or tmp_id
    female VARCHAR(100) NOT NULL,
    male_animal_id UUID REFERENCES animals(id) ON DELETE SET NULL,
    female_animal_id UUID REFERENCES animals(id) ON DELETE SET NULL,
    cage VARCHAR(100),
    start_date DATE,
    status VARCHAR(50) DEFAULT 'Actif',  -- Actif, En attente, Portée obtenue, Terminé
    notes TEXT,
    history JSONB DEFAULT '[]',
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE litters (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    mating_id UUID REFERENCES matings(id) ON DELETE SET NULL,
    dob DATE,
    dob_approx BOOLEAN DEFAULT FALSE,
    count INTEGER DEFAULT 0,
    cage VARCHAR(100),
    species VARCHAR(255),
    lineage VARCHAR(255),
    colony VARCHAR(255),
    generation VARCHAR(50),
    notes TEXT,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Close litter → animal circular reference
ALTER TABLE animals ADD CONSTRAINT fk_animals_litter
    FOREIGN KEY (litter_id) REFERENCES litters(id) ON DELETE SET NULL;

CREATE TABLE cohorts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    name VARCHAR(255) NOT NULL,
    project VARCHAR(255),
    type VARCHAR(255),
    goal TEXT,
    sex_criteria VARCHAR(50),             -- filter criterion: Mâle, Femelle, or empty (all)
    geno_criteria VARCHAR(255),           -- filter criterion: genotype string or empty
    status VARCHAR(50) DEFAULT 'Planifiée',  -- Planifiée, En cours, Terminée, Archivée
    history JSONB DEFAULT '[]',
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE cohort_animals (
    cohort_id UUID REFERENCES cohorts(id) ON DELETE CASCADE,
    animal_id UUID REFERENCES animals(id) ON DELETE CASCADE,
    added_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (cohort_id, animal_id)
);

-- ─────────────────────────────────────────────────────────────
-- ADMIN
-- ─────────────────────────────────────────────────────────────

CREATE TABLE admin_audit_log (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    admin_id    UUID REFERENCES users(id) ON DELETE SET NULL,
    action      VARCHAR(100) NOT NULL,  -- 'user.ban', 'user.impersonate', 'team.delete', 'team.plan_change', 'announcement.create', etc.
    target_type VARCHAR(50),            -- 'user', 'team', 'announcement'
    target_id   UUID,
    detail      JSONB DEFAULT '{}',     -- contextual info (old plan, reason, etc.)
    ip_address  VARCHAR(45),
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE system_announcements (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title        VARCHAR(255) NOT NULL,
    message      TEXT NOT NULL,
    level        VARCHAR(50) NOT NULL DEFAULT 'info',  -- info, warning, critical
    target_teams UUID[] DEFAULT '{}',                  -- empty = all teams
    expires_at   TIMESTAMPTZ,
    is_active    BOOLEAN NOT NULL DEFAULT true,
    created_by   UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at   TIMESTAMPTZ DEFAULT NOW()
);

-- ─────────────────────────────────────────────────────────────
-- ALERTS
-- ─────────────────────────────────────────────────────────────

CREATE TABLE alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    type VARCHAR(50) DEFAULT 'manual',     -- 'auto' or 'manual'
    alert_key VARCHAR(255),               -- deduplication key for auto-alerts (e.g. 'expiry_<inventory_id>')
    title VARCHAR(500),
    message TEXT NOT NULL,
    level VARCHAR(50) DEFAULT 'info',     -- info, warning, critical
    priority VARCHAR(50) DEFAULT 'medium', -- low, medium, high, critical
    category VARCHAR(100),               -- Stock, Expérience, Animal, Maintenance, Général
    source VARCHAR(100),                 -- inventaire, expérience, animalerie, protocole, équipe, commande
    destinations UUID[] DEFAULT '{}',    -- [] means whole team
    mentions UUID[] DEFAULT '{}',        -- users @mentioned in the message
    resolved BOOLEAN DEFAULT FALSE,
    resolved_at TIMESTAMPTZ,
    resolved_by UUID REFERENCES users(id) ON DELETE SET NULL,
    deadline DATE,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

---

## 5. CSS Design System

The exact CSS variables from the prototype. **Do not alter these values.**

```css
:root {
  /* Backgrounds */
  --bg: #070f1a;
  --surface: #0d1b2e;
  --surface2: #0f2035;
  --surface3: #142540;
  --navy: #0d1b2e;

  /* Brand colors */
  --cyan: #00d4ff;
  --cyan-dim: rgba(0, 212, 255, 0.12);
  --cyan-glow: rgba(0, 212, 255, 0.25);

  /* Status colors */
  --green: #00e676;
  --green-l: rgba(0, 230, 118, 0.12);
  --red: #ff4d6d;
  --red-l: rgba(255, 77, 109, 0.12);
  --orange: #ffab40;
  --orange-l: rgba(255, 171, 64, 0.12);
  --purple: #b388ff;
  --purple-l: rgba(179, 136, 255, 0.12);
  --blue: #00d4ff;           /* same as cyan in this design */
  --blue-l: rgba(0, 212, 255, 0.1);
  --yellow: #f5c400;
  --yellow-l: rgba(255, 200, 0, 0.15);

  /* Borders & Text */
  --border: rgba(0, 212, 255, 0.13);
  --border2: rgba(0, 212, 255, 0.22);
  --muted: #5c7fa0;
  --text: #c8dff4;
  --text2: #7a9cbf;
  --white: #fff;

  /* Layout */
  --sidebar: 240px;
  --topbar: 64px;
}
```

### Badge Mappings

| Badge class | Background | Color | Usage |
|------------|-----------|-------|-------|
| `.badge-green` | `var(--green-l)` | `var(--green)` | En cours, Neuf, Vivant, Terminée, Actif |
| `.badge-blue` | `var(--blue-l)` | `var(--cyan)` | PhD, espèce, En cours expé |
| `.badge-orange` | `var(--orange-l)` | `var(--orange)` | Technicien, Ouvert |
| `.badge-red` | `var(--red-l)` | `var(--red)` | Suspendue, Expiré, Euthanasié |
| `.badge-purple` | `var(--purple-l)` | `var(--purple)` | Postdoc, catégories inventaire |
| `.badge-yellow` | `var(--yellow-l)` | `var(--yellow)` | Proche péremption, Incident |
| `.badge-grey` | `rgba(255,255,255,.06)` | `#7a9cbf` | Default, Planifiée |

### Alert Level Borders

```css
.alert-item.critical { border-left: 4px solid var(--red); }
.alert-item.warning  { border-left: 4px solid var(--orange); }
.alert-item.info     { border-left: 4px solid var(--cyan); }
```

### Circuit Pattern Background (body::before)

```css
body::before {
  content: '';
  position: fixed;
  inset: 0;
  z-index: 0;
  pointer-events: none;
  background-image:
    linear-gradient(rgba(0, 212, 255, 0.03) 1px, transparent 1px),
    linear-gradient(90deg, rgba(0, 212, 255, 0.03) 1px, transparent 1px);
  background-size: 40px 40px;
}
```

---

## 6. Coding Conventions

### Python (Backend)
- Snake_case everywhere. Type hints on every function signature.
- Raise typed exceptions from `core/exceptions.py`, never raw `HTTPException` in routes.
- Async throughout — never use sync I/O in an async context.
- Route handlers are thin: receive request, call service/repo, return response. Nothing else.
- All DB queries go in `repositories/` — never in routes or services directly.
- Use `selectinload()` whenever a route returns related records — never let N+1 queries through.
- Always use `expire_on_commit=False` on async sessions.
- See Section 11 for full backend architecture patterns.

### Vue / Nuxt (Frontend)
- `<script setup lang="ts">` on every component. No Options API.
- PascalCase components, kebab-case file names for pages.
- `<style scoped>` on every component. No global styles except in `main.css`.
- Global state → Pinia store. Reusable UI logic → composable. Never confuse the two.
- Emit events up, pass props down. No $parent access.
- `defineEmits` and `defineProps` with explicit TypeScript types always.
- `readonly()` on state returned from stores — mutations only via actions.
- See Section 12 for full frontend architecture patterns.

### Pinia Stores
- Setup store syntax (function) always — never options syntax.
- `use{Module}Store` naming convention.
- Use `shallowRef` for large arrays (animals, inventory) — Vue only tracks reference.
- Actions are `async` functions that call `$fetch` and update state. No direct state mutation from outside.

### API Calls
- All API calls go through the `$api` plugin (configured in `plugins/api.ts`) — auto-attaches JWT, handles 401 refresh.
- In event handlers: use `$fetch` directly (it's tree-shakeable and cancellable).
- For SSR page data: use `useAsyncData` with a unique key.
- Always pass the generic type to `$fetch<T>()` — never untyped API calls.

### Commits (Conventional Commits)
- `feat:` new feature
- `fix:` bug fix
- `refactor:` code restructure
- `chore:` build/deps/config
- `docs:` documentation only
- `test:` test changes only
- `perf:` performance improvement
- `style:` CSS/formatting changes

### Branches
- `feature/{name}` → PR → merge to `main`. Always branch from latest `main`.
- Branch names match this guide's branch numbers (e.g., `feature/auth-backend`).

### i18n Rule
- **NEVER modify key names** — only values.
- All user-visible text goes through `t()`. No hardcoded French or English strings in templates.

---

## 7. API Design Principles

### Versioning
All endpoints are prefixed `/api/` (no version suffix yet — v2 will be `/api/v2/` when needed).

### Response Shapes
- Success: return the resource directly (not wrapped in `{data: ...}`).
- Paginated lists: `{items: [...], total: N, page: N, pages: N, limit: N}`.
- Errors: `{detail: "French error message"}` — FastAPI default.

### HTTP Status Codes
- `200` — Success (GET, PATCH, DELETE returning data)
- `201` — Created (POST creating a resource)
- `204` — No content (DELETE with no body)
- `400` — Validation error (bad input)
- `401` — Not authenticated
- `403` — Authenticated but not authorized (wrong team, not PI, etc.)
- `404` — Resource not found
- `409` — Conflict (duplicate email, etc.)
- `422` — Pydantic validation error (FastAPI auto)

### Team Isolation
Every resource belongs to a team. **Every query MUST filter by `team_id`** using `get_current_user`'s resolved team. Never return data from another team. This is enforced at the service layer, not just the route.

### Pagination
Default: `page=1, limit=20`. Max limit: `100`. Enforce with `min=1, max=100` on query params.

---

## 8. Security Checklist

Every developer must verify before merging:

- [ ] All endpoints require auth (except `/api/auth/login`, `/api/auth/register`, `/api/health`)
- [ ] All queries filter by `team_id` from the authenticated user
- [ ] File uploads validate extension AND content-type (mime sniffing)
- [ ] File size enforced server-side (50 MB max for regular files, 5 MB for photos)
- [ ] JWT tokens have short expiry (access: 60 min, refresh: 7 days)
- [ ] Refresh token rotation — old token deleted when new one issued
- [ ] Rate limiting on `/api/auth/login` and `/api/auth/register` (5 req/min via `slowapi`)
- [ ] No SQL injection possible (using ORM parameterized queries only)
- [ ] No path traversal in MinIO keys (validate key format server-side)
- [ ] CORS restricted to production domain in prod (not `*`)
- [ ] bcrypt used for all password hashing (cost factor ≥ 12)
- [ ] Sensitive fields never logged (passwords, tokens)
- [ ] WebSocket auth validated on connect (JWT query param), not just on handshake
- [ ] @mention alerts: validate mentioned UIDs belong to the same team

---

## 9. Testing Strategy

### Backend Tests (pytest)
- **Unit tests:** Pure Python functions (status calculation, auto-fill logic, alert deduplication)
- **Integration tests:** Full request/response cycle via `httpx.AsyncClient` with real test DB
- **Test DB:** PostgreSQL in Docker with `NullPool` and sync bootstrap (see conftest.py)
- **Test data:** `factory-boy` library — see `tests/factories.py` and Section 11.10
- **Fixtures:** `client` (unauthenticated), `authenticated_client`, `admin_client` (with `is_admin=true`)
- **Mocking:** Use `unittest.mock.AsyncMock` + `patch` for MinIO and Redis — never hit real services in tests
- **Coverage target:** ≥ 80% on all `app/api/`, `app/services/`, `app/repositories/` code
- Run with: `make test`
- Add `factory-boy` to `requirements.txt`

### Frontend Tests
- **E2E:** Not required initially. Add Playwright when team size grows.
- **Component:** Not required initially. Manual testing against dev server is the standard.

### Test Naming Convention
```python
async def test_{resource}_{action}_{expected_outcome}(client):
    # Example: test_experiment_create_success
    # Example: test_experiment_create_wrong_team  
    # Example: test_inventory_low_stock_alert_generated
```

### What to Test Per Branch
- Every new endpoint must have at minimum: success case, auth error (401), and wrong team isolation test.
- State-changing endpoints additionally need: invalid input case.

---

## 10. Monitoring & Observability

### Logging
- Use Python `logging` module (not `print`).
- Log format: `%(asctime)s | %(levelname)s | %(name)s | %(message)s`
- Level: `INFO` in prod, `DEBUG` in dev.
- Log every request with response time in a middleware.
- Never log passwords, tokens, or personal data.

### Health Endpoints
- `GET /api/health` — returns `{"status": "ok", "db": "ok", "redis": "ok", "minio": "ok"}`
- Checks each dependency. Returns 503 if any is down.

### Error Tracking (Sentry)
- Initialize Sentry SDK in `main.py` using `SENTRY_DSN` env var.
- Capture all unhandled exceptions.
- Set user context in Sentry on authenticated requests.
- Ignore 401/404 errors (expected).

---

## 11. Backend Architecture Patterns

> These patterns apply to every branch. Read before writing any backend code.

### 11.1 Layered Architecture

The backend follows a strict 3-layer architecture. **Route handlers are thin** — they only handle HTTP concerns. Business logic lives in services. Data access lives in repositories.

```
Request → Router (HTTP) → Service (Business Logic) → Repository (DB) → SQLAlchemy
```

Updated backend structure:

```
backend/app/
├── api/              # Routers — HTTP in/out, call services, return responses
├── models/           # SQLAlchemy ORM models
├── schemas/          # Pydantic input/output schemas (separate Input vs Output)
├── services/         # Business logic — orchestrates repos, calls Redis, MinIO
├── repositories/     # Data access — ALL SQLAlchemy queries live here
│   ├── base.py       # Generic CRUD base class
│   ├── experiment_repo.py
│   ├── inventory_repo.py
│   ├── animal_repo.py
│   └── ...
└── core/
    ├── config.py
    ├── database.py
    ├── security.py
    ├── deps.py
    ├── exceptions.py   # Custom exception hierarchy (NEW)
    └── middleware.py   # Request-ID, timing, structured logging (NEW)
```

### 11.2 Repository Pattern

**`repositories/base.py`** — Generic CRUD used by all domain repos:

```python
from typing import Generic, TypeVar, Any
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

T = TypeVar('T')

class BaseRepository(Generic[T]):
    def __init__(self, model: type[T], db: AsyncSession):
        self.model = model
        self.db = db

    async def get_by_id(self, id: Any) -> T | None:
        return await self.db.get(self.model, id)

    async def list(
        self, skip: int = 0, limit: int = 20, **filters
    ) -> tuple[list[T], int]:
        query = select(self.model)
        for key, value in filters.items():
            if value is not None and hasattr(self.model, key):
                query = query.where(getattr(self.model, key) == value)
        total = await self.db.scalar(
            select(func.count()).select_from(query.subquery())
        )
        result = await self.db.execute(query.offset(skip).limit(limit))
        return result.scalars().all(), total or 0

    async def create(self, data: dict) -> T:
        obj = self.model(**data)
        self.db.add(obj)
        await self.db.flush()
        return obj

    async def update(self, id: Any, data: dict) -> T | None:
        obj = await self.get_by_id(id)
        if not obj:
            return None
        for key, value in data.items():
            setattr(obj, key, value)
        self.db.add(obj)
        await self.db.flush()
        return obj

    async def delete(self, id: Any) -> bool:
        obj = await self.get_by_id(id)
        if not obj:
            return False
        await self.db.delete(obj)
        await self.db.flush()
        return True
```

**Domain-specific repos** add complex queries on top:

```python
# repositories/experiment_repo.py
from sqlalchemy import select, and_, or_, func
from sqlalchemy.orm import selectinload
from app.models.experiment import Experiment
from app.models.exp_step import ExpStep

class ExperimentRepository(BaseRepository[Experiment]):
    def __init__(self, db: AsyncSession):
        super().__init__(Experiment, db)

    async def list_for_team(
        self, team_id: str, project_id: str | None, status: str | None,
        search: str | None, skip: int, limit: int
    ) -> tuple[list[Experiment], int]:
        # Always filter by team first
        query = select(Experiment).where(Experiment.team_id == team_id)
        if project_id:
            query = query.where(Experiment.project_id == project_id)
        if status:
            query = query.where(Experiment.status == status)
        if search:
            query = query.where(
                or_(
                    Experiment.title.ilike(f'%{search}%'),
                    Experiment.type.ilike(f'%{search}%'),
                )
            )
        total = await self.db.scalar(
            select(func.count()).select_from(query.subquery())
        )
        result = await self.db.execute(
            query.order_by(Experiment.created_at.desc()).offset(skip).limit(limit)
        )
        return result.scalars().all(), total or 0

    async def get_with_steps_and_notes(
        self, exp_id: str, team_id: str
    ) -> Experiment | None:
        # selectinload prevents N+1 queries
        stmt = (
            select(Experiment)
            .where(
                and_(Experiment.id == exp_id, Experiment.team_id == team_id)
            )
            .options(
                selectinload(Experiment.steps),
                selectinload(Experiment.notes),
                selectinload(Experiment.files),
            )
        )
        result = await self.db.execute(stmt)
        return result.unique().scalar_one_or_none()
```

**Dependency injection** — repos created per-request via `Depends`:

```python
# core/deps.py
async def get_experiment_repo(db: AsyncSession = Depends(get_db)) -> ExperimentRepository:
    return ExperimentRepository(db)

# In route:
@router.get("/{id}")
async def get_experiment(
    id: UUID,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    current_user: User = Depends(get_current_user),
):
    exp = await repo.get_with_steps_and_notes(str(id), str(current_user.team_id))
    if not exp:
        raise ResourceNotFoundException("Expérience")
    return ExperimentDetailResponse.model_validate(exp)
```

### 11.3 Unit of Work (for multi-table transactions)

Use when a single business operation touches multiple tables atomically:

```python
# core/unit_of_work.py
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.experiment_repo import ExperimentRepository
from app.repositories.inventory_repo import InventoryRepository

class UnitOfWork:
    def __init__(self, db: AsyncSession):
        self.db = db
        self._experiments: ExperimentRepository | None = None
        self._inventory: InventoryRepository | None = None

    @property
    def experiments(self) -> ExperimentRepository:
        if not self._experiments:
            self._experiments = ExperimentRepository(self.db)
        return self._experiments

    @property
    def inventory(self) -> InventoryRepository:
        if not self._inventory:
            self._inventory = InventoryRepository(self.db)
        return self._inventory

    async def commit(self):
        await self.db.commit()

    async def rollback(self):
        await self.db.rollback()

# Usage in service:
class ExperimentService:
    async def create_with_steps(self, uow: UnitOfWork, data: dict, steps: list) -> Experiment:
        try:
            exp = await uow.experiments.create(data)
            for i, step in enumerate(steps):
                await uow.experiments.add_step(exp.id, {**step, 'step_order': i})
            await uow.commit()
            return exp
        except Exception:
            await uow.rollback()
            raise
```

### 11.4 Custom Exception Hierarchy

Never raise raw `HTTPException` in routes — use typed exceptions from `core/exceptions.py`:

```python
# core/exceptions.py
from fastapi import HTTPException, status

class NotaBeneException(HTTPException):
    pass

class AuthenticationException(NotaBeneException):
    def __init__(self, detail: str = "Non authentifié."):
        super().__init__(401, detail, headers={"WWW-Authenticate": "Bearer"})

class AuthorizationException(NotaBeneException):
    def __init__(self, detail: str = "Accès refusé."):
        super().__init__(403, detail)

class ResourceNotFoundException(NotaBeneException):
    def __init__(self, resource: str = "Ressource"):
        super().__init__(404, f"{resource} introuvable.")

class ConflictException(NotaBeneException):
    def __init__(self, detail: str):
        super().__init__(409, detail)

class SuspendedAccountException(AuthorizationException):
    def __init__(self):
        super().__init__("Compte suspendu. Contactez l'administrateur.")
```

### 11.5 Middleware — Request-ID, Timing, Structured Logging

```python
# core/middleware.py
import logging
import time
import uuid
from contextvars import ContextVar
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

request_id_var: ContextVar[str] = ContextVar('request_id', default='')
logger = logging.getLogger(__name__)

class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        rid = request.headers.get('X-Request-ID', str(uuid.uuid4()))
        request_id_var.set(rid)
        response = await call_next(request)
        response.headers['X-Request-ID'] = rid
        return response

class TimingMiddleware(BaseHTTPMiddleware):
    SKIP_PATHS = {'/api/health', '/docs', '/openapi.json'}

    async def dispatch(self, request: Request, call_next):
        if request.url.path in self.SKIP_PATHS:
            return await call_next(request)

        start = time.perf_counter()
        rid = request_id_var.get()
        response = await call_next(request)
        ms = (time.perf_counter() - start) * 1000

        level = logging.WARNING if ms > 1000 else logging.INFO
        logger.log(
            level,
            f"rid={rid} method={request.method} path={request.url.path} "
            f"status={response.status_code} ms={ms:.1f}"
        )
        return response

# Apply in main.py (order matters — outermost first):
app.add_middleware(TimingMiddleware)
app.add_middleware(RequestIDMiddleware)
```

### 11.6 Lifespan Events (modern pattern)

Replace `@app.on_event` (deprecated) with the `asynccontextmanager` lifespan:

```python
# main.py
from contextlib import asynccontextmanager
import redis.asyncio as aioredis

@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── STARTUP ────────────────────────────────────────────────
    redis_client = await aioredis.from_url(
        settings.REDIS_URL, encoding="utf8", decode_responses=True
    )
    app.state.redis = redis_client

    minio_service = MinIOService()
    await minio_service.ensure_bucket()
    app.state.minio = minio_service

    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    scheduler = AsyncIOScheduler()
    scheduler.add_job(run_alert_engine, 'interval', hours=6, id='alerts')
    scheduler.start()
    app.state.scheduler = scheduler

    logger.info("NotaBene API startup complete")
    yield  # App runs

    # ── SHUTDOWN ───────────────────────────────────────────────
    scheduler.shutdown(wait=False)
    await redis_client.aclose()
    logger.info("NotaBene API shutdown complete")

app = FastAPI(title="NotaBene API", version="1.0.0", lifespan=lifespan)
```

### 11.7 Pydantic v2 Schema Patterns

**Always split Input / Output schemas.** Never reuse the same model for both:

```python
# schemas/experiment.py
from pydantic import BaseModel, Field, field_validator, computed_field, ConfigDict
from datetime import datetime
from uuid import UUID

# ── INPUT (strict validation) ──────────────────────────────────
class ExperimentCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    type: str
    goal: str | None = None
    tags: list[str] = Field(default_factory=list)
    project_id: UUID | None = None
    steps: list[dict] = Field(default_factory=list)

    @field_validator('tags', mode='before')
    @classmethod
    def normalize_tags(cls, v: list) -> list:
        return [t.strip().lower() for t in v if t.strip()][:20]

    @field_validator('title')
    @classmethod
    def clean_title(cls, v: str) -> str:
        return ' '.join(v.split())

class ExperimentUpdate(BaseModel):
    title: str | None = None
    type: str | None = None
    goal: str | None = None
    status: str | None = None
    tags: list[str] | None = None

# ── OUTPUT (lean list response) ────────────────────────────────
class ExperimentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    title: str
    type: str | None
    status: str
    project_id: UUID | None
    tags: list[str]
    created_at: datetime
    steps_total: int = 0
    steps_done: int = 0

# ── OUTPUT (full detail) ───────────────────────────────────────
class ExperimentDetailOut(ExperimentOut):
    goal: str | None
    readout: str | None
    description: str | None
    steps: list['StepOut']
    notes: list['NoteOut']
```

**Use `computed_field` for derived properties** (avoids duplicate logic):

```python
class InventoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    name: str
    quantity: int
    threshold: int
    date_expiry: date | None = None
    date_ouverture: date | None = None

    @computed_field
    @property
    def status(self) -> str:
        if self.date_expiry:
            days = (self.date_expiry - date.today()).days
            if days < 0: return "Expiré"
            if days <= 14: return "Proche péremption"
        if self.date_ouverture: return "Ouvert"
        return "Neuf"

    @computed_field
    @property
    def is_low_stock(self) -> bool:
        return self.quantity <= self.threshold
```

### 11.8 SQLAlchemy Async — Production Rules

**Rule 1: Always use `selectinload` to prevent N+1 queries.**
```python
# BAD: N+1 — separate query per experiment
exps = (await db.execute(select(Experiment))).scalars().all()
for e in exps: steps = e.steps  # N extra queries!

# GOOD: 2 queries total
stmt = select(Experiment).options(selectinload(Experiment.steps))
exps = (await db.execute(stmt)).scalars().all()
```

**Rule 2: Use `bulk_insert_mappings` for imports (100+ rows).**
```python
items_data = [{'team_id': tid, 'name': row['name'], ...} for row in rows]
db.bulk_insert_mappings(Inventory, items_data)
await db.flush()
```

**Rule 3: Use `update()` statement for mass updates (never loop).**
```python
from sqlalchemy import update
stmt = update(Inventory).where(
    Inventory.date_expiry < date.today()
).values(status="Expiré")
await db.execute(stmt)
```

**Rule 4: Connection pool settings.**
```python
# Dev
engine = create_async_engine(DATABASE_URL, echo=True, pool_size=5, max_overflow=10)
# Prod
engine = create_async_engine(
    DATABASE_URL, echo=False, pool_size=20, max_overflow=40,
    pool_pre_ping=True, pool_recycle=3600
)
# Tests — always NullPool
engine = create_async_engine(TEST_URL, poolclass=NullPool)
```

**Rule 5: `begin_nested()` for nested operations that can partially fail.**
```python
async def update_exp_and_sync_inventory(exp_id, exp_data, product_deltas):
    exp = await uow.experiments.update(exp_id, exp_data)
    try:
        async with uow.db.begin_nested():  # savepoint
            for prod_id, delta in product_deltas.items():
                await uow.inventory.adjust_qty(prod_id, delta)
    except Exception:
        logger.warning(f"Inventory sync failed for exp {exp_id} — exp update kept")
    await uow.commit()
    return exp
```

### 11.9 Redis Caching Pattern

```python
# services/cache_service.py
import json
import redis.asyncio as aioredis

class CacheService:
    def __init__(self, redis: aioredis.Redis):
        self._r = redis

    async def get(self, key: str) -> dict | None:
        raw = await self._r.get(key)
        return json.loads(raw) if raw else None

    async def set(self, key: str, value: dict, ttl: int = 300):
        await self._r.setex(key, ttl, json.dumps(value, default=str))

    async def delete(self, key: str):
        await self._r.delete(key)

    async def invalidate_prefix(self, prefix: str):
        # Delete all keys matching a prefix (use sparingly)
        async for key in self._r.scan_iter(f"{prefix}:*"):
            await self._r.delete(key)

# Usage in services:
class DashboardService:
    async def get_stats(self, team_id: str, cache: CacheService) -> dict:
        key = f"stats:{team_id}"
        cached = await cache.get(key)
        if cached:
            return cached
        stats = await self._compute_stats(team_id)
        await cache.set(key, stats, ttl=60)  # 1-min cache for stats
        return stats

# Cache invalidation on writes:
async def create_experiment(team_id: str, data: dict, cache: CacheService) -> Experiment:
    exp = await uow.experiments.create({**data, 'team_id': team_id})
    await uow.commit()
    await cache.invalidate_prefix(f"stats:{team_id}")  # Bust dashboard cache
    return exp
```

### 11.10 Testing: Factory Pattern for Test Data

Add `factory-boy` to `requirements.txt`. Create `tests/factories.py`:

```python
# tests/factories.py
import factory
from datetime import datetime, timezone
from uuid import uuid4
from app.models.user import User
from app.models.team import Team
from app.models.experiment import Experiment
from app.core.security import hash_password

class TeamFactory(factory.Factory):
    class Meta: model = Team
    id = factory.LazyFunction(uuid4)
    name = factory.Sequence(lambda n: f"Lab {n}")
    invite_code = factory.Sequence(lambda n: f"CODE{n:02d}")
    plan = "free"

class UserFactory(factory.Factory):
    class Meta: model = User
    id = factory.LazyFunction(uuid4)
    email = factory.Sequence(lambda n: f"user{n}@test.com")
    name = factory.Sequence(lambda n: f"User {n}")
    role = "Chercheur"
    hashed_password = factory.LazyFunction(lambda: hash_password("password123"))
    is_admin = False
    is_active = True

class ExperimentFactory(factory.Factory):
    class Meta: model = Experiment
    id = factory.LazyFunction(uuid4)
    title = factory.Sequence(lambda n: f"Experiment {n}")
    type = "Western Blot"
    status = "En cours"

# Usage in conftest.py:
@pytest_asyncio.fixture
async def team(db):
    t = TeamFactory()
    db.add(t)
    await db.flush()
    return t

@pytest_asyncio.fixture
async def user(db, team):
    u = UserFactory(team_id=team.id)
    db.add(u)
    await db.flush()
    return u
```

---

## 12. Frontend Architecture Patterns

> These patterns apply to every branch with frontend work. Read before writing any Vue/Nuxt code.

### 12.1 useFetch vs useAsyncData — Decision Rule

```
Initial page data that should SSR?    → useAsyncData (gives you the key for caching)
Simple GET in a component/composable? → useFetch
POST / PUT / DELETE?                  → $fetch (directly, in event handlers)
Background polling?                   → useFetch with { server: false, immediate: false }
```

```typescript
// ✅ Initial page data — SSR + cache key
const { data: experiments } = await useAsyncData(
  'experiments-list',                      // Cache key for deduplication
  () => $fetch('/api/experiments'),
  { server: true, watch: [projectFilter] } // Re-fetch when filter changes
)

// ✅ User-triggered action — direct $fetch
async function addNote(text: string) {
  const note = await $fetch(`/api/experiments/${id}/notes`, {
    method: 'POST', body: { text }
  })
  notes.value.push(note) // Optimistic: update local state
}

// ✅ Background poll (alerts badge)
const { data: alertCount, refresh: refreshAlerts } = useFetch(
  '/api/alerts/count',
  { server: false, immediate: false }
)
onMounted(() => {
  refreshAlerts()
  setInterval(refreshAlerts, 30_000) // Poll every 30s
})
```

**Always fetch in parallel when possible:**

```typescript
// ✅ Both requests fire simultaneously
const [teamData, dashStats] = await Promise.all([
  $fetch('/api/teams/me'),
  $fetch('/api/dashboard/stats')
])

// ❌ Sequential — blocks render for no reason
const teamData = await $fetch('/api/teams/me')
const dashStats = await $fetch('/api/dashboard/stats')
```

### 12.2 Pinia — Setup Store Pattern (preferred)

Always use setup stores (function syntax). Options stores are legacy.

```typescript
// stores/experiments.ts
export const useExperimentsStore = defineStore('experiments', () => {
  // ── STATE ───────────────────────────────────────────────────
  // Use shallowRef for large arrays — only tracks array reference, not deep properties
  const experiments = shallowRef<Experiment[]>([])
  const current = ref<ExperimentDetail | null>(null)
  const loading = ref(false)
  const filters = reactive({
    projectId: null as string | null,
    status: null as string | null,
    search: ''
  })

  // ── COMPUTED ────────────────────────────────────────────────
  const filtered = computed(() =>
    experiments.value.filter(e => {
      if (filters.projectId && e.project_id !== filters.projectId) return false
      if (filters.status && e.status !== filters.status) return false
      if (filters.search && !e.title.toLowerCase().includes(filters.search)) return false
      return true
    })
  )
  const inProgressCount = computed(() =>
    experiments.value.filter(e => e.status === 'En cours').length
  )

  // ── ACTIONS ─────────────────────────────────────────────────
  async function fetch() {
    loading.value = true
    try {
      const data = await $fetch<{ items: Experiment[] }>('/api/experiments')
      experiments.value = data.items  // New reference triggers shallowRef reactivity
    } finally {
      loading.value = false
    }
  }

  async function create(payload: ExperimentCreate): Promise<Experiment> {
    const exp = await $fetch<Experiment>('/api/experiments', { method: 'POST', body: payload })
    experiments.value = [exp, ...experiments.value]  // Prepend
    return exp
  }

  async function update(id: string, payload: Partial<Experiment>): Promise<void> {
    const updated = await $fetch<Experiment>(`/api/experiments/${id}`, {
      method: 'PATCH', body: payload
    })
    experiments.value = experiments.value.map(e => e.id === id ? updated : e)
    if (current.value?.id === id) current.value = { ...current.value, ...updated }
  }

  async function remove(id: string): Promise<void> {
    await $fetch(`/api/experiments/${id}`, { method: 'DELETE' })
    experiments.value = experiments.value.filter(e => e.id !== id)
  }

  return {
    experiments: readonly(experiments),
    current, loading, filters,
    filtered, inProgressCount,
    fetch, create, update, remove
  }
})
```

### 12.3 Composables — When to Use vs When Not To

**Use composables for:** reusable UI logic, feature-specific async logic shared across 2+ components.

**Do NOT use composables for:** global app state (use stores instead).

```typescript
// ✅ COMPOSABLE — shared UI logic (pagination, no global state)
// composables/usePagination.ts
export const usePagination = (total: Ref<number>, perPage = 20) => {
  const page = ref(1)
  const pages = computed(() => Math.ceil(total.value / perPage))
  const offset = computed(() => (page.value - 1) * perPage)
  const goTo = (n: number) => { page.value = Math.max(1, Math.min(n, pages.value)) }
  return { page, pages, offset, goTo }
}

// ✅ COMPOSABLE — Web Speech API (no global state needed)
// composables/useSpeechRecognition.ts
export const useSpeechRecognition = (onResult: (text: string) => void) => {
  const listening = ref(false)
  let recognition: SpeechRecognition | null = null

  const start = () => {
    if (!('SpeechRecognition' in window) && !('webkitSpeechRecognition' in window)) return
    recognition = new (window.SpeechRecognition || window.webkitSpeechRecognition)()
    recognition.lang = 'fr-FR'
    recognition.continuous = true
    recognition.interimResults = true
    recognition.onresult = (e) => {
      const transcript = Array.from(e.results)
        .map(r => r[0].transcript).join('')
      onResult(transcript)
    }
    recognition.start()
    listening.value = true
  }

  const stop = () => { recognition?.stop(); listening.value = false }
  onUnmounted(stop)
  return { listening, start, stop }
}

// ❌ ANTI-PATTERN — global state in a composable (each call gets a NEW ref)
export const useAuthBad = () => {
  const user = ref(null) // NOT shared between components!
  return { user }
}
// ✅ Use a Pinia store instead — it's a singleton
```

### 12.4 Abort Controllers for Route Navigation

Cancel in-flight requests when the user navigates away:

```typescript
// composables/useAbortableFetch.ts
export const useAbortableFetch = <T>(url: Ref<string> | string) => {
  const data = ref<T | null>(null)
  const loading = ref(false)
  let controller: AbortController | null = null

  const execute = async () => {
    controller?.abort()                  // Cancel previous
    controller = new AbortController()
    loading.value = true
    try {
      data.value = await $fetch<T>(toValue(url), { signal: controller.signal })
    } catch (e: any) {
      if (e.name !== 'AbortError') throw e
    } finally {
      loading.value = false
    }
  }

  onUnmounted(() => controller?.abort()) // Always cancel on unmount
  return { data, loading, execute }
}
```

### 12.5 Optimistic Updates

For actions where latency matters (step toggle, status change, resolve alert):

```typescript
// Pattern: snapshot → update immediately → sync server → rollback on error
async function toggleStep(stepId: string, completed: boolean) {
  // 1. Snapshot
  const original = current.value?.steps.find(s => s.id === stepId)
  if (!original) return

  // 2. Optimistic update (immediate UI feedback)
  original.completed = completed

  try {
    // 3. Server sync
    await $fetch(`/api/experiments/${expId}/steps/${stepId}/toggle`, {
      method: 'PATCH'
    })
  } catch {
    // 4. Rollback
    original.completed = !completed
    toast.error('Erreur lors de la mise à jour')
  }
}
```

### 12.6 Request Retry with Exponential Backoff

For non-critical background operations (alert polling, dashboard stats):

```typescript
// composables/useRetry.ts
export const withRetry = async <T>(
  fn: () => Promise<T>,
  { attempts = 3, delayMs = 500 } = {}
): Promise<T> => {
  let lastErr: unknown
  for (let i = 0; i < attempts; i++) {
    try {
      return await fn()
    } catch (e) {
      lastErr = e
      if (i < attempts - 1) {
        await new Promise(r => setTimeout(r, delayMs * 2 ** i))
      }
    }
  }
  throw lastErr
}

// Usage
const stats = await withRetry(() => $fetch('/api/dashboard/stats'), { attempts: 3 })
```

### 12.7 Performance — Large Lists

For the animal registry (can be 1,000+ animals) and inventory (can be 500+ items):

```typescript
// ✅ shallowRef for large arrays — Vue doesn't track nested property changes
const animals = shallowRef<Animal[]>([])

// When updating a single animal, replace the whole array reference:
function updateAnimal(updated: Animal) {
  animals.value = animals.value.map(a => a.id === updated.id ? updated : a)
}

// ✅ v-memo to skip re-render when only unrelated fields change
// In template (AnimalRow.vue):
// <AnimalRow v-memo="[animal.id, animal.status, animal.tracking_status]" ...>

// ✅ defineAsyncComponent for code splitting on heavy tabs
const AnimalStatsView = defineAsyncComponent({
  loader: () => import('~/components/animals/AnimalStatsView.vue'),
  delay: 150  // Show fallback after 150ms
})

// ✅ Virtual scrolling for 1000+ items (add vue-virtual-scroller to package.json)
// In animals.vue (Registre tab):
// <RecycleScroller :items="animals" :item-size="64" key-field="id" v-slot="{ item }">
//   <AnimalRow :animal="item" />
// </RecycleScroller>
```

### 12.8 SSR Hydration — Rules to Avoid Mismatches

```typescript
// ❌ WRONG — time differs between server and client render
const now = new Date().toLocaleString('fr-BE')  // Mismatch!

// ✅ CORRECT — render on client only
const displayTime = ref<string | null>(null)
onMounted(() => { displayTime.value = new Date().toLocaleString('fr-BE') })

// ❌ WRONG — localStorage doesn't exist on server
const lang = localStorage.getItem('notabene_lang')

// ✅ CORRECT — guard with process.client
const lang = process.client ? localStorage.getItem('notabene_lang') : 'fr'

// ❌ WRONG — window access in setup
const width = window.innerWidth

// ✅ CORRECT — composable with SSR guard
export const useWindowWidth = () => {
  const width = ref(0)
  onMounted(() => {
    width.value = window.innerWidth
    window.addEventListener('resize', () => { width.value = window.innerWidth })
  })
  return width
}
```

### 12.9 TypeScript — Strict Mode + Central Types

**`tsconfig.json`** — always strict:

```json
{
  "compilerOptions": {
    "strict": true,
    "noImplicitAny": true,
    "strictNullChecks": true,
    "noImplicitReturns": true,
    "noFallthroughCasesInSwitch": true,
    "noUncheckedIndexedAccess": true
  }
}
```

**`types/index.ts`** — single source of truth for all interfaces (mirrors backend Pydantic schemas):

```typescript
// types/index.ts
export interface User {
  id: string
  email: string
  name: string
  role: string
  lab: string | null
  team_id: string | null
  is_admin: boolean
  is_active: boolean
  created_at: string
}

export interface Team {
  id: string
  name: string
  invite_code: string
  plan: 'free' | 'pro' | 'enterprise'
  is_active: boolean
  last_activity_at: string | null
  created_at: string
}

export interface Experiment {
  id: string
  team_id: string
  project_id: string | null
  title: string
  type: string | null
  status: 'Planifiée' | 'En cours' | 'Terminée' | 'Suspendue'
  tags: string[]
  steps_total: number
  steps_done: number
  created_at: string
  updated_at: string
}

// ...one interface per API resource
```

**`$fetch` typing** — always pass the generic:

```typescript
// ✅ Typed
const exp = await $fetch<Experiment>(`/api/experiments/${id}`)
const list = await $fetch<{ items: Experiment[], total: number }>('/api/experiments')

// ❌ Untyped — TypeScript can't help you
const data = await $fetch('/api/experiments')
```

### 12.10 Error Handling Pattern (Global)

```typescript
// plugins/api.ts
export default defineNuxtPlugin(() => {
  const auth = useAuthStore()
  const toast = useToast()

  const api = $fetch.create({
    baseURL: useRuntimeConfig().public.apiBase,
    onRequest({ options }) {
      if (auth.accessToken) {
        options.headers = {
          ...options.headers,
          Authorization: `Bearer ${auth.accessToken}`
        }
      }
    },
    async onResponseError({ response }) {
      if (response.status === 401) {
        try {
          await auth.refreshToken()
          // Retry is handled by caller
        } catch {
          await auth.logout()
          navigateTo('/auth')
        }
      } else if (response.status === 403) {
        toast.error('Accès refusé')
      } else if (response.status >= 500) {
        toast.error('Erreur serveur — réessayez dans quelques instants')
      }
    }
  })

  return { provide: { api } }
})
```

### 12.11 WebSocket Composable (auto-reconnect)

```typescript
// composables/useWebSocket.ts
export const useWebSocket = (roomKey: Ref<string> | string) => {
  const { accessToken } = useAuthStore()
  const messages = ref<any[]>([])
  let ws: WebSocket | null = null
  let reconnectTimer: ReturnType<typeof setTimeout> | null = null
  let reconnectDelay = 1000
  const MAX_DELAY = 30_000

  const connect = () => {
    const url = `${useRuntimeConfig().public.wsBase}/ws/${toValue(roomKey)}?token=${accessToken}`
    ws = new WebSocket(url)

    ws.onmessage = (e) => {
      const msg = JSON.parse(e.data)
      messages.value = [msg, ...messages.value].slice(0, 200) // Keep last 200
    }

    ws.onclose = () => {
      reconnectTimer = setTimeout(() => {
        reconnectDelay = Math.min(reconnectDelay * 2, MAX_DELAY)
        connect()
      }, reconnectDelay)
    }

    ws.onopen = () => { reconnectDelay = 1000 } // Reset backoff on success
  }

  onMounted(connect)
  onUnmounted(() => {
    if (reconnectTimer) clearTimeout(reconnectTimer)
    ws?.close(1000, 'unmounted')
  })

  const send = (data: object) => {
    if (ws?.readyState === WebSocket.OPEN) ws.send(JSON.stringify(data))
  }

  return { messages: readonly(messages), send }
}
```

---

## 13. Development Branches — Ultra-Detailed Specifications

> Each branch is a complete implementation spec. Dependencies are strict — follow the order. The prototype HTML is the source of truth for UX; this guide is the source of truth for the new architecture.

---

### ✅ BRANCH 0: `feature/infra-docker`
**Depends on:** nothing
**Goal:** `make dev` starts all 6 services, all healthy.

#### Files to create:

**`docker/docker-compose.yml`** — 6 services:
- `postgres` — `postgres:16-alpine`, volume `postgres_data`, healthcheck `pg_isready -U $POSTGRES_USER`
- `redis` — `redis:7-alpine`, command `redis-server --appendonly yes`, healthcheck `redis-cli ping`
- `minio` — `minio/minio:latest`, command `server /data --console-address ":9001"`, healthcheck `curl -f http://localhost:9000/minio/health/live`
- `backend` — build `../backend/Dockerfile`, depends_on postgres+redis+minio (service_healthy), env_file `../.env`
- `frontend` — build `../frontend/Dockerfile`, depends_on backend, env_file `../.env`
- All on network `notabene_net`

**`docker/docker-compose.prod.yml`** — Same but with Traefik labels:
- `backend`: `Host(\`${DOMAIN}\`) && PathPrefix(\`/api\`)`, entrypoint `websecure`, certresolver `letsencrypt`
- `frontend`: `Host(\`${DOMAIN}\`)`, entrypoint `websecure`, certresolver `letsencrypt`
- Network `notabene_net` as `external: true`

**`Makefile`** targets: `dev`, `prod`, `rebuild`, `logs`, `shell-backend`, `shell-db`, `migrate`, `test`, `backup`, `down`

**`.env.example`** — Variables: `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_HOST`, `POSTGRES_PORT`, `REDIS_URL`, `MINIO_HOST`, `MINIO_PORT`, `MINIO_ROOT_USER`, `MINIO_ROOT_PASSWORD`, `MINIO_BUCKET`, `SECRET_KEY`, `ALGORITHM=HS256`, `ACCESS_TOKEN_EXPIRE_MINUTES=60`, `REFRESH_TOKEN_EXPIRE_DAYS=7`, `BACKEND_URL`, `FRONTEND_URL`, `ENVIRONMENT=development`, `DOMAIN`, `ACME_EMAIL`, `SENTRY_DSN`

**`backend/Dockerfile`** — Python 3.12-slim, install requirements, `CMD uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2`
**`frontend/Dockerfile`** — node:20-alpine, `npm ci`, `npm run build`, `CMD node .output/server/index.mjs`

**Success criteria:** `make dev` → all 6 containers healthy. `curl localhost:8000/api/health` returns 200 with all services ok.

---

### ✅ BRANCH 1: `feature/backend-foundation`
**Depends on:** Branch 0
**Goal:** FastAPI running with PostgreSQL + Redis + MinIO connections, all models created via Alembic.

#### `backend/requirements.txt`:
```
fastapi[standard]==0.115.0
uvicorn[standard]==0.30.0
sqlalchemy[asyncio]==2.0.35
asyncpg==0.29.0
alembic==1.13.2
pydantic==2.9.0
pydantic-settings==2.5.0
python-jose[cryptography]==3.3.0
bcrypt==4.1.3
python-multipart==0.0.9
redis==5.1.0
minio==7.2.9
httpx==0.27.0
pytest==8.3.0
pytest-asyncio==0.24.0
apscheduler==3.10.4
websockets==13.0
sentry-sdk[fastapi]==2.0.0
slowapi==0.1.9
openpyxl==3.1.2
```

#### `backend/app/core/config.py`:
- `class Settings(BaseSettings)` with all env vars typed
- `model_config = SettingsConfigDict(env_file=".env")`
- Computed property: `DATABASE_URL` → `postgresql+asyncpg://{user}:{password}@{host}:{port}/{db}`

#### `backend/app/core/database.py`:
- `create_async_engine(settings.DATABASE_URL, pool_pre_ping=True)`
- `async_sessionmaker(expire_on_commit=False)`
- `async def get_db()` generator dependency

#### `backend/app/core/security.py`:
- `hash_password(plain: str) -> str` — bcrypt direct (NOT passlib)
- `verify_password(plain: str, hashed: str) -> bool` — bcrypt direct
- `create_access_token(data: dict) -> str` — HS256 JWT, exp = now + 60 min, includes `jti`
- `create_refresh_token(data: dict) -> str` — HS256 JWT, exp = now + 7 days, includes `jti`
- `decode_token(token: str) -> dict` — raises `HTTPException(401)` on invalid/expired

#### `backend/app/core/deps.py`:
- `get_current_user` — extracts Bearer token, decodes JWT, returns user from DB. Also checks `user.is_active` — raises `HTTPException(403, "Compte suspendu.")` if false.
- `get_team_member` — extends `get_current_user`, verifies `user.team_id` is not null
- `require_admin` — extends `get_current_user`, raises `HTTPException(403, "Accès réservé aux administrateurs.")` if `user.is_admin` is false

#### `backend/app/main.py`:
```python
import sentry_sdk
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

sentry_sdk.init(dsn=settings.SENTRY_DSN, environment=settings.ENVIRONMENT)

limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="NotaBene API", version="1.0.0")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(CORSMiddleware, allow_origins=[settings.FRONTEND_URL], ...)
```

**Alembic:** `alembic/env.py` configured for async with `run_async_migrations`. First migration creates ALL tables from section 4.

**Success criteria:** `make migrate` applies all tables. `GET /api/health` returns 200 with all services ok. `\dt` in psql shows all tables.

---

### ✅ BRANCH 2: `feature/auth-backend`
**Depends on:** Branch 1
**Goal:** Complete authentication system with 6 endpoints and 12 passing tests.

> **Note — schema additions for Branch 15 (Admin Panel):** While on this branch and touching the `users` and `teams` tables, add `is_admin BOOLEAN NOT NULL DEFAULT false` and `is_active BOOLEAN NOT NULL DEFAULT true` to the `users` migration, plus `plan VARCHAR(50) NOT NULL DEFAULT 'free'`, `is_active BOOLEAN NOT NULL DEFAULT true`, and `last_activity_at TIMESTAMPTZ` to `teams`. This avoids a separate migration later for two columns that belong logically to these core tables. Also add `require_admin` dependency in `app/core/deps.py` now (it just checks `current_user.is_admin`).
>
> **Note — `GET /api/auth/me` response:** Must include `is_admin` field so the frontend can show/hide the admin sidebar entry without an extra request.

#### Endpoints:

**`POST /api/auth/register`**
- Body: `{email, password, name, role?, lab?}`
- Validate: email format, password ≥ 6 chars, email not already taken
- Hash password (bcrypt, cost 12)
- Create user. Generate access + refresh tokens. Store refresh token with `jti`.
- Return: `{access_token, refresh_token, user: {id, email, name, role, lab, team_id}}`
- Error messages (exact strings from prototype):
  - Duplicate email: `"Cet email est déjà utilisé."`
  - Short password: `"Mot de passe trop court (6 car. min)."`
  - Missing fields: `"Veuillez remplir tous les champs."`

**`POST /api/auth/login`**
- Body: `{email, password}`
- Verify bcrypt. Generate new tokens. Clean up expired refresh tokens.
- Return: same shape as register
- Error messages:
  - User not found: `"Aucun compte trouvé."`
  - Wrong password: `"Email ou mot de passe incorrect."`
- Rate limit: 5 requests/minute (slowapi decorator)

**`POST /api/auth/refresh`**
- Body: `{refresh_token}`
- Find token in DB by `jti`, verify not expired
- Delete old refresh token (rotation!). Generate new access + refresh tokens.
- Return: `{access_token, refresh_token}`

**`POST /api/auth/logout`**
- Body: `{refresh_token}`
- Delete refresh token from DB by `jti`
- Return: `{message: "ok"}`

**`GET /api/auth/me`**
- Requires Bearer token
- Return: `{id, email, name, role, lab, team_id, is_admin, is_active, created_at}`

**`PATCH /api/auth/me`**
- Requires Bearer token
- Body: `{name?, role?, lab?}` — partial update, only provided fields updated
- Valid roles: `Chercheur, Technicien, PhD, Postdoc, PI, Étudiant`
- Return: updated user

#### JWT Payload:
```json
{"sub": "user-uuid-string", "jti": "unique-token-id", "exp": 1234567890, "iat": 1234567890}
```

#### Tests (`tests/test_auth.py`) — all 12 must pass:
```python
async def test_register_success(client)
async def test_register_duplicate_email(client)
async def test_register_missing_fields(client)
async def test_register_weak_password(client)
async def test_login_success(client)
async def test_login_wrong_password(client)
async def test_login_nonexistent_user(client)
async def test_refresh_token_success(client)
async def test_refresh_token_expired(client)
async def test_protected_route_no_token(client)
async def test_protected_route_valid_token(client)
async def test_update_profile(client)
```

**Success criteria:** All 12 tests pass with `make test`.

---

### ✅ BRANCH 3: `feature/auth-frontend`
**Depends on:** Branch 2
**Goal:** Working login/signup UI, protected routes, sidebar + topbar layout, i18n.

#### `nuxt.config.ts`:
```typescript
export default defineNuxtConfig({
  ssr: true,
  modules: ['@pinia/nuxt', '@nuxtjs/i18n'],
  css: ['~/assets/css/main.css', '~/assets/css/animations.css'],
  i18n: {
    locales: [
      { code: 'fr', file: 'fr.json', name: 'Français' },
      { code: 'en', file: 'en.json', name: 'English' }
    ],
    defaultLocale: 'fr',
    lazy: true,
    langDir: 'locales/',
    strategy: 'no_prefix'
  },
  runtimeConfig: {
    public: { apiBase: process.env.BACKEND_URL || 'http://localhost:8000' }
  }
})
```

#### `assets/css/main.css`:
Copy ALL variables from section 5. Also include: circuit pattern (body::before), badge system, button styles (`.btn`, `.btn-sm`, `.btn-blue`, `.btn-outline`, `.btn-red`, `.btn-green`, `.icon-btn`), form input styles, modal styles, table styles, card styles (`.stat-card`, `.table-card`), stats grid, progress bar, tags input, step builder, lightbox, picker modal.

#### `plugins/api.ts`:
Configure `$fetch` with:
- `baseURL` from runtime config
- Auto-attach `Authorization: Bearer {token}` from auth store
- On 401: call `auth.refreshToken()`, retry original request, or redirect to /auth on failure

#### `stores/auth.ts`:
```typescript
State: { user, accessToken, refreshToken, isAuthenticated }
Actions:
  login(email, password)      → POST /api/auth/login
  register(email, password, name, role, lab) → POST /api/auth/register
  logout()                    → POST /api/auth/logout, clear state
  refreshToken()              → POST /api/auth/refresh, update tokens
  fetchMe()                   → GET /api/auth/me, update user
  updateProfile(data)         → PATCH /api/auth/me, update user
```

#### `middleware/auth.ts`:
- No token in store → redirect to `/auth`
- Token exists but user not loaded → call `fetchMe()`
- `fetchMe()` fails → redirect to `/auth`

#### `pages/auth.vue` — EXACT reproduction of prototype:
- Two tabs: "Connexion" / "Inscription"
- Same dark navy aesthetic with `radial-gradient(ellipse at 50% 0%, #0d2a40, #070f1a)` background
- NotaBene logo: microscope SVG icon + "NotaBene" bold text
- Login: email + password + error display + "Se connecter" button
- Signup: name, email, password, role dropdown, lab name + "Créer mon compte"
- Role options: `Chercheur, Technicien, PhD, Postdoc, PI, Étudiant`
- Errors displayed inline below the form (not alerts/toasts)

#### `layouts/default.vue`:
- `TheSidebar` (left, 240px) + `TheTopbar` (top, 64px) + main content slot
- Sidebar: `nav-grid` 2-column grid with 8 nav-items (dashboard, experiments, inventory, animals, protocols, team, alerts, settings)
- Each `nav-item`: SVG icon + label + optional `.nav-badge` (alert count)
- `.nav-item.active` highlighted with cyan border + glow
- Mobile: sidebar collapses, hamburger toggle, overlay

#### `TheTopbar.vue`:
- Left: NotaBene logo with sidebar width matching
- Center: Breadcrumb or empty
- Right: language toggle (FR/EN) + user avatar (initials on cyan gradient circle) + user name + logout button

#### `locales/fr.json` and `locales/en.json`:
All keys from the prototype (extract every `data-i18n` attribute and every `t()` call):

**Navigation:** `nav_dashboard, nav_experiments, nav_inventory, nav_animals, nav_protocols, nav_team, nav_alerts, nav_settings`

**Dashboard:** `dash_stat_exp, dash_stat_inv, dash_stat_alerts, dash_stat_team, dash_in_progress, dash_low_stock, dash_total, dash_no_team, dash_no_exp_short, dash_no_alert`

**Experiments:** `exp_col_title, exp_col_type, exp_col_status, exp_col_progress, exp_col_created, exp_no_result, exp_empty_create`

**Inventory:** `inv_col_name, inv_col_cat, inv_col_supplier, inv_col_ref, inv_col_qty, inv_col_status, inv_col_expiry, inv_col_loc, inv_empty, inv_empty_add, inv_lot_label`

**Animals:** `anim_col_id, anim_col_species, anim_col_sex, anim_col_geno, anim_col_colony, anim_col_status, anim_col_usage, anim_col_cage, anim_col_notes, anim_empty, anim_empty_add, anim_add_title, anim_edit_title`

**Alerts:** `alert_tab_all, alert_tab_auto, alert_tab_manual, alert_tab_mention, alert_tab_resolved`

**Success criteria:** Login works. Sidebar visible. Nav items change route. FR/EN toggle works. Unauthenticated → /auth. Logout clears state.

---

### ✅ BRANCH 4: `feature/teams`
**Depends on:** Branch 3
**Goal:** Full team management with invite codes, permissions, and cross-notebook access.

#### Backend endpoints:

**`POST /api/teams`** — Create team
- Generate 6-char uppercase alphanumeric invite code: `secrets.token_urlsafe(4)[:6].upper()`
- Create team, add creator to `team_members`, update user's `team_id`
- Return: `{team}` with code

**`POST /api/teams/join`** — Join with code
- Body: `{invite_code}` — auto-uppercase before lookup
- Error if not found: `"Code invalide. Vérifiez et réessayez."`
- Add user to `team_members` with default permissions, update `team_id`

**`GET /api/teams/me`** — Current team + members
- Return: `{team, members: [{id, name, email, role, lab, permissions}]}`

**`PATCH /api/teams/{id}/members/{uid}/permissions`**
- Body: `{permissions: {experiments: bool, inventory: bool, animals: bool, protocols: bool, alerts: bool}}`
- Only team creator can change permissions

**`DELETE /api/teams/{id}/members/{uid}`** — Kick member
- Only creator, cannot kick self
- Remove from `team_members`, set user's `team_id` to null

**`POST /api/teams/{id}/leave`** — Leave team
- Remove from `team_members`, set user's `team_id` to null

**`DELETE /api/teams/{id}`** — Disband team (creator only)
- Set all members' `team_id` to null. Delete `team_members`. Delete team.

**`GET /api/teams/{id}/access-grants`** — Get access grants map
- Returns `access_grants` JSONB from team

**`PATCH /api/teams/{id}/access-grants`** — Update who can see whose notebook
- Body: `{viewer_id: uuid, owner_id: uuid, granted: bool}`
- Only team creator (PI) can modify
- Updates `access_grants` JSONB: `{viewer_uid: [owner_uid, ...]}`

**`GET /api/teams/members/{uid}/notebook`** — View another member's notebook
- Requires: current user has grant OR current user is PI
- Returns: `{experiments: [...], animals: [...]}` for that member

#### Frontend — `pages/team.vue`:

**Empty state:** Large people SVG + "Vous n'avez pas encore d'équipe" + two buttons: "Créer une équipe" → modal, "Rejoindre avec un code" → modal

**Team view:**
- Header: team name + buttons (copy invite code, permissions, leave/disband)
- Invite code: `.code-box` with monospace display + copy button
- Member grid: cards with avatar (initials), name, email, role badge, lab, "📓 Voir cahier" button, "Retirer" button (creator only, not self)
- Role badge colors: PhD=badge-blue, Postdoc=badge-purple, Technicien=badge-orange, PI=badge-green

**Permissions modal:** Per-member matrix of toggle switches. Who can see whose notebook. Only PI sees this.

**Member notebook modal:** Shows another member's experiments + animals (read-only). Uses `GET /api/teams/members/{uid}/notebook`. Displays in two-column grid.

**Success criteria:** Create → get code → join → see each other → kick → disband. Permission matrix works. Notebook view respects grants.

---

### ✅ BRANCH 5: `feature/files-minio`
**Depends on:** Branch 1
**Goal:** File upload/download system via MinIO.

#### `app/services/minio_service.py`:
```python
class MinIOService:
    bucket = settings.MINIO_BUCKET

    def __init__(self):
        self.client = Minio(
            f"{settings.MINIO_HOST}:{settings.MINIO_PORT}",
            access_key=settings.MINIO_ROOT_USER,
            secret_key=settings.MINIO_ROOT_PASSWORD,
            secure=False
        )

    async def ensure_bucket(self):
        if not self.client.bucket_exists(self.bucket):
            self.client.make_bucket(self.bucket)

    async def upload(self, file: UploadFile, prefix: str) -> dict:
        key = f"{prefix}/{uuid4()}_{file.filename}"
        data = await file.read()
        self.client.put_object(self.bucket, key, io.BytesIO(data), len(data),
                               content_type=file.content_type)
        return {"minio_key": key, "filename": file.filename,
                "size": len(data), "content_type": file.content_type}

    def get_presigned_url(self, key: str, expires=timedelta(minutes=15)) -> str:
        return self.client.presigned_get_object(self.bucket, key, expires=expires)

    def delete(self, key: str):
        self.client.remove_object(self.bucket, key)
```

#### Endpoints:
- `POST /api/files/upload` — Multipart. Validate extension (pdf, png, jpg, jpeg, webp, gif, csv, xlsx, xls, txt, docx, doc) AND mime type. Size ≤ 50 MB. Returns `{minio_key, filename, size, content_type, url}`.
- `GET /api/files/{key:path}/url` — Returns presigned URL (15-min expiry). Key must belong to a resource the user has access to.
- `DELETE /api/files/{key:path}` — Deletes from MinIO. Requires ownership check.

#### Photo upload (separate endpoint):
- `POST /api/files/upload-photo` — Same as above but max 5 MB, jpeg/png/webp only.

#### MinIO bucket structure:
```
notabene-files/
├── experiments/{exp_id}/{uuid}_{filename}
├── exp-photos/{exp_id}/{uuid}_{filename}
└── protocols/{proto_id}/{uuid}_{filename}
```

**Success criteria:** Upload PDF → get URL → download → delete.

---

### ✅ BRANCH 6: `feature/experiments`
**Depends on:** Branches 4, 5
**Goal:** Complete experiment management including projects, BOM, animal linking, discussion, figures, and export. **This is the largest and most complex branch.**

#### Backend — Projects:

**`GET /api/projects`** — List team's projects
**`POST /api/projects`** — Body: `{name, description?, status?, tags?}`. Statuses: Actif, En pause, Terminé, Archivé.
**`PATCH /api/projects/{id}`** — Partial update. If name changes, update all linked experiments' `project_name`.
**`DELETE /api/projects/{id}`** — Set linked experiments' `project_id` to null, `project_name` to ''.
**`POST /api/projects/{id}/archive`** — Toggle status: Actif ↔ Archivé.

#### Backend — Experiments:

**`GET /api/experiments`**
- Query params: `project_id`, `status`, `search`, `page=1`, `limit=20`
- Filter by `team_id`. Search matches `title`, `type`, `tags`.
- Return: `{items: [], total, page, pages, limit}`

**`POST /api/experiments`**
- Body: all experiment fields + `steps: [{description: str}]`
- Create experiment + exp_steps in a single DB transaction
- Add first history entry: `{event: "created", date: now, author: user.name}`
- Allowed types: `Immunofluorescence / IF, Western Blot, RT-qPCR, PCR / Génotypage, RNAscope / FISH, Culture cellulaire, Dissection / Collecte tissus, Histologie / Coupes, Whole Mount, ELISA, FACS / Flow Cytometry, Séquençage, Chirurgie, Comportement, Autre…`
- Return: created experiment with steps

**`GET /api/experiments/{id}`**
- Verify user belongs to same team
- Return: experiment + steps + notes + files (with presigned URLs)

**`PATCH /api/experiments/{id}`**
- Partial update. Track changes in `history`: compare old vs new for `title, type, goal, status, tags`.
- Generate diff string: `"Titre: 'old' → 'new' | Statut: 'En cours' → 'Terminée'"`

**`DELETE /api/experiments/{id}`**
- Cascade: delete exp_steps, exp_notes, exp_files (MinIO + DB). Also clean up photos JSONB from MinIO.

**`PATCH /api/experiments/{id}/status`**
- Body: `{status}` — one of the 4 statuses
- Status cycle: Planifiée → En cours → Terminée → Suspendue → Planifiée

**Steps:**
- `PATCH /api/experiments/{id}/steps/{sid}/toggle` — Toggle `completed`. Set `completed_by`, `completed_by_name`, `completed_at`. Broadcast `step_toggled` via WS.

**Notes:**
- `GET /api/experiments/{id}/notes?type=observation|resultat|incident|ecart|essai_rate`
- `POST /api/experiments/{id}/notes` — Body: `{text, note_type}`. Auto-set `author_name` from user. Broadcast `note_added` via WS.
- Note types: observation, resultat, incident, ecart, essai_rate
- Note type badge colors: observation=badge-blue, resultat=badge-green, incident=badge-yellow, ecart=badge-red, essai_rate=badge-purple

**Files:**
- `POST /api/experiments/{id}/files` — Multipart. Store in MinIO `experiments/{exp_id}/`. Auto-guess category from extension.
- `PATCH /api/experiments/{id}/files/{fid}` — Body: `{category}`. Categories: Photo, Gel/Blot, Graphique, Fichier brut, Protocole, Résultat, Calcul, Image, Autre
- `DELETE /api/experiments/{id}/files/{fid}` — Delete from MinIO + DB

**Photos (in JSONB array on experiment):**
- `POST /api/experiments/{id}/photos` — Upload photo (max 5 MB), store in MinIO `exp-photos/{exp_id}/`, append to `photos` JSONB array.
- `DELETE /api/experiments/{id}/photos/{idx}` — Remove from JSONB array + MinIO.

**Discussion (comments in JSONB):**
- `POST /api/experiments/{id}/comments` — Body: `{text}`. Parse `@name` mentions → resolve to UIDs → store in `mentions[]`. Broadcast `comment_added` via WS. Auto-generate `mention` alerts for tagged users.
- Comments stored as JSONB array on experiment: `[{text, author, uid, time, mentions: [uid]}]`

**Products (BOM — Bill of Materials):**
- `PUT /api/experiments/{id}/products` — Body: `{products: [{id?, name, reference, lot, supplier, qty, unit, dilution, channel, conditions, date_expiry?}]}`. Replaces entire products_used JSONB.

**Animals used:**
- `PUT /api/experiments/{id}/animals-used` — Body: `{animals: [{id, animal_id, role, use_date, note}]}`. Replaces entire animals_used JSONB. If any role = "Expérience terminale/euthanasie", optionally update that animal's status to "Euthanasié".

**Figures (scientific figures for export):**
- `PUT /api/experiments/{id}/figures` — Body: `{figures: [{title, legend, layout, images: [{minio_key, label}]}]}`. Replaces figures JSONB.
- Layout options: `1x1, 1x2, 2x1, 2x2, 1x3, 3x1`

**Export:**
- `GET /api/experiments/{id}/export/word` — Build scientific Word report (see spec below).
- `GET /api/experiments/{id}/export/pdf` — Redirect to frontend print view.

#### Scientific Report Builder (Word export):
Generate a `.doc` (HTML-in-Word blob) with sections:
1. Cover page: title, type, project, status, created date, author
2. Summary: goal, readout, tags
3. Protocol: numbered steps (with ✓ for completed) or protocol_text
4. Antibody table (if exists)
5. Reagents/BOM table: name, ref, lot, supplier, qty, dilution
6. Animals table: ID, genotype, sex, role, use date
7. Results: notes list (by type) with author + timestamp
8. Figures: numbered with title, legend, sub-labels (images described by minio_key)
9. Discussion: team comments
10. History: event log
11. Attachments list

#### WebSocket — `WS /ws/experiments/{id}`:
- Auth via query param `?token=<jwt>` — validated on connect
- Room: `exp:{exp_id}`
- Events broadcasted:
  - `{"event": "note_added", "data": {note}}`
  - `{"event": "step_toggled", "data": {step_id, completed, completed_by}}`
  - `{"event": "status_changed", "data": {status}}`
  - `{"event": "file_added", "data": {file}}`
  - `{"event": "comment_added", "data": {comment}}`
- Use Redis pub/sub channel `exp:{exp_id}` to bridge multiple backend instances

#### Frontend — `pages/experiments/index.vue`:

**Project grid** (above experiment table):
- Cards in a 2-column scrollable row: project name + experiment count + status badge + last modified
- "+ Nouveau projet" card at end
- Click: filter experiments by project
- Right-click / three-dot menu: Ouvrir, Renommer, Archiver, Supprimer
- Drag-and-drop: drag experiment row → drop on project card to move it

**Experiment table:**
- Search bar (live filter)
- Columns: Title (+ project name + tag chips), Type (badge-grey), Status (clickable badge that cycles: Planifiée→En cours→Terminée→Suspendue→Planifiée), Progress (X/Y steps + bar), Created, Delete button
- Row click → navigate to experiment detail

**Create experiment modal — `ExperimentModal.vue`** (also used for edit):

1. **PDF import zone** — drag-and-drop or click. Parses via pdf.js. Auto-fills:
   - Title: from filename or first line
   - Type: detected from keywords (Western Blot, RT-qPCR, PCR/Génotypage, Immunofluorescence/IF, RNAscope/FISH, Culture cellulaire, Dissection, Histologie, Whole Mount, ELISA, FACS, Séquençage, Chirurgie, Comportement)
   - Also detects **eLabFTW format**: if text contains "eLabFTW" header markers, parse structured fields.
   - Tags: from "Tags: xxx yyy" lines
   - Goal: from "Goal:" or "Objectif:" lines
   - Read-out: from "Read-out:" lines
   - Steps: lines matching `/^\d+[\.)] /` or containing lab keywords (ajouter, mélanger, incuber, centrifuger, laver, rincer, fixer, marquer)

2. Title (required)
3. Project (text input or dropdown from existing projects)
4. Type dropdown (full list above) + "Préciser" custom input if "Autre…"
   - When type changes → show template chip "Charger protocole {type}"
   - IF / WB / Whole Mount → show antibody table section

5. Tags (chip input: type + Enter/comma to add, Backspace removes last)
6. Goal (text input)
7. Read-out (text input)
8. Description (textarea)
9. Status dropdown
10. Protocol mode toggle: "Étapes" (step builder) / "Texte libre"
    - Step builder: numbered rows + delete button + "Ajouter une étape"
    - Text mode: textarea

11. **Template system** — clicking "Charger protocole {type}" pre-fills steps from built-in templates:
    - `Immunofluorescence / IF`: blocking, 1°Ab O/N 4°C, PBS wash ×3, 2°Ab 1h RT, wash, mounting
    - `Western Blot`: gel prep, transfer, blocking, 1°Ab, wash, 2°Ab, ECL, imaging
    - `RT-qPCR`: RNA extraction, reverse transcription, qPCR master mix, cycling, analysis
    - `PCR / Génotypage`: DNA extraction, PCR mix, cycling, gel electrophoresis
    - `Whole Mount`: fixation, permeabilization, blocking, 1°Ab, wash, 2°Ab, mounting
    - `Culture cellulaire`: seeding, treatment, fixation, staining
    - `Dissection / Collecte tissus`: anesthesia, dissection, collection, processing
    - Each template includes pre-filled goal and readout text

12. **Antibody table** (visible for IF/WB/Whole Mount):
    - Columns: Type (Primary/Secondary dropdown), Anticorps, Fournisseur (ref), Espèce hôte, Dilution, Canal (488/555/647/405), Conditions
    - Canal color coding: 488=green, 555=orange, 647=red, 405=purple
    - Add row / delete row buttons

#### Frontend — `pages/experiments/[id].vue` — Experiment Detail:

**Header card:**
- Title + status dropdown + Edit button + Export dropdown (PDF / Word) + Delete button
- Meta chips: type, project, date, tags

**Goal/Readout box** (if exists): cyan left-border card

**Antibody table** (if antibodies exist): read-only table

**6 tabs:** Protocol | Résultats | Réactifs | Animaux | Fichiers | Discussion

**Protocol tab:**
- Steps as checkable list. Clicking toggles completion + broadcasts via WS.
- Shows "✓ complété par {name}" when done.
- If text-mode protocol: formatted pre block.
- Figures section below steps.

**Résultats tab:**
- Add result: select type (dropdown) + textarea + "📷 Ajouter photo" button + "Enregistrer" button
- Photos grid: thumbnails with delete button + click to lightbox
- Notes list in reverse chronological order with author + type badge + text + time

**Réactifs tab (BOM):**
- Table of linked reagents with: Name, Ref, Lot, Supplier, Qty, Dilution, Canal, Conditions, Alerts (lot manquant, périmé, stock faible)
- "🔗 Lier depuis inventaire" button → opens inventory picker modal
- "✏️ Saisie manuelle" button → adds empty row
- "💾 Sauvegarder" button

**Animaux tab:**
- Table of linked animals with: ID, Sexe, Génotype, Cage, Statut vital, Rôle (dropdown), Date utilisation, Note, delete
- "🐭 Lier depuis registre" → opens animal picker modal
- "✏️ Saisie manuelle" → adds empty row
- Changing role to "Expérience terminale/euthanasie" → confirm dialog to update animal status

**Fichiers tab:**
- Upload zone (drag-and-drop or button click), accepts: xlsx, xls, docx, doc, pdf, png, jpg, jpeg, csv, txt
- Table: Name (+ size), Type (extension badge), Catégorie (editable dropdown), Date, Actions (👁 view, ⬇ download, 🗑 delete)
- File viewer: image → inline display, pdf → iframe, other → download prompt (lightbox overlay)

**Discussion tab:**
- Chat-style interface with `chat-messages` list + input area
- @mention autocomplete: typing `@` shows dropdown of team members, select to insert
- Unread badge on tab icon (count of unseen comments since last visit)
- Enter sends (Shift+Enter for newline)
- Mentions highlighted with cyan color in rendered messages

**Notes tab (legacy, now merged with Résultats):**
- Chronological notes list + history event log side-by-side grid

**Figures tab:**
- Grid of figure cards: numbered, title, legend, sub-label images arranged by layout
- "Créer une figure" button → opens figure modal
- Figure modal: title, legend text, layout selector (1x1, 1x2, 2x1, 2x2), image selector (from exp files + photos), per-image sub-label input
- Figures numbered automatically (Figure 1, Figure 2, …)
- Live preview in modal

**Voice dictation (in Résultats and Notes tabs):**
- Button: "🎙 Dicter" → toggles Web Speech API (fr-FR)
- Recording: shows "🔴 Dictée en cours…" with pulse animation
- Interim results shown live. Final text appended to textarea.
- Auto-restarts on silence. Error handling for denied microphone.

**Export:**
- PDF: open browser print dialog with all tab panels visible
- Word: download `.doc` file (scientific report builder)

#### Inventory picker modal:
- Search by name, supplier, lot, reference
- Table showing: Name, Catégorie, Fournisseur, Réf, Lot, Qté, Péremption
- Alert pills: 🔴 Périmé, 🟠 Bientôt, 🔴 Stock faible, ⚠️ Lot manquant
- "Sélectionner" button adds to BOM

#### Animal picker modal:
- Search by ID, cage, genotype, colony
- Table with alert pills: 🔴 Euthanasié/Décédé, ⚠️ Génotype manquant, 🟡 Déjà en expé (in another active experiment)
- "Sélectionner" button adds to animals_used

#### Backend Tests for experiments:
```python
async def test_create_experiment(authenticated_client)
async def test_list_experiments_filters(authenticated_client)
async def test_experiment_team_isolation(client)
async def test_toggle_step(authenticated_client)
async def test_add_note(authenticated_client)
async def test_upload_file_to_experiment(authenticated_client)
async def test_change_status(authenticated_client)
async def test_add_comment_with_mention(authenticated_client)
async def test_bom_update(authenticated_client)
async def test_project_create_and_filter(authenticated_client)
```

**Success criteria:** Full CRUD. Steps toggle with WS broadcast. Notes + comments real-time. Files upload to MinIO. PDF import fills form. Word export downloads. BOM links inventory items. Animal links work. Figures save and render.

---

### ✅ BRANCH 7: `feature/inventory`
**Depends on:** Branch 4
**Goal:** Inventory + Orders with automatic alerts + CSV/Excel import wizard.

#### Backend — Inventory:

- `GET /api/inventory` — Query: `category, status, search, show_exhausted`. Filter by team.
- `POST /api/inventory` — Auto-calculate status from dates.
- `GET /api/inventory/{id}`
- `PATCH /api/inventory/{id}` — Full update. Recalculate status.
- `DELETE /api/inventory/{id}`
- `GET /api/inventory/alerts` — Items where `quantity <= threshold` OR `date_expiry` within 30 days.

Status auto-calculation logic:
```python
def compute_status(date_expiry, date_ouverture) -> str:
    if date_expiry:
        diff = (date_expiry - date.today()).days
        if diff < 0: return "Expiré"
        if diff <= 14: return "Proche péremption"
    if date_ouverture: return "Ouvert"
    return "Neuf"
```

**`POST /api/inventory/{id}/add-lot`** — Body: `{lot, batch?, date_reception?, date_ouverture?, date_expiry?, quantity_to_add}`. Adds quantity to existing item and updates lot/batch fields.

**`POST /api/inventory/import`** — Body: JSON array of items (output of frontend mapping wizard). Bulk insert. Detect duplicates by (name + supplier + reference). Return `{imported, skipped_duplicates, errors}`.

#### Backend — Orders:

- `GET /api/orders` — Query: `status, search`. Filter by team.
- `POST /api/orders` — Body: all order fields.
- `PATCH /api/orders/{id}`
- `DELETE /api/orders/{id}`
- `POST /api/orders/{id}/receive` — Body: `{quantity?, lot?, expiry?, location?}`. Mark as "recu" with `received_at`. If inventory_id is set and quantity provided, increment inventory item's quantity.

#### Frontend — `pages/inventory.vue`:

**Three tabs:** Stock & Lots | Commandes | Alertes

**Stock tab:**
- Search bar + checkbox "Voir lots épuisés" (show items with qty=0)
- Category filter dropdown
- Table: Name (+conditions), Catégorie (badge-purple), Fournisseur, Réf (+lot in cyan monospace), Qté (badge-red if ≤threshold, green otherwise), Statut badge, Péremption (colored), Localisation, Actions (edit ✏️, add lot 📦, delete 🗑)
- Edit opens `InvEditModal` (same fields as create)
- "📦 Ajouter un lot" opens `AddLotModal` (quantity to add, lot, dates)
- "Ajouter un article" → full create modal

**Import wizard (3-step modal):**
1. Upload: drag-drop zone accepting .xlsx, .xls, .csv. Shows row count after parse.
2. Column mapping: table of file columns → NotaBene field (dropdown). Auto-mapped by header name matching (fuzzy). Preview 3 first values per column.
3. Summary + duplicates: count of items, list of potential duplicates (same name+supplier+reference). Choose: skip / update / import-as-new. Then import.

**Column auto-mapping rules** (from prototype):
- name: `/^(nom|name|antibody|anticorps|reagent|réactif|produit|product|item|article|label)$/i`
- category: `/^(type|catégorie|category|class|classe)$/i`
- supplier: `/^(fournisseur|supplier|vendor|company|fabricant|manufacturer|brand)$/i`
- reference: `/^(référence|reference|ref|catalog|cat|cat#|cat\s*no)$/i`
- lot: `/^(lot|batch|lot\s*number|numéro\s*de\s*lot)$/i`
- dateExpiry: `/^(expiry|expiration|exp\s*date|date\s*p[ée]remption|péremption)$/i`
- quantity: `/^(quantit[ée]|qty|stock|amount)$/i`
- location: `/^(location|localisation|emplacement|freezer|shelf)$/i`
- conditions: `/^(conditions?\s*de\s*stockage|storage\s*conditions?)$/i`

**Orders tab:**
- Table: Article (+link), Fournisseur, Qté (+unit), Responsable, Date commande, Date livraison prévue, Statut (styled chip), Actions (edit, ✅ Reçu, delete)
- Status labels: a_commander="À commander", en_cours="En cours", recu="Reçu", retard="Retardé", annule="Annulé"
- "✅ Reçu" → ReceiveModal: confirm qty + lot + expiry + location → marks received + updates inventory

**Alerts tab (auto-generated):**
- Stock épuisé (qty=0): priority high, 📦
- Stock bas (qty ≤ threshold, qty > 0): priority medium, ⚠️
- Expiré (date < today): priority critical, 🚫
- Péremption proche (≤ 30 days): priority medium, ⏰
- Commande en retard (en_cours + delivery_date < today): priority high, 🔄

**Success criteria:** CRUD inventory + orders. Import wizard handles xlsx/csv. Receiving order updates stock. Alerts tab auto-generates correct alerts.

---

### ✅ BRANCH 8: `feature/animals`
**Depends on:** Branch 4
**Goal:** Complete animal facility management — registry, matings, litters, cohorts, statistics, import.

This is a large branch. The animal facility module has 6 sub-views accessed via a sub-navigation bar.

#### Backend Endpoints:

**Animals (Registry):**
- `GET /api/animals` — Query: `species, status, tracking_status, search, show_archived`. Filter by team.
- `POST /api/animals` — Body: all animal fields. Required: species. Generate tmp_id if no animal_id.
- `GET /api/animals/{id}` — Full animal record
- `PATCH /api/animals/{id}` — Partial update. Auto-appends to `history` JSONB.
- `DELETE /api/animals/{id}`
- `POST /api/animals/{id}/weaning` — Body: `{weaning_date?}`. Set `tracking_status = "Sevré"`, append history event.
- `POST /api/animals/{id}/notes` — Body: `{text, level}` (level: info/warning/critique). Append to `team_notes` JSONB with `{time, author, uid, level, text, status: "active"}`.
- `POST /api/animals/{id}/notes/{time}/resolve` — Mark note as resolved.
- `POST /api/animals/import` — Bulk create from JSON array (output of import wizard).

**Matings:**
- `GET /api/matings` — Filter by team.
- `POST /api/matings` — Body: `{male, female, male_animal_id?, female_animal_id?, cage?, start_date?, notes?}`.
- `GET /api/matings/{id}`
- `PATCH /api/matings/{id}`
- `DELETE /api/matings/{id}`

**Litters:**
- `GET /api/litters` — Filter by team.
- `POST /api/litters` — Body: `{mating_id?, dob, dob_approx?, count, cage?, species, lineage?, colony?, generation?, notes?}`. Auto-create `count` animals with tmp_ids (TMP-{litter_id_suffix}-{idx}).
- `GET /api/litters/{id}` — Returns litter + its animals.
- `PATCH /api/litters/{id}`
- `DELETE /api/litters/{id}`

**Cohorts:**
- `GET /api/cohorts` — Filter by team.
- `POST /api/cohorts` — Body: `{name, project?, type?, goal?, sex_criteria?, geno_criteria?, status?}`.
- `GET /api/cohorts/{id}` — Returns cohort + animals (join with cohort_animals).
- `PATCH /api/cohorts/{id}`
- `DELETE /api/cohorts/{id}`
- `POST /api/cohorts/{id}/animals` — Body: `{animal_ids: [uuid, ...]}`. Add animals to cohort.
- `DELETE /api/cohorts/{id}/animals/{animal_id}` — Remove animal from cohort.
- `GET /api/cohorts/{id}/export/csv` — Returns CSV file of cohort animals.

**Animal stats:**
- `GET /api/animals/stats` — Returns: `{by_status, by_tracking, by_lineage, by_usage, by_species, total, vivants, to_wean, to_genotype, active_matings, active_cohorts}`

#### Frontend — `pages/animals.vue`:

**Sub-navigation bar** (horizontal tabs with icons):
1. 🐭 Registre
2. 💕 Accouplements
3. 🍼 Portées
4. 🧪 Cohortes
5. 📊 Statistiques
6. 🗄 Archivés

**Registre view:**
- Table: ID + birth date, Espèce (badge-blue), Sexe, Génotype (monospace), Colonie, Statut vital badge, Statut suivi (badge-purple), Cage (monospace), Notes (truncated), Actions
- Status vital options: Vivant (green), Euthanasié (red), Décédé (grey), Transféré (blue), Perdu, Exclu, Archivé
- Tracking status options: Nouveau-né, À sevrer, ID à attribuer, Sevré, À génotyper, Génotypage en cours, Génotype confirmé, Disponible, Réservé, En expérience, Suivi terminé
- Weaning alert: if `isWeaningOverdue(a)` (birth_date exists + days ≥ 21 + not Sevré + alive) → show orange "À sevrer ⚠️" chip + "Marquer comme sevré" button
- Row click → opens `AnimalDetailModal`
- "Ajouter" button → `AnimalModal`
- "📤 Importer" button → import wizard (same 3-step pattern as inventory import)
- "📊 Exporter stats" → download CSV

**AnimalDetailModal** (tabbed):
- Tab 1 "Fiche": all animal fields read-only with edit button
- Tab 2 "Notes équipe": team_notes list with add note (level: info/warning/critique), resolve button per note
- Tab 3 "Historique": history event log

**AnimalModal** (create/edit) — full field list:
- Species dropdown (Souris, Rat, Zebrafish, Lapin, Autre… + custom input)
- ID définitif (animal_id), ID temporaire (tmp_id)
- Sexe (Mâle, Femelle, or empty)
- Date naissance + checkbox "date approximative"
- Génotype, Lignée, Colonie, Génération
- Cage, Projet
- Père (animal_id text), Mère (animal_id text)
- Statut vital dropdown
- Statut suivi dropdown (full list above)
- Utilisation dropdown (Observation, Expérience non terminale, Prélèvement, Prélèvement terminal, Expérience terminale / euthanasie, Contrôle, Reproduction, Accouplement, Transfert, Autre)
- Notes (textarea)

**Accouplements view:**
- Cards grid: male + female IDs, cage, start date, status, → detail on click
- "Créer un accouplement" → MatingModal: male (text or picker), female (text or picker), cage, date départ, notes

**Portées view:**
- Cards: date naissance, count, litter status, parent mating
- Click → litter detail: metadata + animals table (tmp_id, ID définitif, sexe, génotype, suivi, edit button)
- "Créer une portée" → LitterModal: link to mating (optional), date, approx checkbox, count, cage, species, lineage, colony, generation

**Cohortes view:**
- Cards grid: cohort name, status badge, animal count, project, type, goal preview
- Click → cohort detail: metadata + animals table + "Ajouter des animaux" + "Exporter CSV" button
- Add animals: modal with search + checkboxes on available living animals
- "Créer une cohorte" → CohortModal: name, project, type, goal, sex criteria, geno criteria, status

**Statistiques view:**
- KPI grid (10 cards): Total, Vivants, Euthanasiés, Décédés, Transférés, En expérience, À sevrer, À génotyper, Notes critiques actives, Accouplements actifs
- 4 Chart.js doughnut/bar charts: by status, by tracking status, by lineage, by usage type

**Archivés view:**
- Same table as Registre but filtered to status=Archivé. "Restaurer" action.

**Import wizard (CSV/Excel):**
- Same 3-step pattern as inventory
- Auto-mapping for: animalId, tmpId, species, sex, dob, genotype, lineage, colony, generation, cage, status, trackingStatus, usage, project, notes
- Preview first 50 rows before import

**Export CSV (animal stats):** Headers: ID, ID Temp, Espèce, Sexe, Date naissance, Génotype, Lignée, Colonie, Génération, Cage, Statut vital, Statut suivi, Utilisation, Projet

**Success criteria:** Full CRUD all sub-sections. Weaning alerts trigger at 21 days. Litter creation auto-generates animals with tmp_ids. Cohort export to CSV works. Stats charts render with real data.

---

### ✅ BRANCH 9: `feature/protocols`
**Depends on:** Branches 4, 6
**Goal:** Protocol library with archive, duplicate, and link-to-experiment.

#### Backend:
- `GET /api/protocols` — Query: `category, search, archived`. Filter by team.
- `POST /api/protocols`
- `PATCH /api/protocols/{id}`
- `DELETE /api/protocols/{id}`
- `POST /api/protocols/{id}/archive` — Toggle `archived`.
- `POST /api/protocols/{id}/duplicate` — Copy with name + " (copie)", reset usage_count to 0.
- `POST /api/experiments/{eid}/link-protocol/{pid}` — Snapshot: copy `description, steps, goal, reagents, conditions` into experiment. Set `linked_protocol_id`, `linked_protocol_name`. Increment `usage_count`.

#### Frontend — `pages/protocols.vue`:
- Search + category filter + status filter (Actif/Archivé)
- Protocol cards grid (not table): category label, name (bold), description (truncated), tag chips, "Par {author} • {N} expérience(s)" footer, action buttons (Modifier, Dupliquer, Archiver, Supprimer)
- Protocol categories: Immunofluorescence / IF, Western Blot, RT-qPCR, PCR / Génotypage, Culture cellulaire, Histologie / Coupes, FACS / Flow Cytometry, ELISA, Autre
- Create/edit modal: name, type/category dropdown, tags (chip input), description, steps (one per line), reagents, conditions
- Import modal: file input (JSON or TXT/PDF) → preview → save
- Protocol preview: formatted window with name, type, author, description, ordered steps, reagents, conditions
- Link protocol: accessed from experiment detail tab → search protocols → click "Lier" → snapshots into experiment

**Success criteria:** CRUD + archive/unarchive + duplicate + link to experiment.

---

### ✅ BRANCH 10: `feature/alerts`
**Depends on:** Branches 7, 8
**Goal:** Auto-alert engine + manual alerts with @mentions + 5-tab alert center.

#### Backend:

**Auto-alert engine (`services/alert_engine.py`):**
APScheduler background task every 6 hours. Also callable via `POST /api/alerts/auto-check` (admin only).

Logic (exact from prototype):
1. **Stock épuisé:** `quantity == 0` → priority=high, category=Stock, level=warning, alert_key=`stock_out_{inventory_id}`
2. **Stock bas:** `0 < quantity <= threshold` → priority=medium, category=Stock, level=info, alert_key=`low_stock_{inventory_id}`
3. **Expiré:** `date_expiry < today` → priority=critical, category=Stock, level=critical, alert_key=`expiry_{inventory_id}`
4. **Péremption proche:** `0 < days_to_expiry <= 30` → priority=medium, category=Stock, level=warning, alert_key=`expiry_soon_{inventory_id}_{date}`
5. **Commande en retard:** `status = "en_cours" AND delivery_date < today` → priority=high, category=Stock, level=warning, alert_key=`order_late_{order_id}`

**Deduplication:** Before creating, check for existing unresolved alert with same `alert_key` AND `team_id`. Skip if exists.

**Manual alerts:**
- `GET /api/alerts` — Query: `level, resolved, type, category`. Filter by team.
- `GET /api/alerts/count` — `{unresolved: N}` for sidebar badge.
- `POST /api/alerts` — Body: `{title?, message, level, priority?, category?, source?, destinations?, deadline?}`.
  - Parse `@name` from message text → resolve to user UIDs → populate `mentions[]`.
  - Set `type = "manual"`.
  - If `destinations = []` → whole team. Else → specific users.
  - Auto-create sub-alerts for each mentioned user (type=mention).
  - Broadcast `alert_created` via WS channel `alerts:{team_id}`.
- `PATCH /api/alerts/{id}/resolve` — Set `resolved=true, resolved_at=now, resolved_by=user.id`.
- `DELETE /api/alerts/{id}`

**`@mention` resolution:**
```python
import re
def parse_mentions(text: str, team_members: list[User]) -> list[UUID]:
    names = re.findall(r'@(\w+)', text)
    return [m.id for m in team_members if any(n.lower() in m.name.lower() for n in names)]
```

#### WebSocket — `WS /ws/alerts`:
- Auth via query param `?token=<jwt>`
- Room: `alerts:{team_id}`
- Broadcasts: `{"event": "alert_created", "data": {alert}}`, `{"event": "alert_resolved", "data": {id}}`
- Used to update sidebar badge count in real-time without page reload

#### Frontend — `pages/alerts.vue`:

**5 filter tabs:**
1. Toutes — all unresolved
2. Automatiques — `type = "auto"`
3. Manuelles — `type = "manual"`
4. Mentions — alerts where current user is in `mentions[]`
5. Résolues — `resolved = true`

**Alert card** — shows:
- Priority emoji: 🔴 critical, 🟠 high, 🔵 medium, ⚪ low
- Title (if exists) + message
- Category chip + source + date
- Deadline badge (if exists)
- Resolve button (if not resolved) → calls PATCH
- Delete button
- Resolved alerts shown at 50% opacity with "✅ Résolu" label + resolver name

**Manual alert creation modal:**
- Title (optional), message (with @mention support — shows autocomplete on @ key)
- Priority dropdown (low/medium/high/critical)
- Source dropdown (inventaire, expérience, animalerie, protocole, équipe, commande)
- Category (Stock, Expérience, Animal, Maintenance, Général)
- Destinations: member picker with chips + "Tous" button (empty = whole team)
- Deadline date picker

**Sidebar badge:** Shows unresolved count. Updated via WS without reload.

**Success criteria:** Auto-alerts fire correctly. Manual alerts with @mentions create mention sub-alerts. Sidebar badge real-time. Resolve works. 5 tabs filter correctly.

---

### ✅ BRANCH 11: `feature/dashboard`
**Depends on:** Branches 6, 7, 8, 10
**Goal:** Dashboard with live KPIs, recent activity, and charts.

#### Backend — `GET /api/dashboard/stats`:
```json
{
  "total_experiments": 42,
  "active_experiments": 12,
  "total_inventory": 156,
  "low_stock_items": 5,
  "live_animals": 23,
  "active_alerts": 8,
  "total_alerts": 45,
  "team_members": 6,
  "team_name": "Lab Neurosciences",
  "experiments_by_status": {"En cours": 12, "Terminée": 25, "Suspendue": 3, "Planifiée": 2},
  "recent_experiments": [{id, title, type, status, created_at}],
  "recent_alerts": [{id, message, level, category, created_at}],
  "animals_to_wean": 3,
  "active_matings": 5
}
```

#### Frontend — `pages/index.vue`:

**Header:** "Bonjour, {firstName}" + date formatted as "lundi 12 juin 2026" (fr-BE locale)

**4 stat cards** (exact prototype layout):
1. Experiments: flask icon (blue-l bg), total count, "{N} en cours" subtitle
2. Inventory: box icon (green-l bg), total count, "{N} stock faible" subtitle
3. Alerts: bell icon (orange-l bg), active count, "{N} total" subtitle
4. Team: people icon (purple-l bg), member count, team name subtitle (or "Pas d'équipe")

**Recent experiments section:** Last 5 clickable (→ detail). Title, type, status badge.

**Recent alerts section:** Last 4 unresolved with level emoji + message.

**Animals panel:** "{N} à sevrer" + "{N} accouplements actifs" mini-cards.

**Doughnut chart:** Experiments by status (blue=En cours, green=Terminée, red=Suspendue, grey=Planifiée). Use Chart.js via a `useChart` composable.

**Success criteria:** All numbers match data across modules. Charts render correctly.

---

### ✅ BRANCH 12: `feature/settings`
**Depends on:** Branch 3
**Goal:** User profile editing + language persistence.

#### Frontend — `pages/settings.vue`:
- Left panel "Mon profil": Name (editable), Email (readonly), Role (dropdown — same options as signup), Lab (editable)
- "Sauvegarder" → `PATCH /api/auth/me`. Success: "Profil mis à jour ✓" (disappears after 3s).
- Right panel "Langue": FR/EN toggle switch. Persisted in `localStorage` key `notabene_lang`.

**Success criteria:** Profile updates persist. Language toggle persists across page reload.

---

### BRANCH 13: `feature/realtime-polish`
**Depends on:** Branches 6, 10
**Goal:** WebSocket reliability, auto-reconnect, visual status indicator.

- Auto-reconnect on disconnect: 3-second delay initial, exponential backoff with max 30s.
- Visual indicator in topbar: green dot = connected, pulsing orange = reconnecting, red = disconnected.
- `useWebSocket` composable: handles connection lifecycle, auth refresh on JWT expiry during WS session, message deduplication.
- Race condition handling: if two users toggle the same step simultaneously, server state wins — UI refresh from WS event.
- Experiments WS + Alerts WS both use same composable with different room keys.

**Success criteria:** Kill backend → frontend shows reconnecting → restart → auto-reconnects within 10s. Badge updates without reload.

---

### BRANCH 14: `feature/prod-hardening`
**Depends on:** All branches
**Goal:** Production-ready deployment.

- `docker-compose.prod.yml`: no exposed ports except through Traefik. Backend/frontend only via Traefik labels.
- CORS: restrict to `FRONTEND_URL` only (no wildcard).
- Rate limiting: slowapi on `/api/auth/login` and `/api/auth/register` (5 req/min).
- Security headers via Traefik middleware: `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`.
- Health endpoint checks all services.
- Backup script: `make backup` → `pg_dump` to `backups/YYYY-MM-DD_HH.dump` with 7-day retention.
- Sentry initialized with environment tag.
- Log structured output with `structlog`.
- `README.md` with full deployment: `git clone` + `cp .env.example .env` + fill values + `make prod` + `make migrate` → HTTPS.

**Success criteria:** `make prod` on a Hetzner VPS → app accessible on HTTPS with valid SSL cert.

---

### BRANCH 15: `feature/admin-panel`
**Depends on:** Branches 2, 4, 11 (stats only require prior module data, but the panel itself works at any point after Branch 4)
**Goal:** Complete superadmin platform — user management, team management, platform KPIs, system health, announcements, and audit log. Accessible only to users with `is_admin: true`.

#### Schema changes (Alembic migration — do in Branch 2 to avoid later rework)
Already documented in Branch 2 note. For completeness:
```sql
-- Add to users migration (Branch 2):
is_admin  BOOLEAN NOT NULL DEFAULT false
is_active BOOLEAN NOT NULL DEFAULT true

-- Add to teams migration (Branch 4):
plan             VARCHAR(50) NOT NULL DEFAULT 'free'
is_active        BOOLEAN NOT NULL DEFAULT true
last_activity_at TIMESTAMPTZ

-- New tables (this branch's migration):
CREATE TABLE admin_audit_log (...)      -- see Section 4
CREATE TABLE system_announcements (...)  -- see Section 4
```

**Bootstrapping the first admin:** Set `is_admin = true` via a one-time SQL command or a `make create-admin` Makefile target that calls a CLI script. Never via a public API endpoint.

```makefile
create-admin:
	docker compose exec backend python -c \
	"import asyncio; from app.scripts.create_admin import run; asyncio.run(run('$(EMAIL)'))"
```

#### Backend — `app/api/admin.py`

All routes use `Depends(require_admin)`. All write actions append to `admin_audit_log`.

**Platform stats:**

`GET /api/admin/stats`
```json
{
  "users": {"total": 47, "active": 45, "suspended": 2, "admins": 1, "new_this_week": 3, "new_this_month": 12},
  "teams": {"total": 8, "active": 7, "free": 5, "pro": 2, "enterprise": 0},
  "experiments": {"total": 312, "created_this_week": 18},
  "animals": {"total": 1456, "alive": 892},
  "inventory": {"total_items": 987, "low_stock": 34},
  "storage": {"total_gb": 12.4, "by_team": [{"team_name": "...", "gb": 3.2}]},
  "active_sessions": 23,
  "alerts_unresolved": 15,
  "registrations_by_week": [{"week": "2026-W24", "count": 5}, ...],
  "experiments_by_week": [{"week": "2026-W24", "count": 18}, ...]
}
```

**User management:**

`GET /api/admin/users`
- Query: `search, is_active, is_admin, has_team, page, limit`
- Returns all users across all teams (no team_id filter)
- Includes: `{id, email, name, role, lab, team_name, is_admin, is_active, created_at, last_session_at (from refresh_tokens), experiments_count, active_sessions}`

`GET /api/admin/users/{id}`
- Full user detail: same fields + `team (name, plan)` + last 5 experiments + last 5 logins + `active_refresh_tokens_count`

`PATCH /api/admin/users/{id}`
- Body: `{is_active?, is_admin?, name?, role?, lab?}` — partial update
- If `is_active → false`: also delete all refresh_tokens for that user (force logout)
- Log action: `user.suspend` or `user.unsuspend` or `user.promote_admin`
- Cannot suspend/demote yourself (guard: `target.id != admin.id`)
- Return: updated user

`DELETE /api/admin/users/{id}`
- **GDPR data deletion**: delete user record + remove from team_members + delete their refresh_tokens + anonymize `created_by` references (set to null) in experiments, notes, files, animals, etc.
- Confirm with query param `?confirm=true` — returns `{to_delete: {experiments, notes, files, animals}}` without it (preview mode)
- Log action: `user.delete` with `{email, team_name}` snapshot in detail JSONB
- Cannot delete yourself

`POST /api/admin/users/{id}/force-logout`
- Delete all refresh_tokens for that user. Broadcast `force_logout` via WS to their active sessions.
- Log: `user.force_logout`
- Return: `{sessions_terminated: N}`

`POST /api/admin/users/{id}/impersonate`
- Generate a **short-lived** (15 min) access token with a special claim: `{"sub": target_uid, "impersonated_by": admin_uid, "exp": now+15min}`
- This token can be used by the admin to browse the app as that user (read-only operations only — enforced by checking `impersonated_by` in middleware)
- Log: `user.impersonate` with target info. This entry is **immutable** — no delete on audit log
- Return: `{access_token, expires_in: 900, target_name: "...", target_email: "..."}`
- Frontend: opens new browser tab at `/auth?impersonate=<token>` with a red "⚠️ Mode impersonation" banner

**Team management:**

`GET /api/admin/teams`
- Query: `search, plan, is_active, page, limit`
- Returns all teams with: `{id, name, invite_code, plan, is_active, member_count, experiment_count, last_activity_at, created_at, storage_gb}`

`GET /api/admin/teams/{id}`
- Full team detail: metadata + members list (name, role, email, last_session) + counts (experiments, inventory, animals, protocols, alerts) + storage_gb + last 5 experiments

`PATCH /api/admin/teams/{id}`
- Body: `{plan?, is_active?, name?}` — partial update
- If `is_active → false`: all members get `force_logout` (delete their refresh_tokens). Log: `team.suspend`
- If `plan` changes: log `team.plan_change` with `{old_plan, new_plan}`
- Return: updated team

`DELETE /api/admin/teams/{id}`
- Preview mode without `?confirm=true`: returns `{members, experiments, inventory_items, animals, files_gb}`
- With `?confirm=true`: cascades through all team data. This is irreversible.
- Log: `team.delete` with full snapshot
- Return: `{deleted: true}`

`POST /api/admin/teams/{id}/regenerate-code`
- Generate new 6-char invite code, overwrite existing
- Log: `team.regenerate_code` with old code in detail
- Return: `{invite_code: "NEWCDE"}`

`POST /api/admin/teams/{id}/add-user`
- Body: `{user_id}`
- Force-adds a user to a team (support scenario: invite code expired/lost)
- Validates: user exists, user not already in a team (or error: `"Cet utilisateur appartient déjà à une équipe."`)
- Log: `team.force_add_user`

**System health:**

`GET /api/admin/system`
```json
{
  "services": {
    "postgres": {"status": "ok", "latency_ms": 2},
    "redis": {"status": "ok", "latency_ms": 1},
    "minio": {"status": "ok", "latency_ms": 8, "total_gb": 12.4, "bucket_objects": 4521}
  },
  "alert_engine": {
    "last_run": "2026-06-18T14:00:00Z",
    "next_run": "2026-06-18T20:00:00Z",
    "last_run_alerts_created": 3,
    "status": "ok"
  },
  "active_ws_connections": 7,
  "active_refresh_tokens": 23,
  "sentry_recent_errors": [{"title": "...", "count": 2, "last_seen": "..."}]
}
```

`POST /api/admin/system/trigger-alert-engine`
- Manually run the auto-alert engine immediately (for all teams)
- Returns: `{alerts_created: N, teams_checked: M, duration_ms: X}`

`GET /api/admin/system/storage-breakdown`
- Per-team MinIO storage usage
- Returns: `[{team_id, team_name, gb_used, file_count, top_extensions: [{ext, count, mb}]}]`

**Announcements:**

`GET /api/admin/announcements` — List all (active + expired)
`POST /api/admin/announcements`
- Body: `{title, message, level, target_teams?: [uuid], expires_at?}`
- `target_teams = []` → all teams
- Broadcasts `system_announcement` via WS to all affected teams
- Log: `announcement.create`

`PATCH /api/admin/announcements/{id}`
- Body: `{is_active?, expires_at?, message?}`

`DELETE /api/admin/announcements/{id}`

**Audit log:**

`GET /api/admin/audit-log`
- Query: `admin_id, action, target_type, date_from, date_to, page, limit`
- Returns: `{items: [{id, admin_name, action, target_type, target_id, detail, ip_address, created_at}], total, ...}`
- Read-only — no delete, no edit on audit log ever

#### Frontend — `layouts/admin.vue`

Completely separate layout from the regular app:
- Background: same `--bg: #070f1a` but with `--admin-accent: #ffab40` (orange) instead of cyan — visually unmistakable
- Left sidebar: 200px, orange-tinted links, items: Dashboard / Usuarios / Equipos / Sistema / Anuncios / Audit Log / ← Volver a la app
- Topbar: "NotaBene Admin" label in orange + admin user name + logout
- No circuit pattern background — clean solid dark

#### Frontend — `pages/admin/index.vue` — Platform Dashboard

**Row 1 — 4 KPI cards:**
1. Usuarios (total + new this week, icon people)
2. Equipos (total + plan breakdown badge, icon lab)
3. Almacenamiento (X.X GB used, icon storage)
4. Sesiones activas (refresh tokens alive, icon activity)

**Row 2 — 2 KPI cards:**
5. Experimentos (total + created this week)
6. Alertas sin resolver (total + critical count in red)

**2 area charts side by side:**
- "Nuevos registros / semana" (last 8 weeks)
- "Experimentos creados / semana" (last 8 weeks)

**Teams health table** (below charts):
- Columns: Team name, Plan badge, Members, Experiments, Last activity, Status
- Highlight rows: `last_activity_at > 30 days` → orange row (churn risk), `is_active: false` → red row (suspended)

#### Frontend — `pages/admin/users.vue` — User Management

**Filters row:** Search (email/name), Status (Todos/Activos/Suspendidos), Role dropdown, Has team toggle

**Table columns:**
- Avatar (initials) + Name + Email
- Role badge
- Team name (or "Sin equipo" in grey)
- Plan badge (from team)
- Registered date
- Last session (from most recent refresh_token created_at, or "Nunca")
- Status chip (Activo=green / Suspendido=red / Admin=orange crown icon)
- Actions: `⚠️ Suspender / ✅ Reactivar` | `👁 Impersonar` | `🗑 Eliminar`

**User detail slide-over panel** (right drawer, not modal):
- All user fields + edit inline (name, role, lab)
- Team card: team name, plan, member count → link to team detail
- Stats: N experiments, N notes, N active sessions
- Recent activity: last 5 experiments (title + date)
- Active sessions count + "Cerrar todas las sesiones" button
- Toggle `is_admin` switch (with confirm dialog: "¿Convertir en administrador de plataforma?")
- Danger zone: Suspend | Delete

**Impersonation flow:**
- Click "👁 Impersonar" → confirm dialog: "Entrarás como {name} durante 15 minutos. Esta acción queda registrada."
- On confirm → `POST /api/admin/users/{id}/impersonate` → open new tab with impersonation token
- New tab loads `/auth?impersonate=<token>` → orange persistent banner at top: "⚠️ Modo impersonación — {admin_name} viendo como {target_name}. Expira en XX:XX. Cerrar sesión"

#### Frontend — `pages/admin/teams.vue` — Team Management

**Filters:** Search (name), Plan (Todos/Free/Pro/Enterprise), Status (Todos/Activos/Suspendidos)

**Table columns:**
- Team name + invite code (monospace, partially masked: `ABC***`)
- Plan badge (Free=grey, Pro=blue, Enterprise=purple)
- Members (N)
- Experiments (N)
- Storage (X.X GB)
- Last activity (relative, colored: >30d=orange, >90d=red)
- Status (Activo=green / Suspendido=red)
- Actions: `✏️ Plan` | `🔄 Regenerar código` | `⚠️ Suspender` | `🗑 Eliminar`

**Team detail drawer** (right panel):
- Team metadata + edit name inline
- Plan selector (dropdown: Free / Pro / Enterprise) with "Guardar" button
- Members list: avatar, name, role, last session
- Stats: experiments, inventory, animals, protocols, storage
- "Añadir usuario por email" input (force-add support tool)
- "Regenerar código de invitación" button + confirm
- Danger zone: Suspend / Delete (with double-confirm modal showing what will be deleted)

#### Frontend — `pages/admin/system.vue` — System Health

**Services grid** (3 cards):
- PostgreSQL: status dot (green/red) + latency badge + DB size
- Redis: status dot + latency
- MinIO: status dot + latency + total GB + object count

**Alert engine card:**
- Last run: date/time + alerts created count
- Next run: countdown
- Status badge
- "▶️ Ejecutar ahora" button → triggers manual run, shows spinner, returns count

**WebSocket card:**
- Active connections count + "Active rooms" list

**Storage breakdown table:**
- Per-team: name, GB used, files count, top extensions
- Sorted by GB desc

**Recent Sentry errors** (if SENTRY_DSN configured):
- Last 5 error types with count + last seen date

#### Frontend — `pages/admin/announcements.vue`

**Active announcements list:** cards with title, level badge, targets (All / [team names]), expiry, edit + deactivate + delete buttons

**Create announcement modal:**
- Title, message (textarea), level (info/warning/critical — colored preview)
- "Para todos" toggle vs. team selector (multiselect chips)
- Expiry date picker (optional)
- Preview: shows how the banner will look to users

**Banner rendering in main app (regular users):**
- `TheTopbar.vue` polls `GET /api/announcements/active` on page load (no WS needed — infrequent)
- Renders a thin dismissible bar above the topbar:
  - info → `--cyan-dim` background, cyan border
  - warning → `--orange-l` background, orange border
  - critical → `--red-l` background, red border, not dismissible (persists until expires_at)

`GET /api/announcements/active` (public, auth required, no admin required):
- Returns active announcements for the current user's team or global ones
- Cached in Redis for 5 minutes

#### Frontend — `pages/admin/audit-log.vue`

**Filters:** Admin user, Action type, Date range
**Table:** Time | Admin name | Action (translated label) | Target | Detail (expandable JSON) | IP
**Action labels:**
```
user.ban          → "Cuenta suspendida"
user.unban        → "Cuenta reactivada"
user.impersonate  → "Impersonación iniciada"
user.force_logout → "Sesiones terminadas"
user.delete       → "Cuenta eliminada"
user.promote_admin → "Promovido a administrador"
team.suspend      → "Equipo suspendido"
team.unsuspend    → "Equipo reactivado"
team.delete       → "Equipo eliminado"
team.plan_change  → "Plan modificado"
team.regenerate_code → "Código regenerado"
team.force_add_user  → "Usuario añadido al equipo"
announcement.create  → "Anuncio publicado"
```
**No delete, no export** — audit log is sacred

#### `middleware/admin.ts`:
```typescript
export default defineNuxtRouteMiddleware((to) => {
  const auth = useAuthStore()
  if (!auth.user?.is_admin) {
    return navigateTo('/')
  }
})
```
Apply to all `/admin/*` pages via `definePageMeta({ middleware: ['auth', 'admin'] })`.

#### Security considerations specific to admin:
- `require_admin` dep in every `/api/admin/*` route — no exception
- Impersonation tokens have `impersonated_by` claim — all write endpoints check and reject impersonated sessions (`403 Forbidden — impersonation is read-only`)
- Admin audit log writes are fire-and-forget (async, never block the response if it fails) but must not be skippable
- Rate limit admin endpoints: 30 req/min (admin is one user, high burst okay but cap it)
- `is_admin` flag can only be changed by another `is_admin` user (never self-assign via API)

#### Backend Tests (`tests/test_admin.py`):
```python
async def test_admin_stats_requires_admin(authenticated_client)
async def test_admin_stats_success(admin_client)
async def test_list_users_as_admin(admin_client)
async def test_list_users_forbidden_regular_user(authenticated_client)
async def test_suspend_user(admin_client)
async def test_suspend_forces_logout(admin_client)
async def test_cannot_suspend_self(admin_client)
async def test_delete_user_preview(admin_client)
async def test_delete_user_confirm(admin_client)
async def test_impersonate_creates_audit_log(admin_client)
async def test_list_teams_as_admin(admin_client)
async def test_change_team_plan(admin_client)
async def test_regenerate_invite_code(admin_client)
async def test_create_announcement(admin_client)
async def test_audit_log_populated_after_actions(admin_client)
async def test_audit_log_is_readonly(admin_client)
```

**Success criteria:** Admin login → see platform KPIs with real data. Suspend user → their session terminates. Impersonate → red banner in new tab. Change team plan → reflected immediately. Audit log captures all actions. Regular users get 403 on all `/api/admin/*` endpoints.

---

## 14. Branch Dependency Graph

```
0: infra-docker
1: backend-foundation ← 0
2: auth-backend ← 1           (schema: is_admin, is_active on users; plan, is_active, last_activity_at on teams)
3: auth-frontend ← 2
4: teams ← 3
5: files-minio ← 1
6: experiments ← 4, 5         (includes projects + figures)
7: inventory ← 4
8: animals ← 4
9: protocols ← 4, 6
10: alerts ← 7, 8
11: dashboard ← 6, 7, 8, 10
12: settings ← 3
13: realtime-polish ← 6, 10
14: prod-hardening ← all
15: admin-panel ← 2, 4, 11    (schema migration: admin_audit_log, system_announcements)
```

**Parallelism:**
- Branches 7, 8, 12 can be developed in parallel after branch 4.
- Branch 5 can be developed in parallel with branches 3 and 4.
- Branches 9, 10 can be developed in parallel after branch 6 and their direct deps.
- Branch 15 can be developed in parallel with branch 14 (both depend on all core modules being done).

### Recommended Order (updated 2026-06-19 — branches 0–10 ✅ complete, Branch 11 next)

| Step | Branch | Status | Notes |
|------|--------|--------|-------|
| ✅ 1 | Animals Frontend (Branch 8 close) | **DONE** — PR #27 merged | 7 components, 6-tab page, full CRUD |
| ✅ 2 | Branch 9 — Protocols | **DONE** — PR #28 merged | 11 endpoints, grid/list page, 22 tests |
| ✅ 3 | Branch 10 — Alerts | **DONE** — PR #29 open (conflict resolved) | Engine + 6 endpoints + WS + 16 tests |
| → 4 | Branch 11 — Dashboard | **NEXT** | KPIs + charts, needs cache_service.py |
| 5 | Branch 12 — Settings polish | Pending | Tiny — profile save + language persistence |
| 6 | Branch 13 — Realtime Polish | Pending | `useWebSocket` composable + WS indicator topbar |
| 7 | Branch 15 — Admin Panel | Pending | Large — 6 pages, separate layout, audit log |
| 8 | Branch 14 — Prod Hardening | Pending | Last before deploy: security headers, structlog, backup |

**Remaining infrastructure to implement:**
- `backend/services/cache_service.py` — Redis helper (needed by Branch 11)
- `backend/core/middleware.py` — RequestID + Timing (Branch 14)
- `frontend/composables/useWebSocket.ts` — auto-reconnect (Branch 13)
- `frontend/assets/css/animations.css` — keyframes (Branch 13)

---

## 15. Complete Feature Checklist

Use this to verify nothing is missed before shipping.

### ✅ Auth & Users
- [x] Register with email/password/name/role/lab
- [x] Login with email/password
- [x] JWT access + refresh token rotation
- [x] Protected routes (frontend + backend)
- [x] Profile update (name, lab)
- [x] Logout (token revocation)

### ✅ Teams
- [x] Create team with 6-char invite code
- [x] Join team with code
- [x] View team members with permissions
- [x] Kick member (creator only)
- [x] Leave team
- [x] Disband team (creator only)
- [x] Permissions toggle per member per module
- [x] Access grants (who can see whose notebook)
- [x] Member notebook view

### ✅ Projects
- [x] Create/edit/archive/delete projects
- [x] Filter experiments by project
- [ ] Drag-and-drop experiment into project
- [x] Project CRUD from experiment creation modal

### ✅ Experiments
- [x] Create (with PDF import, templates, antibody table)
- [x] List with search + project filter
- [x] Detail page with 7 tabs
- [x] Status cycling (Planifiée → En cours → Terminée → Suspendue)
- [x] Steps toggle (with WS broadcast + history)
- [x] Notes/Results with 5 types + voice dictation
- [x] Photos (upload + compression + lightbox + delete)
- [x] Reagents (BOM: link inventory items, manual entry, save)
- [x] Animals used (link from registry, role, euthanasia trigger)
- [x] Files (upload to MinIO, view, download, delete, category)
- [x] Discussion (real-time chat with @mentions)
- [x] Figures (numbered, layout, images, sub-labels)
- [x] History log
- [ ] Export PDF (print)
- [x] Export Word (scientific report)
- [x] Edit experiment
- [x] Delete experiment (cascade MinIO)

### ✅ Inventory
- [x] Create/edit/delete items
- [x] Status auto-calculation from dates
- [x] CSV/Excel import with column mapping wizard
- [x] Add lot to existing item
- [x] Orders CRUD
- [x] Receive order (updates inventory quantity)
- [x] Alerts tab (auto-generated from stock/expiry/orders)

### ✅ Animals — Backend ✅ / Frontend ✅
- [x] Backend: animals, matings, litters, cohorts, stats, import, notes, weaning endpoints (api/animals.py — 20+ routes)
- [x] `pages/animals.vue` with 6-tab sub-navigation (Registre / Accouplements / Portées / Cohortes / Statistiques / Archivés)
- [x] `stores/animals.ts`
- [x] AnimalModal + AnimalDetailModal (with Fiche / Notes / Historique tabs)
- [x] Weaning alert chip + "Marquer comme sevré" (frontend side)
- [x] MatingModal + Accouplements view
- [x] LitterModal + Portées view (with animals table inside litter detail)
- [x] CohortModal + Cohortes view (add/remove animals, CSV export button)
- [x] AnimalStatsView (10 KPI cards + 4 Chart.js charts)
- [x] AnimalPickerModal (for linking animals in experiments)
- [x] Import wizard (3-step, same pattern as inventory)
- [x] Export stats CSV

### ✅ Protocols
- [x] Backend: schemas, repository, 11 API endpoints (api/protocols.py)
- [x] `stores/protocols.ts` with full CRUD, tag/category filters, import
- [x] `pages/protocols.vue` — grid/list toggle, debounced search, tag cloud, archived toggle
- [x] ProtocolCard (category-colour-coded, badges, tag chips)
- [x] ProtocolModal (3-tab form: General / Étapes / Réactifs)
- [x] ProtocolPreview (numbered steps, reagents block, link/edit actions)
- [x] ProtocolImportModal (JSON paste + manual table modes)
- [x] Create/edit/delete + archive/unarchive + duplicate
- [x] Link to experiment (snapshot + usage_count++)
- [x] Import from JSON (max 500 rows)
- [x] 22 backend tests

### ✅ Alerts
- [x] `services/ws_manager.py` — WebSocket connection manager singleton (team-scoped broadcast)
- [x] `services/alert_engine.py` — APScheduler 6h: inventory stock/expiry/expired + order overdue + animal weaning
- [x] `schemas/alerts.py` — ManualAlertCreate, AlertOut, AlertPaginated, AlertStats
- [x] `repositories/alert_repo.py` — list_for_team (5 tabs), stats aggregation, resolve, bulk_resolve_auto
- [x] `api/alerts.py` — 6 REST endpoints + WebSocket /api/alerts/ws
- [x] Auto-alert deduplication via SHA-256 alert_key (upsert, no duplicates)
- [x] Manual alerts with destinations + mentions
- [x] 5-tab filter (Toutes / Auto / Manuelles / Mentions / Résolues)
- [x] Resolve alert (+ WS broadcast)
- [x] `stores/alerts.ts` with WS event handler
- [x] `pages/alerts.vue` — 5 tabs, level filter, pagination, stats badges
- [x] AlertCard (level colour-coded, priority chip, resolve/delete actions)
- [x] ManualAlertModal (create form with title/message/level/priority/category/deadline)
- [x] i18n keys added (fr.json + en.json)
- [x] 16 backend tests

### ✅ Dashboard
- [x] `services/cache_service.py` — Redis get/set/delete helper (TTL 60s)
- [x] `schemas/dashboard.py` — DashboardStats, RecentExperiment, RecentAlert
- [x] `api/dashboard.py` — GET /api/dashboard/stats (cached per team_id)
- [x] `stores/dashboard.ts` — Pinia store with client-side 60s dedup
- [x] 4 stat cards (experiments/inventory/alerts/team) with live data
- [x] Recent experiments list (clickable, → /experiments/{id})
- [x] Recent alerts list (colour-coded by level)
- [x] Animals mini panel (to wean + active matings + live count)
- [x] Doughnut chart (Chart.js, experiments by status, dynamic import)
- [x] Greeting with first name + date in fr-BE/en-GB locale
- [x] i18n keys added (fr + en)

### ✅ Settings (Branch 12)
- [x] Profile edit (name, role, lab) → PATCH /api/auth/me → user store updated immediately
- [x] Email readonly (cannot be changed)
- [x] Dirty tracking — save button disabled when nothing changed, cancel restores
- [x] Success toast "Profil mis à jour ✓" disappears after 3s (CSS Transition)
- [x] Avatar initials display (first letters of name)
- [x] Account info card (member since, team name, admin/member badge)
- [x] Language toggle FR/EN persisted in `localStorage` key `notabene_lang`
- [x] `plugins/i18n-locale.client.ts` — restores locale on every app load (fixes flash)
- [x] `assets/css/main.css` — added semantic aliases (`--color-*`, `--spacing-*`, `--radius-*`, `--font-*`, `--shadow-*`) mapping to canonical vars; fixes all Branch 9–15 components
- [x] i18n keys added (fr + en)

### Admin Panel
- [ ] Platform KPI dashboard (users, teams, storage, sessions, experiments/week chart)
- [ ] User list with search + filters (status, role, team)
- [ ] User detail drawer (stats, sessions, activity)
- [ ] Suspend / reactivate user (force-logout on suspend)
- [ ] Delete user with GDPR cascade (preview + confirm)
- [ ] Impersonate user (15-min token, read-only, audit logged, red banner)
- [ ] Promote/demote admin flag
- [ ] Team list with search + filters (plan, status)
- [ ] Team detail drawer (members, stats, storage)
- [ ] Change team plan (Free/Pro/Enterprise)
- [ ] Suspend/reactivate team
- [ ] Delete team (preview + double-confirm)
- [ ] Regenerate team invite code
- [ ] Force-add user to team (support tool)
- [ ] System health view (DB/Redis/MinIO status + latency)
- [ ] Alert engine status + manual trigger
- [ ] Storage breakdown per team
- [ ] Create/edit/deactivate system announcements (banner shown to all users)
- [ ] Immutable audit log of all admin actions
- [ ] Admin middleware (`is_admin: true` guard on all /admin/* routes)
- [ ] Separate admin layout (orange accent, distinct from regular app)
- [ ] `make create-admin EMAIL=...` bootstrap command

### ✅ Infrastructure
- [x] Docker Compose dev
- [x] Docker Compose prod with Traefik
- [x] Alembic migrations
- [x] MinIO bucket setup
- [x] Redis pub/sub for WS
- [ ] Sentry error tracking
- [ ] Rate limiting on auth
- [ ] Backup script
- [x] Health endpoint (checks all services)

---

## 16. Estimated Timeline (1 developer)

| Week | Branches | Focus |
|------|----------|-------|
| 1 | 0, 1, 2, 3 | Infrastructure + auth (full stack) — add is_admin/is_active in Branch 2 migration |
| 2 | 4, 5, 12 | Teams + MinIO + Settings |
| 3–4 | 6 | Experiments (largest branch) |
| 5 | 7, 8 | Inventory + Animals |
| 6 | 9, 10, 11 | Protocols + Alerts + Dashboard |
| 7 | 13, 14 | Realtime polish + Prod hardening |
| 8 | 15 | Admin panel (parallel with prod-hardening if 2 devs) |

---

*Last updated: June 2026 (v2.2 — animals checklist corrected, recommended implementation order added) — Stack: Nuxt 3 + FastAPI + PostgreSQL + Redis + MinIO + Docker + Traefik v2.11*
*Prototype analyzed: `old-version/notabene-app.html` (7,300 lines, Firebase-based)*
*Current progress: 53% — branches 0–8 backend complete, animals frontend pending, branches 9–15 not started*
