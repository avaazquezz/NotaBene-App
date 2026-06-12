# NotaBene — AI Development Guide

> **Purpose:** This is the master reference for any AI assistant developing NotaBene features. It contains every architectural decision, convention, schema, module specification, and business logic detail. When developing any feature, read this entire document first. Follow it exactly. Do not deviate.

---

## 1. Project Identity

**NotaBene** is a digital laboratory notebook for scientific research teams at European universities (primarily ULiège, Belgium). Researchers use it to manage experiments, inventory, lab animals, protocols, alerts, and team collaboration — all in real-time.

**Origin:** Rebuilt from a single 7,341-line HTML file using Firebase. Now a professional full-stack application — self-hosted, GDPR-compliant, zero cloud dependency.

---

## 2. Tech Stack (Immutable)

| Layer | Technology | Version |
|-------|-----------|---------|
| Frontend | Nuxt 3 (SSR mode) | 3.x |
| State management | Pinia | latest |
| i18n | @nuxtjs/i18n | latest |
| CSS | Pure CSS with CSS custom properties | — |
| Backend | FastAPI | 0.11x |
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

### Hard Constraints
- **Traefik MUST be v2.11** — v3.x has a confirmed bug with Docker 29.x. Never upgrade.
- **Zero Firebase** — No Google Cloud dependency anywhere.
- **Files NEVER in the database** — All files go to MinIO. DB stores only `minio_key` references.
- **No localStorage for auth tokens** — Use httpOnly cookies or Pinia memory with refresh token rotation.

---

## 3. Repository Structure

```
notabene/
├── frontend/                     # Nuxt 3 (SSR)
│   ├── assets/css/
│   │   ├── main.css              # CSS variables from original HTML
│   │   └── animations.css        # Keyframes: spin, pulse, circuit-bg
│   ├── components/
│   │   ├── ui/                   # AppModal, AppBadge, AppButton, AppTable, AppDropdown,
│   │   │                         # AppFileUpload, AppToast, AppConfirm, AppEmptyState, AppTagInput
│   │   ├── layout/               # TheSidebar, TheTopbar
│   │   └── modules/              # Per-module components (see each branch)
│   ├── composables/              # useAuth, useApi, useWebSocket, useFileUpload,
│   │                             # useSpeechRecognition, usePdfParser
│   ├── pages/                    # File-based routing (see each branch)
│   ├── stores/                   # Pinia: auth, team, experiments, inventory, animals,
│   │                             # protocols, alerts
│   ├── types/index.ts            # All TypeScript interfaces
│   ├── middleware/auth.ts        # Route guard
│   ├── plugins/api.ts            # Global $api (ofetch configured)
│   ├── locales/                  # fr.json, en.json
│   ├── nuxt.config.ts
│   └── Dockerfile
├── backend/                      # FastAPI
│   ├── app/
│   │   ├── api/                  # Route files (one per module)
│   │   ├── models/               # SQLAlchemy models
│   │   ├── schemas/              # Pydantic schemas
│   │   ├── services/             # Business logic (auth, minio, redis, alerts, ws_manager)
│   │   ├── core/                 # config, database, security, deps
│   │   └── main.py
│   ├── alembic/
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── docker/
│   ├── docker-compose.yml
│   ├── docker-compose.prod.yml
│   └── traefik/
├── .env.example
├── Makefile
└── README.md
```

---

## 4. Complete Database Schema

All primary keys are UUID. All timestamps are TIMESTAMPTZ. No soft deletes.

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    role VARCHAR(100) DEFAULT 'Chercheur',
    lab VARCHAR(255),
    hashed_password VARCHAR(255) NOT NULL,
    team_id UUID,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE teams (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    invite_code VARCHAR(10) UNIQUE NOT NULL,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

ALTER TABLE users ADD CONSTRAINT fk_users_team FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE SET NULL;

CREATE TABLE team_members (
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    permissions JSONB DEFAULT '{"experiments":true,"inventory":true,"animals":true,"protocols":true,"alerts":true}',
    joined_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (team_id, user_id)
);

CREATE TABLE projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE experiments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    project_id UUID REFERENCES projects(id) ON DELETE SET NULL,
    title VARCHAR(500) NOT NULL,
    type VARCHAR(255),
    goal TEXT,
    readout TEXT,
    description TEXT,
    protocol_text TEXT,
    status VARCHAR(50) DEFAULT 'En cours',
    tags TEXT[] DEFAULT '{}',
    antibodies JSONB DEFAULT '[]',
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
    completed_at TIMESTAMPTZ
);

CREATE TABLE exp_notes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    exp_id UUID REFERENCES experiments(id) ON DELETE CASCADE NOT NULL,
    author_id UUID REFERENCES users(id) ON DELETE SET NULL,
    author_name VARCHAR(255) NOT NULL,
    text TEXT NOT NULL,
    note_type VARCHAR(50) DEFAULT 'note',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE exp_files (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    exp_id UUID REFERENCES experiments(id) ON DELETE CASCADE NOT NULL,
    filename VARCHAR(500) NOT NULL,
    minio_key VARCHAR(1000) NOT NULL,
    category VARCHAR(100) DEFAULT 'Autre',
    size_bytes BIGINT,
    content_type VARCHAR(255),
    uploaded_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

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
    status VARCHAR(50) DEFAULT 'Neuf',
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
    status VARCHAR(50) DEFAULT 'a_commander',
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

CREATE TABLE animals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    animal_id VARCHAR(100) NOT NULL,
    species VARCHAR(255),
    sex VARCHAR(50),
    genotype VARCHAR(500),
    cage VARCHAR(100),
    colony VARCHAR(255),
    birth_date DATE,
    entry_date DATE,
    status VARCHAR(50) DEFAULT 'Vivant',
    usage VARCHAR(255),
    exp_id UUID REFERENCES experiments(id) ON DELETE SET NULL,
    notes TEXT,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE NOT NULL,
    title VARCHAR(500),
    message TEXT NOT NULL,
    level VARCHAR(50) DEFAULT 'info',
    priority VARCHAR(50) DEFAULT 'medium',
    category VARCHAR(100),
    source VARCHAR(100),
    destinations UUID[] DEFAULT '{}',
    resolved BOOLEAN DEFAULT FALSE,
    resolved_at TIMESTAMPTZ,
    resolved_by UUID REFERENCES users(id) ON DELETE SET NULL,
    deadline DATE,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE refresh_tokens (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE NOT NULL,
    token VARCHAR(500) UNIQUE NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

---

## 5. CSS Design System (from original HTML)

```css
:root {
  --bg: #0e1117;
  --surface: #161b22;
  --surface2: #1c2333;
  --border: #2a3142;
  --text: #e6edf3;
  --text2: #8b949e;
  --muted: #8b949e;
  --cyan: #00e5ff;
  --cyan-dim: rgba(0,229,255,.12);
  --green: #3fb950;
  --green-l: rgba(63,185,80,.12);
  --red: #f85149;
  --yellow: #d29922;
  --blue: #58a6ff;
  --blue-l: rgba(88,166,255,.12);
  --purple: #bc8cff;
  --purple-l: rgba(188,140,255,.12);
  --orange: #f0883e;
  --orange-l: rgba(240,136,62,.12);
}
```

Badge mappings: `.badge-blue` (En cours), `.badge-green` (Terminée/Neuf/Vivant), `.badge-red` (Suspendue/Expiré/Euthanasié), `.badge-yellow` (Proche péremption), `.badge-grey` (default), `.badge-purple` (categories).

---

## 6. Coding Conventions

- **Python:** snake_case everywhere. Type hints on every function. HTTPException with clear messages. Async throughout.
- **Vue:** `<script setup lang="ts">`, PascalCase components, kebab-case pages, `<style scoped>`.
- **Pinia stores:** `use{Module}Store` naming. Actions are async functions that call the API.
- **API calls:** All go through `composables/useApi.ts` which auto-attaches the JWT header.
- **Commits:** Conventional Commits: `feat:`, `fix:`, `refactor:`, `chore:`, `docs:`, `test:`
- **Branches:** `feature/{name}` → PR → merge to `main`. Always branch from latest `main`.
- **i18n rule:** NEVER modify key names — only values.

---

## 7. Development Branches — Ultra-Detailed Specifications

> **Each branch below is a complete implementation spec.** An AI assistant receiving this document should be able to implement any branch fully without additional questions. Dependencies between branches are strict — follow the order.

---

### BRANCH 0: `feature/infra-docker`
**Depends on:** nothing
**Goal:** `make dev` starts all 5 services, all healthy.

#### Files to create:

**`docker/docker-compose.yml`** — 6 services:
- `postgres` — image `postgres:16-alpine`, volume `postgres_data:/var/lib/postgresql/data`, healthcheck `pg_isready`
- `redis` — image `redis:7-alpine`, command `redis-server --appendonly yes`, volume `redis_data:/data`, healthcheck `redis-cli ping`
- `minio` — image `minio/minio:latest`, command `server /data --console-address ":9001"`, volume `minio_data:/data`, healthcheck `curl -f http://localhost:9000/minio/health/live`
- `backend` — build from `../backend/Dockerfile`, depends_on postgres+redis+minio (service_healthy), env_file `../.env`
- `frontend` — build from `../frontend/Dockerfile`, depends_on backend, env_file `../.env`
- All on network `notabene_net`

**`docker/docker-compose.prod.yml`** — Same but with Traefik labels:
- `backend`: `Host(\`${DOMAIN}\`) && PathPrefix(\`/api\`)`, entrypoint `websecure`, certresolver `letsencrypt`, port 8000
- `frontend`: `Host(\`${DOMAIN}\`)`, entrypoint `websecure`, certresolver `letsencrypt`, port 3000
- Network `notabene_net` set as `external: true` (uses existing Traefik network on the VPS)

**`Makefile`** — Targets: `dev`, `prod`, `rebuild`, `logs`, `shell-backend`, `shell-db`, `migrate`, `test`, `backup`, `down`

**`.env.example`** — All variables: POSTGRES_*, REDIS_URL, MINIO_*, SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES, REFRESH_TOKEN_EXPIRE_DAYS, BACKEND_URL, FRONTEND_URL, ENVIRONMENT, DOMAIN, ACME_EMAIL

**`.gitignore`** — `.env`, `__pycache__`, `node_modules`, `.nuxt`, `.output`, `*.pyc`, `.pytest_cache`, `postgres_data`, `redis_data`, `minio_data`

**`backend/Dockerfile`** — Python 3.12-slim, pip install requirements.txt, CMD uvicorn app.main:app --host 0.0.0.0 --port 8000
**`frontend/Dockerfile`** — node:20-alpine, npm install, npm run build, CMD node .output/server/index.mjs

**Success criteria:** `make dev` → all containers healthy. `curl localhost:8000/api/health` returns 200. `curl localhost:3000` returns Nuxt HTML.

---

### BRANCH 1: `feature/backend-foundation`
**Depends on:** Branch 0
**Goal:** FastAPI running with PostgreSQL + Redis connection, all models created via Alembic.

#### Backend files to create:

**`backend/requirements.txt`:**
```
fastapi[standard]==0.115.0
uvicorn[standard]==0.30.0
sqlalchemy[asyncio]==2.0.35
asyncpg==0.29.0
alembic==1.13.2
pydantic==2.9.0
pydantic-settings==2.5.0
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.9
redis==5.1.0
minio==7.2.9
httpx==0.27.0
pytest==8.3.0
pytest-asyncio==0.24.0
apscheduler==3.10.4
websockets==13.0
```

**`backend/app/core/config.py`:**
- Class `Settings(BaseSettings)` with all env vars typed
- `model_config = SettingsConfigDict(env_file=".env")`
- Properties: `DATABASE_URL` → `postgresql+asyncpg://{user}:{password}@{host}:{port}/{db}`

**`backend/app/core/database.py`:**
- `create_async_engine(settings.DATABASE_URL)`
- `async_sessionmaker` with `expire_on_commit=False`
- `async def get_db()` generator for FastAPI Depends

**`backend/app/core/security.py`:**
- `pwd_context = CryptContext(schemes=["bcrypt"])` for hash/verify
- `create_access_token(data: dict)` → JWT with exp
- `create_refresh_token(data: dict)` → JWT with longer exp
- `decode_token(token: str)` → payload or raise

**`backend/app/core/deps.py`:**
- `get_current_user` — extracts Bearer token, decodes JWT, queries user from DB
- `get_team_member` — extends `get_current_user`, verifies user.team_id is not null

**`backend/app/models/__init__.py`:** Import all models (required for Alembic)

**`backend/app/models/`:** One file per table. Every model uses `mapped_column`, UUID primary key, relationships.

**`backend/app/main.py`:**
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="NotaBene API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

# Include routers
# app.include_router(auth.router)  # added in branch 2

@app.get("/api/health")
async def health():
    return {"status": "ok"}
```

**Alembic setup:**
- `alembic init alembic`
- Configure `alembic/env.py` for async with `run_async_migrations`
- First migration: `alembic revision --autogenerate -m "initial schema"` creates ALL tables from section 4

**Success criteria:** `make migrate` applies all tables. `GET /api/health` returns 200. `make shell-db` → `\dt` shows all 14 tables.

---

### BRANCH 2: `feature/auth-backend`
**Depends on:** Branch 1
**Goal:** Complete authentication system with tests.

#### Endpoints to implement:

**`POST /api/auth/register`**
- Body: `{email, password, name, role?, lab?}`
- Validate: email format, password ≥ 6 chars, email not already registered
- Hash password with bcrypt
- Create user in DB
- Generate access token (60 min) + refresh token (7 days)
- Store refresh token in `refresh_tokens` table
- Return: `{access_token, refresh_token, user: {id, email, name, role, lab}}`
- Error messages (matching original HTML):
  - Email duplicate: "Cet email est déjà utilisé."
  - Weak password: "Mot de passe trop court (6 car. min)."
  - Missing fields: "Veuillez remplir tous les champs."

**`POST /api/auth/login`**
- Body: `{email, password}`
- Find user by email, verify password with bcrypt
- Generate new tokens, store refresh token
- Clean up expired refresh tokens for this user
- Return: same as register
- Error messages:
  - User not found: "Aucun compte trouvé."
  - Wrong password: "Email ou mot de passe incorrect."

**`POST /api/auth/refresh`**
- Body: `{refresh_token}`
- Find token in DB, verify not expired
- Delete old refresh token (rotation!)
- Generate new access + refresh tokens
- Store new refresh token
- Return: `{access_token, refresh_token}`

**`POST /api/auth/logout`**
- Body: `{refresh_token}`
- Delete refresh token from DB
- Return: `{message: "ok"}`

**`GET /api/auth/me`**
- Requires: Bearer token
- Return: `{id, email, name, role, lab, team_id, created_at}`

**`PATCH /api/auth/me`**
- Requires: Bearer token
- Body: `{name?, role?, lab?}` — partial update
- Return: updated user

#### JWT Payload:
```json
{"sub": "user-uuid-string", "exp": 1234567890, "iat": 1234567890}
```

#### Tests (`tests/test_auth.py`):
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

### BRANCH 3: `feature/auth-frontend`
**Depends on:** Branch 2
**Goal:** Working login/signup, protected routes, sidebar+topbar layout, i18n configured.

#### Nuxt config (`nuxt.config.ts`):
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
Copy ALL CSS variables from section 5. Also copy the complete badge system, button styles, form input styles, modal styles, table styles, card styles, stat-card styles, and layout grid from the original HTML. This is the entire design system.

#### `plugins/api.ts`:
Configure `$fetch` (ofetch) with:
- `baseURL` from runtime config
- Auto-attach `Authorization: Bearer {token}` from auth store
- On 401: attempt token refresh, retry request, or redirect to /auth

#### `stores/auth.ts` (Pinia):
```typescript
State: { user, accessToken, refreshToken, isAuthenticated }
Actions: login(email, password), register(email, password, name, role, lab),
         logout(), refreshToken(), fetchMe()
```

#### `middleware/auth.ts`:
- If no token in store → redirect to `/auth`
- If token exists but user not loaded → call `fetchMe()`

#### `pages/auth.vue`:
Reproduce the EXACT login/signup UI from the original HTML:
- Two tabs: "Connexion" / "Inscription"
- Login form: email + password + error message area + "Se connecter" button
- Signup form: name + email + password + role dropdown (Chercheur/Technicien/PhD/Postdoc/PI/Étudiant) + lab name + "Créer mon compte" button
- Same dark theme, circuit-pattern background animation, NotaBene logo with microscope SVG icon
- Error messages displayed inline (not alert/toast)
- The signup role dropdown options: Chercheur, Technicien, PhD, Postdoc, PI, Étudiant

#### `layouts/default.vue`:
- Left sidebar (`TheSidebar.vue`) + Top bar (`TheTopbar.vue`) + main content slot
- Sidebar: nav-grid with 8 icon buttons (dashboard, experiments, inventory, animals, protocols, team, alerts, settings)
- Each nav-item has an SVG icon + label + optional badge (alerts count)
- Sidebar collapses on mobile with hamburger toggle
- Topbar: shows user avatar (initials), user name, team name, language toggle button (FR/EN)
- Avatar = first letters of name, uppercased, on colored circle

#### `locales/fr.json` and `locales/en.json`:
Extract ALL translation keys from the original HTML. The original uses a `t()` function with keys like:
- `nav_dashboard`, `nav_experiments`, `nav_inventory`, `nav_animals`, `nav_protocols`, `nav_team`, `nav_alerts`, `nav_settings`
- `dash_stat_exp`, `dash_stat_inv`, `dash_stat_alerts`, `dash_stat_team`, `dash_in_progress`, `dash_low_stock`, `dash_total`, `dash_no_team`, `dash_no_exp_short`, `dash_no_alert`
- `exp_col_title`, `exp_col_type`, `exp_col_status`, `exp_col_progress`, `exp_col_created`, `exp_no_result`, `exp_empty_create`
- `inv_col_name`, `inv_col_cat`, `inv_col_supplier`, `inv_col_ref`, `inv_col_qty`, `inv_col_status`, `inv_col_expiry`, `inv_col_loc`, `inv_empty`, `inv_empty_add`, `inv_lot_label`
- `anim_col_id`, `anim_col_species`, `anim_col_sex`, `anim_col_geno`, `anim_col_colony`, `anim_col_status`, `anim_col_usage`, `anim_col_cage`, `anim_col_notes`, `anim_empty`, `anim_empty_add`, `anim_add_title`, `anim_edit_title`
- All alert, team, protocol, and settings keys

**Success criteria:** Login works. Sidebar visible. Clicking nav items changes route. FR/EN toggle works. Unauthenticated access redirects to /auth. Logout clears state and redirects.

---

### BRANCH 4: `feature/teams`
**Depends on:** Branch 3
**Goal:** Full team management with invite codes and permissions.

#### Backend endpoints:

**`POST /api/teams`** — Create team
- Body: `{name}`
- Generate 6-character uppercase alphanumeric invite code: `Math.random().toString(36).substring(2,8).toUpperCase()` equivalent in Python
- Create team, add creator to team_members with all permissions true
- Update user's `team_id`
- Return: `{team}` with code

**`POST /api/teams/join`** — Join with code
- Body: `{invite_code}`
- Validate: code is 6 chars, exists in DB
- Error if code not found: "Code invalide. Vérifiez et réessayez."
- Add user to team_members with default permissions (all true)
- Update user's `team_id`

**`GET /api/teams/me`** — Current user's team + members
- Return: `{team, members: [{id, name, email, role, lab, permissions}]}`

**`PATCH /api/teams/:id/members/:uid/permissions`**
- Body: `{permissions: {experiments: bool, inventory: bool, animals: bool, protocols: bool, alerts: bool}}`
- Only team creator can change permissions

**`DELETE /api/teams/:id/members/:uid`** — Kick member
- Only team creator can kick. Cannot kick self.
- Remove from team_members, set user's team_id to null

**`POST /api/teams/:id/leave`** — Current user leaves
- Remove from team_members, set team_id to null

**`DELETE /api/teams/:id`** — Disband team
- Only creator. Set ALL members' team_id to null. Delete team_members entries. Delete team.

#### Frontend — `pages/team.vue`:

**Empty state (no team):**
Large SVG people icon + "Vous n'avez pas encore d'équipe" heading + description text + two buttons:
- "Créer une équipe" → opens create modal (input: team name)
- "Rejoindre avec un code" → opens join modal (input: 6-char code, error display area)

**Team view (has team):**
- Header: team name + action buttons (copy invite code, permissions button if creator, disband/leave button)
- Invite code displayed in a styled code-box with copy button
- Member grid: cards with avatar (initials on colored circle), name, email, role badge, lab, "📓 Voir cahier" button, "Retirer" button (only for creator, not for self)
- Role badge colors: PhD=badge-blue, Postdoc=badge-purple, Technicien=badge-orange, PI=badge-green

**Copy code:** Copies invite code to clipboard with confirmation message.

**Success criteria:** Create team → get code → another user joins with code → both see each other → creator can kick → creator can disband.

---

### BRANCH 5: `feature/files-minio`
**Depends on:** Branch 1
**Goal:** File upload/download system via MinIO.

#### Backend service — `services/minio_service.py`:
```python
class MinIOService:
    def __init__(self):
        self.client = Minio(settings.MINIO_HOST + ":" + settings.MINIO_PORT,
                           access_key=settings.MINIO_ROOT_USER,
                           secret_key=settings.MINIO_ROOT_PASSWORD,
                           secure=False)
        self.bucket = settings.MINIO_BUCKET

    async def ensure_bucket(self):
        if not self.client.bucket_exists(self.bucket):
            self.client.make_bucket(self.bucket)

    async def upload(self, file: UploadFile, prefix: str) -> dict:
        key = f"{prefix}/{uuid4()}_{file.filename}"
        data = await file.read()
        self.client.put_object(self.bucket, key, io.BytesIO(data), len(data), content_type=file.content_type)
        return {"minio_key": key, "filename": file.filename, "size": len(data), "content_type": file.content_type}

    def get_presigned_url(self, key: str, expires=timedelta(minutes=15)) -> str:
        return self.client.presigned_get_object(self.bucket, key, expires=expires)

    def delete(self, key: str):
        self.client.remove_object(self.bucket, key)
```

#### Endpoints:
**`POST /api/files/upload`** — Multipart file upload
- Validate: file type in allowed list (pdf, png, jpg, jpeg, webp, csv, xlsx, txt)
- Validate: size ≤ 50MB
- Upload to MinIO with prefix
- Return: `{minio_key, filename, size, content_type, url}`

**`GET /api/files/{key:path}/url`** — Get presigned URL (15 min)
**`DELETE /api/files/{key:path}`** — Delete from MinIO

#### MinIO bucket structure:
```
notabene-files/
├── experiments/{exp_id}/{uuid}_{filename}
└── protocols/{proto_id}/{uuid}_{filename}
```

**Success criteria:** Upload a PDF → get minio_key → get presigned URL → file downloads correctly → delete works.

---

### BRANCH 6: `feature/experiments`
**Depends on:** Branches 4, 5
**Goal:** Complete experiment management — THE LARGEST BRANCH.

This is the most complex module. The original HTML has ~2000 lines dedicated to experiments.

#### Backend endpoints:

**`GET /api/experiments`**
- Query params: `project_id`, `status`, `search`, `page` (default 1), `limit` (default 20)
- Filter by current user's team_id
- Search matches title, type, tags
- Return: `{items: [], total, page, pages}`

**`POST /api/experiments`**
- Body: all experiment fields + `steps: [{description: str}]`
- Create experiment + exp_steps in a single transaction
- Auto-add history entry: `{event: "created", date, author}`
- Return: created experiment with steps

**`GET /api/experiments/:id`**
- Return: experiment with all related data: steps, notes, files (with presigned URLs)
- Verify user belongs to the same team

**`PATCH /api/experiments/:id`**
- Partial update. Track changes in history: compare old vs new for fields title, type, goal, status, tags. Generate diff string like "Titre: 'old' → 'new' | Statut: 'En cours' → 'Terminée'"

**`DELETE /api/experiments/:id`**
- Also delete all exp_steps, exp_notes, exp_files (+ MinIO objects) in cascade

**`PATCH /api/experiments/:id/status`**
- Body: `{status}` — one of: "Planifiée", "En cours", "Terminée", "Suspendue"
- Status cycle (for quick toggle): Planifiée → En cours → Terminée → Suspendue → Planifiée

**Steps:**
- `PATCH /api/experiments/:id/steps/:sid/toggle` — Toggle completed. Set completed_by + completed_at. Broadcast via WebSocket.
- Reorder steps not needed (fixed order from creation)

**Notes:**
- `GET /api/experiments/:id/notes?type=note|result|incident` — Filter by note_type
- `POST /api/experiments/:id/notes` — Body: `{text, note_type}`. note_type is one of: "observation", "resultat", "incident", "ecart", "essai_rate". Auto-set author_name from current user. Broadcast new note via WebSocket.
- Note type labels (FR): observation="Observation", resultat="Résultat", incident="Incident", ecart="Écart", essai_rate="Essai raté"
- Note type badge colors: observation=badge-blue, resultat=badge-green, incident=badge-yellow, ecart=badge-red, essai_rate=badge-purple

**Files:**
- `POST /api/experiments/:id/files` — Multipart upload. Stores in MinIO under `experiments/{exp_id}/`. Creates exp_files record. Auto-guesses category from extension:
  - png/jpg/jpeg/gif/svg → "Image"
  - xlsx/xls/csv → "Calcul"
  - pdf/docx/doc → "Protocole"
  - default → "Autre"
- `PATCH /api/experiments/:id/files/:fid` — Body: `{category}`. Categories: "Photo", "Gel/Blot", "Graphique", "Fichier brut", "Protocole", "Résultat", "Calcul", "Image", "Autre"
- `DELETE /api/experiments/:id/files/:fid` — Delete from MinIO + DB

#### WebSocket — `WS /ws/experiments/:id`:
- Auth via query param: `?token=<jwt>`
- Events broadcasted to all connected clients in the same experiment room:
```json
{"event": "note_added", "data": {note object}}
{"event": "step_toggled", "data": {step_id, completed, completed_by}}
{"event": "status_changed", "data": {status}}
{"event": "file_added", "data": {file object}}
```
- Use Redis pub/sub channel `exp:{exp_id}` to bridge multiple backend instances

#### Frontend pages:

**`pages/experiments/index.vue`:**
- Search bar with live filtering (by title and type)
- Table with columns: Title (+ project name below + tag chips), Type (badge-grey), Status (clickable badge that cycles: Planifiée→En cours→Terminée→Suspendue), Progress (X/Y steps + progress bar), Created date, Delete button
- Empty state: microscope SVG + "Aucune expérience" + "Créez votre première expérience"
- "Nouvelle Expérience" button opens create modal

**`ExperimentModal.vue` (create/edit):**
This is a COMPLEX modal. From the original HTML it has:
1. **PDF Import zone** — Drag-and-drop area at the top. Accepts PDF files. Uses pdf.js to parse text, then calls `autoFillFromText()` which:
   - Extracts title from filename or first line
   - Detects experiment type from keywords (Western Blot, RT-qPCR, PCR/Génotypage, RNAscope/FISH, Immunofluorescence/IF, Culture cellulaire, Dissection, Histologie, Whole Mount, ELISA, FACS)
   - Extracts tags from "Tags: xxx yyy" lines
   - Extracts goal from "Goal:" or "Objectif:" lines
   - Extracts readout from "Read-out:" lines
   - Extracts numbered steps (lines matching `/^\d+[\.)] /` or lab keywords like ajouter, mélanger, incuber, centrifuger, laver...)

2. **Title** (required, placeholder "Western Blot – protéine X")
3. **Project** (text input)
4. **Type** dropdown: Western Blot, RT-qPCR, PCR/Génotypage, RNAscope/FISH, Immunofluorescence/IF, Culture cellulaire, Dissection/Collecte tissus, Histologie/Coupes, Whole Mount, ELISA, FACS/Flow Cytometry, Autre…
   - When type changes, show template suggestion chip: "Charger protocole {type}"
   - If type is IF/Western Blot/Whole Mount → show antibody table section
5. **Goal** (textarea)
6. **Read-out** (textarea)
7. **Tags** (chip input: type + Enter/comma to add, Backspace to remove last)
8. **Status** dropdown: Planifiée, En cours, Terminée, Suspendue
9. **Protocol mode toggle**: "Étapes" (step builder) / "Texte libre" (textarea)
   - Step builder: numbered rows with text input + delete button + "Ajouter une étape" button
   - Text mode: plain textarea for full protocol text
10. **Template system**: When user clicks "Charger protocole {type}", pre-fill steps from built-in templates. Templates exist for: Immunofluorescence/IF, Western Blot, RT-qPCR, PCR/Génotypage, RNAscope/FISH, Culture cellulaire, Dissection/Collecte tissus, Whole Mount. Each template has: predefined steps, goal text, readout text, and whether to show antibody rows.
11. **Antibody table** (visible for IF/WB/Whole Mount): columns — Type (Primary/Secondary dropdown), Name, Supplier, Species, Dilution, Channel, Conditions. Add row button. Delete row button per row.
12. **Description** (textarea)

**`pages/experiments/[id].vue` — Experiment detail:**
- Header: title + status dropdown (changes status on select) + meta chips (type, project, date, tags)
- Goal/Read-out box (if exists)
- Antibody table (if exists)
- Description
- **Tabs:** Protocol | Notes & Results | Files | Discussion (real-time)
  - **Protocol tab:** Checklist of steps with checkboxes. Clicking a checkbox toggles completion and broadcasts via WebSocket. Shows "completed by {name}" when done. If protocol is text mode, shows formatted text block instead.
  - **Notes tab:** List of notes in reverse chronological order. Each note shows: author name, note type badge (colored), text, timestamp. Input area at bottom: textarea + type dropdown (observation/resultat/incident/ecart/essai_rate) + submit button + voice dictation button.
  - **Files tab:** Table with columns: Name (+ size), Type (extension badge), Category (dropdown to change), Date, Actions (view/download/delete). Upload area with drag-and-drop.
  - **Discussion tab:** Real-time comments via WebSocket. Shows unread badge count.
- **Voice dictation:** Button toggles Web Speech API (fr-FR). When recording, shows "🔴 Dictée en cours…". Interim results shown live. Final text appended to note input. Auto-restarts on silence. Error handling for denied microphone.
- Edit button opens edit modal (same as create but pre-filled)
- Delete button with confirmation

#### Tests:
```python
async def test_create_experiment(authenticated_client)
async def test_list_experiments_filters(authenticated_client)
async def test_experiment_team_isolation(client)  # user A can't see user B's experiments
async def test_toggle_step(authenticated_client)
async def test_add_note(authenticated_client)
async def test_upload_file_to_experiment(authenticated_client)
async def test_change_status(authenticated_client)
```

**Success criteria:** Full CRUD. Steps toggle with WebSocket broadcast. Notes appear in real-time for two connected clients. Files upload to MinIO and display with presigned URLs. PDF import fills form fields. Voice dictation works in Chrome.

---

### BRANCH 7: `feature/inventory`
**Depends on:** Branch 4
**Goal:** Inventory + Orders with automatic alerts.

#### Backend endpoints:

**Inventory:**
- `GET /api/inventory` — Query: `category`, `status`, `search`. Filter by team.
- `POST /api/inventory` — All fields from schema. Auto-calculate status:
  - If `date_expiry` is past → "Expiré"
  - If `date_expiry` within 14 days → "Proche péremption"
  - If `date_ouverture` exists → "Ouvert"
  - Default → "Neuf"
- `GET /api/inventory/:id`
- `PATCH /api/inventory/:id` — Recalculate status on update
- `DELETE /api/inventory/:id`
- `GET /api/inventory/alerts` — Return items where `quantity <= threshold` OR `date_expiry` within 30 days

**Orders:**
- `GET /api/orders` — Query: `status`, `search`. Filter by team.
- `POST /api/orders` — Statuses: "a_commander", "en_cours", "recu", "retard", "annule"
- `PATCH /api/orders/:id`
- `DELETE /api/orders/:id`
- `POST /api/orders/:id/receive` — Body: `{quantity?, lot?, expiry?, location?}`. Mark order as "recu" with `received_at`. If quantity provided, find matching inventory item by name and add quantity.

#### Frontend — `pages/inventory.vue`:

**Three tabs:** Stock | Commandes | Alertes

**Stock tab:**
- Search bar
- Table columns: Name (+conditions below), Category (badge-purple), Supplier, Reference (+lot in cyan), Quantity (badge-red if ≤threshold, badge-green otherwise), Status (Neuf=green, Ouvert=blue, Proche péremption=yellow, Expiré=red), Expiry date (colored by status), Location, Actions (edit/delete)
- Inventory categories: Anticorps, Réactif, Consommable, Milieu, Enzyme, Autre…
- Storage conditions: 4°C, -20°C, -80°C, RT (Room Temperature), sec, à l'abri de la lumière
- "Ajouter un article" button opens create modal with fields: name, category dropdown, supplier, reference, lot, batch, quantity, threshold, date_reception, date_ouverture, date_expiry, conditions, location

**Orders tab:**
- Table columns: Article (+link), Supplier, Qty (+unit), Responsible, Order date, Delivery date, Status (styled chip), Actions (edit/receive/delete)
- Status labels: a_commander="À commander", en_cours="En cours", recu="Reçu", retard="Retardé", annule="Annulé"
- "Créer une commande" button opens modal with: article name, supplier, reference, quantity, unit, responsible, order date, expected delivery date, link (URL), comment, status dropdown
- "✅ Reçu" button opens receive modal: confirm quantity, lot number, expiry, location → marks as received and updates inventory

**Alerts tab:**
- Shows auto-generated alerts from inventory: stock épuisé (qty=0, high priority), stock bas (qty≤threshold, medium), périmé (expired, critical), péremption proche (≤30 days, medium), commande en retard (overdue delivery, high)

**Success criteria:** CRUD inventory + orders. Receiving an order updates inventory. Alerts tab shows correct auto-generated alerts.

---

### BRANCH 8: `feature/animals`
**Depends on:** Branch 4
**Goal:** Complete animal facility management.

#### Backend:
- `GET /api/animals` — Query: `species`, `status`, `search`. Filter by team.
- `POST /api/animals` — All fields. Required: animal_id, species.
- `GET /api/animals/:id`
- `PATCH /api/animals/:id`
- `DELETE /api/animals/:id`

#### Frontend — `pages/animals.vue`:
- Table columns: ID (+birth date), Species (badge-blue), Sex, Genotype (monospace), Colony, Status (Vivant=green, Euthanasié=red, Décès naturel=grey, Transféré=blue), Usage, Cage (monospace), Notes (truncated), Actions (edit/delete)
- Species options: Souris, Rat, Zebrafish, Drosophile, C. elegans, Autre…
- Sex options: Mâle, Femelle, Inconnu
- Status options: Vivant, Euthanasié, Décès naturel, Transféré
- Create/edit modal: animal_id, species dropdown (with "Autre…" custom input), sex dropdown, genotype, cage, colony, birth date, usage (linked experiment dropdown), status, notes
- Empty state: "Aucun animal enregistré" + "Ajoutez votre premier animal"

**Success criteria:** Full CRUD with all fields matching original HTML.

---

### BRANCH 9: `feature/protocols`
**Depends on:** Branches 4, 6
**Goal:** Protocol library with link-to-experiment.

#### Backend:
- `GET /api/protocols` — Query: `category`, `search`, `archived` (default false). Filter by team.
- `POST /api/protocols` — Fields: name, category, description, steps (text), tags[], reagents, conditions
- `PATCH /api/protocols/:id`
- `DELETE /api/protocols/:id`
- `POST /api/protocols/:id/archive` — Toggle archived boolean
- `POST /api/protocols/:id/duplicate` — Create copy with name + " (copie)", reset usage_count, new timestamps
- `POST /api/experiments/:eid/link-protocol/:pid` — Snapshot protocol content into experiment fields (linkedProtocolId, linkedProtocolName, description, steps, goal). Increment protocol's usage_count.

#### Frontend — `pages/protocols.vue`:
- Search bar + category filter dropdown + status filter (Actif/Archivé)
- Grid of protocol cards (not table). Each card shows:
  - Category/type label at top
  - Protocol name (bold)
  - Description (truncated)
  - Tag chips (cyan)
  - Footer: "Par {author}" + "{N} expérience(s)"
  - Action buttons: Modifier, Dupliquer, Archiver, Supprimer
- Create/edit modal: name, type/category, tags (comma-separated), description, steps (textarea, one per line), reagents, conditions
- Import modal: file input (JSON or TXT) → preview → save
- Protocol preview: opens new window with formatted HTML (name, type, author, description, steps as ordered list, reagents, conditions)
- Link protocol modal (accessed from experiment detail): search protocols by name/type → click "Lier" to snapshot into experiment

**Success criteria:** CRUD + archive/unarchive + duplicate + link to experiment (experiment gets protocol's steps).

---

### BRANCH 10: `feature/alerts`
**Depends on:** Branches 7, 8
**Goal:** Automatic + manual alert system.

#### Backend:

**Auto-alert engine (`services/alert_engine.py`):**
Runs as APScheduler background task every 6 hours. Also callable via `POST /api/alerts/auto-check`.

Logic (from original HTML `checkAutoAlerts` function):
1. **Stock épuisé:** quantity = 0 → priority "high", icon 📦
2. **Stock bas:** quantity ≤ threshold AND quantity > 0 → priority "medium", icon ⚠️
3. **Expiré:** date_expiry < today → priority "critical", icon 🚫
4. **Péremption proche:** date_expiry within 30 days → priority "medium", icon ⏰
5. **Commande en retard:** status = "en_cours" AND delivery_date < today → priority "high", icon 🔄

Deduplication: before creating, check if identical unresolved alert exists (same title + team + resolved=false). Skip if exists.

**Manual alerts:**
- `POST /api/alerts` — Body: `{title, message, level, priority, category, source, destinations[], deadline?}`
  - Source options: inventaire, expérience, animalerie, protocole, équipe, commande
  - Priority: low, medium, high, critical
  - Destinations: array of user UUIDs (empty = whole team)
  - Support @mentions: parse `@username` from message text
- `PATCH /api/alerts/:id/resolve` — Set resolved=true, resolved_at, resolved_by
- `DELETE /api/alerts/:id`
- `GET /api/alerts` — Query: `level`, `resolved`, `category`
- `GET /api/alerts/count` — `{unresolved: number}` for sidebar badge

#### Frontend — `pages/alerts.vue`:

**Two tabs:** Automatiques | Manuelles

Each alert card shows: priority emoji (🔴 critical, 🟠 warning/high, 🔵 info/medium), message, category + date, resolve button (if not resolved) or "Résolu" label, delete button. Resolved alerts shown at 50% opacity.

Manual alert creation modal: title, message (with @mention support), priority dropdown, source dropdown, destinations (member selector with chips + "Tous" button), deadline date

Sidebar badge: shows count of unresolved alerts, updates in real-time via WebSocket.

**WebSocket — `WS /ws/alerts`:**
- Broadcasts to team members when new alert is created
- Updates sidebar badge count without page reload

**Success criteria:** Auto-alerts generate correctly from inventory data. Manual alerts with @mentions work. Sidebar badge updates in real-time.

---

### BRANCH 11: `feature/dashboard`
**Depends on:** Branches 6, 7, 8, 10
**Goal:** Dashboard with real KPIs and charts.

#### Backend:
**`GET /api/dashboard/stats`** — Returns:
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
  "recent_experiments": [{id, title, type, status, created_at}],  // last 5
  "recent_alerts": [{id, message, level, category, created_at}]   // last 4 unresolved
}
```

#### Frontend — `pages/index.vue` (dashboard):

**Header:** "Bonjour, {firstName}" + current date formatted as "lundi 12 juin 2026" (fr-BE locale)

**4 stat cards** (matching original HTML exactly):
1. Experiments: icon (blue), total count, "{N} en cours" subtitle
2. Inventory: icon (green), total count, "{N} stock faible" subtitle
3. Alerts: icon (orange), active count, "{N} total" subtitle
4. Team: icon (purple), member count, team name subtitle (or "Pas d'équipe")

**Recent experiments section:** List of last 5 experiments, each clickable (navigates to detail). Shows title, type, status badge.

**Recent alerts section:** Last 4 unresolved alerts with level emoji and message.

**Charts (vue-chartjs or Chart.js via composable):**
- Doughnut chart: experiments by status (blue=En cours, green=Terminée, red=Suspendue, grey=Planifiée)

**Success criteria:** Dashboard shows real data from all modules. Charts render correctly.

---

### BRANCH 12: `feature/settings`
**Depends on:** Branch 3
**Goal:** User profile editing + language persistence.

#### Frontend — `pages/settings.vue`:
- Form fields: Name (text), Email (readonly), Role (dropdown: same options as signup), Lab (text)
- Save button → `PATCH /api/auth/me`
- Success message: "Profil mis à jour ✓" (disappears after 3 seconds)
- Language section: FR/EN toggle switch
- Language persisted in localStorage (key: `notabene_lang`)

**Success criteria:** Profile updates persist. Language toggle works and persists.

---

### BRANCH 13: `feature/realtime-polish`
**Depends on:** Branches 6, 10
**Goal:** WebSocket reliability across all modules.

- Auto-reconnect on disconnect (3 second delay, exponential backoff max 30s)
- Visual indicator in topbar: green dot = connected, red dot = disconnected
- WebSocket for alerts badge (real-time count update without page reload)
- WebSocket for experiment notes (already done in branch 6, polish edge cases)
- Handle race conditions: if two users toggle the same step simultaneously, last-write-wins with UI refresh from server state

**Success criteria:** Kill and restart the backend → frontend reconnects automatically. Badge updates without reload.

---

### BRANCH 14: `feature/prod-hardening`
**Depends on:** All branches
**Goal:** Production-ready deployment on Hetzner VPS.

- `docker-compose.prod.yml`: no exposed ports except through Traefik. Backend and frontend only reachable via Traefik labels.
- CORS: restrict to production domain only (remove wildcard `*`)
- Rate limiting: `slowapi` on auth endpoints (5 requests/minute on login/register)
- Health check endpoints on both backend (`/api/health`) and frontend
- Backup script: `make backup` → `pg_dump` to `backups/` folder with timestamp
- Security headers via Traefik middleware: X-Frame-Options, X-Content-Type-Options, Referrer-Policy
- `.env` production values documented in `.env.example` with comments
- `README.md` with full deployment instructions (see separate file)

**Success criteria:** `git clone` + `cp .env.example .env` + edit values + `make prod` + `make migrate` → app running on HTTPS with valid SSL cert.

---

## 8. Branch Dependency Graph

```
0: infra-docker
1: backend-foundation ← 0
2: auth-backend ← 1
3: auth-frontend ← 2
4: teams ← 3
5: files-minio ← 1
6: experiments ← 4, 5
7: inventory ← 4
8: animals ← 4
9: protocols ← 4, 6
10: alerts ← 7, 8
11: dashboard ← 6, 7, 8, 10
12: settings ← 3
13: realtime-polish ← 6, 10
14: prod-hardening ← all
```

Branches 7, 8, 12 can be developed in parallel after branch 4.
Branch 5 can be developed in parallel with branches 3 and 4.

---

## 9. Estimated Timeline (1 developer)

| Week | Branches | Focus |
|------|----------|-------|
| 1 | 0, 1, 2, 3 | Infrastructure + auth (full stack) |
| 2 | 4, 5 | Teams + MinIO |
| 3-4 | 6 | Experiments (largest branch) |
| 5 | 7, 8 | Inventory + Animals |
| 6 | 9, 10, 11 | Protocols + Alerts + Dashboard |
| 7 | 12, 13 | Settings + Realtime polish |
| 8 | 14 | Production hardening + deploy |

---

*Last updated: June 2026 — Stack: Nuxt 3 + FastAPI + PostgreSQL + Redis + MinIO + Docker + Traefik v2.11*
