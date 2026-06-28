<p align="center">
  <img src="https://img.shields.io/badge/Nuxt_3-00DC82?style=for-the-badge&logo=nuxt.js&logoColor=white" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/PostgreSQL_16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" />
  <img src="https://img.shields.io/badge/Redis_7-DC382D?style=for-the-badge&logo=redis&logoColor=white" />
  <img src="https://img.shields.io/badge/MinIO-C72E49?style=for-the-badge&logo=minio&logoColor=white" />
  <img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white" />
  <img src="https://img.shields.io/badge/Traefik_v2-24A1C1?style=for-the-badge&logo=traefikproxy&logoColor=white" />
  <img src="https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white" />
  <img src="https://img.shields.io/badge/Python_3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" />
</p>

<br/>

<h1 align="center">NotaBene</h1>
<h3 align="center">Digital Laboratory Notebook for Scientific Research Teams</h3>

<p align="center">
  A production-grade, self-hosted platform that replaces paper notebooks and scattered spreadsheets<br/>
  with real-time collaborative science — on infrastructure you own and control.
</p>

<br/>

<p align="center">
  <a href="README.md"><strong>English</strong></a> &nbsp;·&nbsp;
  <a href="README.fr.md">Français</a> &nbsp;·&nbsp;
  <a href="README.es.md">Español</a>
</p>

<br/>

---

## Table of Contents

- [The Problem](#the-problem)
- [What NotaBene Delivers](#what-notabene-delivers)
- [Architecture](#architecture)
- [Technical Highlights](#technical-highlights)
- [Feature Modules](#feature-modules)
- [Frontend](#frontend)
- [Backend](#backend)
- [Database Design](#database-design)
- [Security Model](#security-model)
- [Deployment](#deployment)
- [Configuration Reference](#configuration-reference)
- [API Documentation](#api-documentation)
- [Developer](#developer)

---

## The Problem

University research labs generate enormous volumes of structured data — experiment logs, reagent inventories, protocol versions, animal facility records, team observations. In practice, most of this information lives across:

- Physical lab notebooks that can be lost, damaged, or simply unreadable
- Personal spreadsheets with inconsistent structure and no version control
- Consumer cloud services (Google Drive, Notion, Dropbox) that were never designed for scientific data and sit outside institutional data governance

The result is fragmented institutional knowledge, compliance risk under GDPR, and zero real-time visibility for team leads and principal investigators.

---

## What NotaBene Delivers

NotaBene is a **self-hosted digital laboratory notebook** built specifically for wet-lab research teams at universities and research institutes. It was originally conceived at the **University of Liège (Belgium)** and rebuilt from scratch — from a 7,300-line Firebase-hosted HTML prototype — into a production-grade full-stack platform.

| Principle | Implementation |
|---|---|
| **Data sovereignty** | Every byte on your own server. Zero third-party cloud dependencies. |
| **GDPR-compliant by design** | Self-hosted architecture eliminates external data-processing agreements entirely. |
| **Real-time collaboration** | Multiple researchers in the same experiment simultaneously via WebSocket + Redis. |
| **Scientific rigor** | Immutable protocol snapshots, full audit trails, structured data entry. |
| **Team-first access control** | Per-module permissions per team member, enforced at the database query level. |
| **Zero-touch deployment** | One command to go from nothing to a fully TLS-secured production stack. |

---

## Architecture

### Production topology

```
                              INTERNET
                                  │
                    ┌─────────────▼─────────────┐
                    │          Traefik v2.11      │
                    │  Reverse proxy · TLS (ACME) │
                    │  Service discovery (Docker)  │
                    └──────────────┬──────────────┘
                                   │
                   ╔═══════════════╪═══════════════╗
                   ║   web network (public-facing)  ║
                   ╠═══════════════╪═══════════════╣
                   │               │               │
            ┌──────▼──────┐ ┌──────▼──────┐       │
            │  Frontend   │ │   Backend   │       │
            │  Nuxt 3 SSR │ │   FastAPI   │       │
            │   :3000     │ │    :8000    │       │
            └─────────────┘ └──────┬──────┘       │
                                   │               │
                   ╚═══════════════╪═══════════════╝
                                   │
                   ╔═══════════════╪═══════════════╗
                   ║  internal network (air-gapped) ║
                   ╠═══════════════╪═══════════════╣
                   │               │               │
            ┌──────▼──────┐ ┌──────▼──────┐ ┌─────▼──────┐
            │ PostgreSQL  │ │    Redis    │ │   MinIO    │
            │     16      │ │      7      │ │  (S3-compat│
            │   :5432     │ │    :6379    │ │   :9000)   │
            └─────────────┘ └─────────────┘ └────────────┘
               Primary DB     Pub/Sub broker   File storage
                              + WS messaging
                   ╚═══════════════════════════════╝
```

> The database, Redis, and MinIO are **never exposed to the internet**. They live exclusively on an internal Docker network reachable only by the backend container. Traefik handles all TLS termination with automatic Let's Encrypt certificate renewal.

---

### Real-time collaboration flow

```
  User A edits a note
        │
        ▼
  POST /api/experiments/{id}/notes          (HTTP)
        │
        ▼
  FastAPI route handler
        │
        ├── Writes to PostgreSQL
        │
        └── Publishes JSON event to Redis channel: experiment:{id}
                    │
                    ▼
            WebSocketManager
            (subscribed to Redis)
                    │
                    ├── Broadcasts to User B's WS connection
                    ├── Broadcasts to User C's WS connection
                    └── Broadcasts to User D's WS connection

  All connected clients update their Pinia store in real time.
  No polling. No page reload.
```

This architecture is **horizontally scalable**: multiple backend replicas can each maintain their own WebSocket connections while sharing state through the Redis pub/sub layer.

---

### Background job flow (Alert Engine)

```
  APScheduler (every 6 hours)
        │
        ├── Scan inventory items  →  quantity ≤ threshold?       → create alert
        ├── Scan inventory items  →  expires within 14 days?     → create alert
        ├── Scan orders           →  pending > 7 days?           → create alert
        └── Scan animals          →  weaning > 21 days?          → create alert
                    │
                    ▼
          alert_key = team_id + category + source_entity_id
                    │
                    ▼
          INSERT ... ON CONFLICT (alert_key) DO NOTHING
          (idempotent — no duplicate alerts across runs)
```

---

## Technical Highlights

These are the engineering decisions worth understanding before diving into the code.

### 1. Fully async Python stack

Every database call uses **SQLAlchemy 2.0 in async mode** with the `asyncpg` driver. There is no synchronous I/O anywhere in the request path. A single Uvicorn worker can handle hundreds of concurrent connections without thread blocking — critical for a platform where WebSocket connections are long-lived.

### 2. JWT rotation with per-token deduplication

Access tokens live for **60 minutes**. Refresh tokens live for **7 days** and are stored in the database with a unique `jti` (JWT ID). On every refresh call:
- The `jti` is verified against the database (revoked tokens cannot be replayed)
- A new token pair is issued with fresh `jti` values
- All **expired** refresh tokens for that user are purged in the same transaction

This gives you stateless access tokens with the revocation capabilities of a session-based system, without the overhead of checking every access token against the database.

### 3. WebSocket + Redis pub/sub bridge

The `WebSocketManager` is a singleton service that maintains an in-memory map of `experiment_id → [ws_connections]`. When a mutation happens via HTTP, the route handler publishes to a Redis channel. The manager, subscribed to that channel, fans the message out to all live connections. This design means **the HTTP layer and the WebSocket layer are completely decoupled** — adding real-time to a route is a single `await ws_manager.publish(...)` call.

### 4. Idempotent alert engine

Alerts generated by the background scheduler carry a **composite unique key**: `team_id + alert_category + source_entity_id`. The insert uses `ON CONFLICT DO NOTHING`. This means the scheduler can run as frequently as needed without producing duplicate notifications, and it is safe to re-run manually after downtime.

### 5. File handling via presigned URLs

Files are stored in **MinIO** (S3-compatible, fully self-hosted). The backend validates extension and MIME type against an allowlist and enforces a 50 MB limit on upload. For downloads, it generates **presigned URLs valid for 1 hour** — the file bytes flow directly from MinIO to the browser, never through the FastAPI process. This keeps the backend's memory footprint flat regardless of file sizes.

### 6. Network isolation as a security primitive

In production, the database, Redis, and MinIO containers are attached **only** to an internal Docker network. No port is published to the host. Even if an attacker gained access to the host's public interface, they could not reach the data layer directly. The only path to the data is through the FastAPI container, which enforces authentication on every request.

### 7. Layered backend architecture

The backend enforces a strict separation of concerns:

```
HTTP layer (app/api/)         Thin. Parses requests, returns responses.
      ↓
Service layer (app/services/) Business logic. Knows nothing about HTTP.
      ↓
Repository layer (app/repos/) All SQL. Knows nothing about business rules.
      ↓
SQLAlchemy + asyncpg + PostgreSQL 16
```

No route handler touches the database directly. No repository knows what an HTTP response looks like. This makes every layer independently testable and replaceable.

---

## Feature Modules

### Experiments

The experiment is the central entity. Each follows a structured lifecycle (`draft → active → completed → archived`) and can be grouped under projects.

- Full CRUD with project grouping, status tracking, and tag-based organisation
- **Protocol steps** with real-time collaborative checkboxes — any team member can mark a step complete; all connected clients see the change within milliseconds
- **Collaborative notes** in three typed categories: `observation`, `result`, `incident` — with optional voice-to-text input via the Web Speech API
- File attachments (PDFs, images, raw data) stored in MinIO — extension + MIME type validated, 50 MB limit
- **PDF protocol import** with automatic field extraction
- Antibody and reagent tracking linked to each experiment
- **Figure management** for microscopy images and data plots
- Linked protocols with **immutable snapshots** — the protocol version at the time of linking is preserved even if the original is later modified
- Export to PDF (WeasyPrint), Word (python-docx), and Excel (openpyxl)

### Inventory Management

- Reagents and consumables tracked with lot number, supplier reference, storage conditions, and expiry date
- Automatic **low-stock alerts** when `quantity ≤ alert_threshold`
- Automatic **near-expiry alerts** for items expiring within 14 days
- Order workflow: `pending → ordered → received` — receiving an order automatically updates inventory quantities
- Batch tracking per product with full history

### Animal Facility

- Animal records: species, genotype, cage identifier, sex, birth date, entry date, and death/transfer date
- Status lifecycle: `alive`, `euthanized`, `natural death`, `transferred`
- **Weaning-overdue alerts** for animals exceeding 21 days in weaning status
- Direct links from animal records to the experiments they are involved in

### Protocol Library

- Centralised, searchable library with categories and tags
- Archive and duplicate protocols without losing history
- Linking a protocol to an experiment saves an **immutable snapshot** — downstream changes to the protocol do not affect linked experiments
- JSON import/export for cross-team sharing
- Usage counter per protocol

### Team Collaboration

- Teams with unique 6-character invite codes
- **Per-module permissions per member**: experiments, inventory, animals, protocols, and alerts can each be granted or restricted independently
- Real-time updates via WebSocket — mutations from any client propagate to all connected members instantly
- Browse any team member's notebook

### Alerts

- System-generated alerts from the background scheduler (inventory, expiry, orders, animals)
- Manual alerts with three severity levels: `info`, `warning`, `critical`
- Category-based filtering and a resolution workflow
- Real-time badge counter in the navigation — updates without page reload
- **Deduplication via `alert_key`** — no duplicate alerts across scheduler runs

### Dashboard

- Four KPI cards: active experiments, low-stock items, live animals, pending alerts
- Experiment distribution chart grouped by status (Chart.js)
- 30-day activity timeline
- Recent experiments table with direct links

### Administration

- Platform-wide user and team management with role control
- System announcements visible to all users
- **Full audit log** — every administrative action is written to an append-only table
- System health dashboard: live connectivity check for PostgreSQL, Redis, and MinIO
- Bootstrap CLI command (`make create-admin`) for first-run administrator setup

---

## Frontend

The frontend is a **Nuxt 3** application using server-side rendering throughout. Vue 3 Composition API is used exclusively — no Options API anywhere in the codebase. All communication with the backend flows through a typed `$api` composable that handles JWT injection and transparent token refresh on 401 responses.

### Directory structure

```
frontend/
├── pages/                        # File-based routing
│   ├── index.vue                 # Dashboard
│   ├── auth.vue                  # Login / Register (single page, toggled)
│   ├── experiments/
│   │   ├── index.vue             # Experiment list with filters and search
│   │   └── [id].vue              # Experiment detail — real-time collaborative view
│   ├── inventory.vue
│   ├── animals.vue
│   ├── protocols.vue
│   ├── alerts.vue
│   ├── team.vue
│   ├── settings.vue
│   └── admin/
│       ├── index.vue             # Admin dashboard
│       ├── users.vue
│       ├── teams.vue
│       ├── announcements.vue
│       ├── audit-log.vue
│       └── system.vue            # Live health checks
│
├── components/
│   ├── ui/                       # Generic primitives: modals, toasts, confirm dialogs,
│   │   │                         # badges, spinners — no business logic
│   ├── layout/                   # AppHeader, AppSidebar, notification panel
│   └── modules/                  # Feature-scoped components
│       ├── experiments/          # NoteCard, StepChecklist, FilePanel, FigurePanel,
│       │                         # ExportModal, ProtocolImportModal
│       ├── inventory/            # ReagentCard, OrderForm, BatchTracker
│       ├── animals/              # AnimalTable, StatusBadge, FacilityView
│       ├── protocols/            # ProtocolList, StepEditor, ImportExport
│       ├── alerts/               # AlertList, SeverityBadge, ResolutionModal
│       └── team/                 # MemberList, PermissionEditor, InviteFlow
│
├── stores/                       # Pinia — one store per domain
│   ├── auth.ts                   # Token lifecycle, current user, auto-refresh
│   ├── experiments.ts            # Experiment CRUD, notes, steps, files
│   ├── inventory.ts              # Reagents, batches, orders
│   ├── animals.ts                # Animal records and facility
│   ├── protocols.ts              # Protocol library
│   ├── alerts.ts                 # Alert list, real-time badge count
│   ├── team.ts                   # Members, permissions, invite flow
│   ├── dashboard.ts              # KPI aggregations, chart data
│   └── admin.ts                  # User/team management, audit log, system health
│
├── composables/
│   ├── useAuth.ts                # Auth state helpers, login/logout
│   ├── useWebSocket.ts           # Experiment-level WS client, message dispatch
│   ├── useWsBase.ts              # Shared WS connection lifecycle and reconnection
│   ├── useToast.ts               # Global notification queue
│   ├── useConfirm.ts             # Imperative confirmation dialog
│   └── useI18nDate.ts            # Locale-aware date formatting utilities
│
├── locales/
│   ├── en.json                   # 1,204 translation keys
│   ├── fr.json                   # 1,204 translation keys
│   └── es.json                   # 1,204 translation keys
│
├── types/
│   └── index.ts                  # 560 lines of TypeScript interface definitions
│                                 # covering every API entity and store shape
└── nuxt.config.ts
```

### State architecture

Each domain has exactly one Pinia store. Components never call the API directly — they dispatch to a store. This keeps the API surface centralised, makes stores independently testable, and gives any component in the tree access to the same cached state without prop drilling.

The `auth` store manages the full token lifecycle:
- **Access token** — stored in memory only (never written to `localStorage` or cookies)
- **Refresh token** — stored in `localStorage` under key `nb_rt`
- **Auto-refresh** — the `$api` instance intercepts every 401, calls `/api/auth/refresh`, updates the in-memory access token, and retries the original request transparently

### Real-time in the UI

When a user opens `/experiments/[id]`, `useWebSocket` opens a WS connection to `/api/ws/experiments/{id}?token=...`. Incoming messages are typed JSON events dispatched to the `experiments` Pinia store. The experiment detail view is entirely reactive — adding a note, checking a step, or uploading a file from any client reflects immediately for everyone with zero manual refresh.

### Internationalisation

**French**, **English**, and **Spanish** are fully supported — 1,204 translation keys per language (3,612 total). Default locale is French. Language preference is persisted per user account on the server and applied client-side after SSR hydration to avoid flash of wrong language. URL paths carry no locale prefix (`strategy: 'no_prefix'`).

### Bundle optimisation

Vite's `manualChunks` is configured to split the bundle at meaningful boundaries:
- `charts` — Chart.js, loaded only on the dashboard
- `admin` — All admin panel code, loaded only by admin users
- `experiments` — Experiment detail code, lazy-loaded on navigation

The initial bundle served to unauthenticated users is minimal.

---

## Backend

The backend is a **FastAPI** application on Uvicorn (ASGI). The entire database I/O path is async — SQLAlchemy 2.0 with `asyncpg` — meaning the server handles concurrent connections and long-lived WebSocket sessions without spawning threads.

### Directory structure

```
backend/
├── app/
│   ├── main.py                   # App factory, router registration, lifespan hooks
│   │                             # (DB pool init, MinIO bucket creation, scheduler start)
│   │
│   ├── api/                      # HTTP route handlers — thin, no business logic
│   │   ├── auth.py               # /api/auth  (login, register, refresh, logout, me)
│   │   ├── teams.py              # /api/teams
│   │   ├── experiments.py        # /api/experiments  (28 KB — most complex router)
│   │   ├── projects.py           # /api/projects
│   │   ├── inventory.py          # /api/inventory
│   │   ├── animals.py            # /api/animals
│   │   ├── protocols.py          # /api/protocols
│   │   ├── alerts.py             # /api/alerts
│   │   ├── dashboard.py          # /api/dashboard
│   │   ├── files.py              # /api/files
│   │   ├── admin.py              # /api/admin  (49 KB — full platform management)
│   │   └── ws.py                 # /api/ws/experiments/{id}  (WebSocket endpoint)
│   │
│   ├── models/                   # SQLAlchemy ORM model definitions
│   │   ├── user.py · team.py · team_member.py
│   │   ├── experiment.py · exp_step.py · exp_note.py · exp_file.py
│   │   ├── project.py
│   │   ├── inventory.py · inventory_batch.py · order.py
│   │   ├── animal.py · animal_facility.py · animal_comment.py
│   │   ├── protocol.py
│   │   ├── alert.py
│   │   ├── admin_audit_log.py · system_announcement.py
│   │   └── refresh_token.py
│   │
│   ├── schemas/                  # Pydantic v2 request / response schemas
│   │                             # Separate Create / Update / Response shapes per entity
│   │
│   ├── services/                 # Business logic — stateless, injectable
│   │   ├── minio_service.py      # Upload, download, presigned URL generation
│   │   ├── ws_manager.py         # WebSocket connection registry + Redis pub/sub
│   │   ├── alert_engine.py       # APScheduler job — runs every 6 hours
│   │   ├── export_service.py     # PDF / Word / Excel generation
│   │   ├── bootstrap.py          # First-run admin account initialisation
│   │   └── cache_service.py      # Redis get / set / delete / pub helpers
│   │
│   ├── repositories/             # Data access layer — all SQL lives here
│   │   ├── base.py               # Generic async CRUD base
│   │   ├── experiment_repo.py
│   │   ├── inventory_repo.py
│   │   ├── animal_repo.py
│   │   ├── protocol_repo.py
│   │   ├── alert_repo.py
│   │   ├── team_repo.py
│   │   ├── project_repo.py
│   │   └── file_repo.py
│   │
│   └── core/
│       ├── config.py             # Pydantic Settings — all env vars typed + validated at boot
│       ├── database.py           # Async engine, session factory, get_db dependency
│       ├── security.py           # JWT sign / verify, bcrypt hash / verify
│       ├── deps.py               # get_current_user, get_admin_user, rate limiter
│       └── exceptions.py         # Typed HTTP exception classes
│
├── alembic/
│   └── versions/                 # Version-controlled migration scripts
│
├── tests/                        # pytest + pytest-asyncio
└── requirements.txt              # 27 production dependencies, pinned
```

### Authentication flow

```
POST /api/auth/login
        │
        ├── Verify password against bcrypt hash (12 rounds)
        │
        ├── Generate access token  (HS256, TTL: 60 min,  unique jti)
        ├── Generate refresh token (HS256, TTL: 7 days,  unique jti)
        │
        ├── Persist refresh token in refresh_tokens table
        │     (user_id, jti, expires_at)
        │
        └── Return {access_token, refresh_token, user}

POST /api/auth/refresh
        │
        ├── Decode refresh token — verify signature + expiry
        ├── Look up jti in refresh_tokens table
        │     → not found / expired? → 401 Unauthorized
        │
        ├── Purge ALL expired refresh tokens for this user (housekeeping)
        │
        ├── Generate new access token  (new jti)
        ├── Generate new refresh token (new jti)
        │
        ├── Replace old row in refresh_tokens
        │
        └── Return new {access_token, refresh_token}
```

Every protected route receives the current user via the `get_current_user` FastAPI dependency, which decodes the access token, loads the user from the database, and verifies the account is active. No route handler calls the auth logic directly.

### Request lifecycle

```
Incoming HTTP request
        │
        ▼
FastAPI dependency injection
  ├── get_db()           — opens async DB session
  ├── get_current_user() — decodes JWT, loads user
  └── RateLimiter()      — applied on /api/auth routes
        │
        ▼
Route handler (app/api/)
  └── calls service or repository — never both directly
        │
        ▼
Service layer (app/services/)
  └── orchestrates repositories, emits WS events, calls MinIO
        │
        ▼
Repository layer (app/repositories/)
  └── executes SQL via SQLAlchemy async session
        │
        ▼
PostgreSQL 16 (asyncpg driver)
        │
        ▼
Pydantic response schema serialisation
        │
        ▼
JSON response to client
```

### Key libraries and why they were chosen

| Library | Version | Reason |
|---|---|---|
| FastAPI | 0.115 | Native async, automatic OpenAPI generation, Pydantic integration |
| SQLAlchemy | 2.0 (async) | First-class async support, relationship loading, clean ORM |
| asyncpg | 0.29 | Fastest PostgreSQL async driver for Python |
| Pydantic | 2.9 | Runtime type validation, `model_config`, zero-overhead serialisation |
| python-jose | 3.3 | JWT sign / verify with HS256 |
| bcrypt | 4.2 | Password hashing — 12-round cost factor |
| APScheduler | 3.10 | In-process background scheduler, no separate worker process needed |
| slowapi | 0.1.9 | Rate limiting via decorator, backed by Redis |
| structlog | 24.4 | JSON-structured logs in production, human-readable in dev |
| WeasyPrint | 61.2 | PDF generation from HTML/CSS — no LaTeX dependency |
| Alembic | 1.13 | Schema migrations with version control |

---

## Database Design

PostgreSQL 16 — UUID primary keys (`gen_random_uuid()`), JSONB for flexible structured fields, `ARRAY` for tags. All schema changes go through Alembic migrations.

```
users ──────────────────────────────────────────────────────────┐
  id, email, name, role, lab, language_preference               │
                                                                 │
teams ──────────────────────────────────────────────────────────┤
  id, name, invite_code (unique, 6 chars)                       │
                                                                 │
team_members ────────────────────────────────── users + teams   │
  user_id, team_id, role, permissions (JSONB)                   │
  permissions = {experiments, inventory, animals, protocols,     │
                 alerts} → each: read | write | none            │
                                                                 │
projects                                                         │
  id, team_id, name, description, colour                        │
                                                                 │
experiments ─────────────────────── team_id + project_id        │
  id, title, type, goal, status, tags (ARRAY), created_by       │
  antibodies (JSONB[]), animals_used (JSONB[])                   │
  protocol_snapshot (JSONB)   ← immutable copy at link time     │
                                                                 │
exp_steps       (experiment_id)                                  │
  description, order, completed_by (user_id), completed_at      │
                                                                 │
exp_notes       (experiment_id)                                  │
  content, type (observation|result|incident), author_id         │
  via_voice (bool)                                               │
                                                                 │
exp_files       (experiment_id)                                  │
  minio_key, filename, mime_type, size_bytes                     │
                                                                 │
protocols       (team_id)                                        │
  title, category, tags (ARRAY), steps (JSONB)                  │
  usage_count, is_archived                                       │
                                                                 │
inventory       (team_id)                                        │
  name, reference, supplier, quantity, unit                      │
  alert_threshold, expiry_date, lot, storage_conditions          │
  category (reagent|consumable|antibody|other)                   │
                                                                 │
inventory_batch (inventory_id)                                   │
  lot, quantity, expiry_date, received_at                        │
                                                                 │
orders          (inventory_id, team_id)                          │
  status (pending|ordered|received), quantity, supplier          │
  ordered_at, received_at                                        │
                                                                 │
animals         (team_id)                                        │
  species, genotype, cage_id, sex, birth_date, entry_date        │
  status (alive|euthanized|natural_death|transferred)            │
  experiment_ids (ARRAY)                                         │
                                                                 │
alerts          (team_id)                                        │
  alert_key (UNIQUE), category, severity, message                │
  source_entity_id, resolved, resolved_at                        │
  ↑ alert_key = team_id + category + source_entity_id           │
  ↑ guarantees idempotent inserts from the scheduler             │
                                                                 │
admin_audit_log                                                  │
  actor_id, action, target_type, target_id, metadata (JSONB)    │
  created_at  ← append-only, never updated or deleted            │
                                                                 │
refresh_tokens                                                    │
  jti (UNIQUE), user_id, expires_at                              │
  ↑ jti checked on every refresh call — replay attack prevention │
```

---

## Security Model

Security is enforced at multiple independent layers. A failure at any one layer does not compromise the system.

| Layer | Mechanism | Detail |
|---|---|---|
| Transport | TLS everywhere | Traefik + Let's Encrypt — HTTP is not served |
| Authentication | JWT HS256 | 60-min access tokens with unique `jti` |
| Token revocation | DB-backed refresh tokens | Rotation on every refresh call; jti checked on use |
| Password storage | bcrypt | 12-round cost factor — plain text never stored |
| Authorisation | Team-scoped queries | Every query is filtered by `team_id`; FK constraints enforce ownership |
| Admin separation | Role checks in `get_admin_user` dependency | Admin routes fail fast if caller is not an admin |
| File validation | Extension + MIME allowlist | Checked before writing to MinIO — no executable uploads |
| File size | 50 MB hard limit | Enforced at the API boundary before streaming to storage |
| Rate limiting | slowapi | All `/api/auth` endpoints rate-limited per IP |
| CORS | Domain allowlist | Restricted to `APP_DOMAIN` and `ADMIN_PANEL_DOMAIN` |
| Network isolation | Docker internal network | DB, Redis, MinIO unreachable from internet — only accessible by the backend |
| Audit trail | Append-only `admin_audit_log` | All administrative actions permanently recorded |
| Infrastructure | Zero external dependencies | No SaaS, no third-party APIs — no external attack surface |

---

## Deployment

### Development

All services on a single bridge network. All ports exposed. Source directories mounted for instant hot reload — no rebuild required on code changes.

```bash
# Start the full stack with hot reload
make dev

# Follow logs
make logs

# Apply migrations after model changes
make migrate

# Open a psql session
make shell-db

# Open a shell in the backend container
make shell-backend

# Run the test suite
make test
```

### Production

Two isolated Docker networks. Automatic HTTPS. All services restart on failure.

```bash
# 1. Configure environment
cp .env.example .env
#    → set APP_DOMAIN, API_DOMAIN, ADMIN_PANEL_DOMAIN
#    → set ACME_EMAIL (Let's Encrypt notifications)
#    → set SECRET_KEY (generate with: openssl rand -hex 32)
#    → set database and MinIO credentials

# 2. Create the external Traefik network (once per host)
docker network create traefik_net

# 3. Start the production stack
make prod

# 4. Apply migrations
make migrate

# 5. Create the first platform administrator
make create-admin EMAIL=admin@yourinstitution.edu
```

The application is live at `https://APP_DOMAIN`. Interactive API docs at `https://API_DOMAIN/docs`.

### Makefile reference

| Command | Description |
|---|---|
| `make dev` | Start all services in development mode (foreground) |
| `make dev-detach` | Start all services in development mode (background) |
| `make prod` | Start all services in production mode |
| `make rebuild` | Rebuild images from scratch and restart |
| `make migrate` | Apply all pending Alembic migrations |
| `make logs` | Tail logs from all containers |
| `make logs-backend` | Tail backend logs only |
| `make logs-frontend` | Tail frontend logs only |
| `make test` | Run the full pytest suite |
| `make test-cov` | Run tests with coverage report |
| `make shell-backend` | Open a shell inside the backend container |
| `make shell-db` | Open a psql session in the database container |
| `make backup` | Dump PostgreSQL → `backups/notabene_YYYYMMDD_HHMMSS.sql` (7-day retention) |
| `make create-admin EMAIL=x` | Bootstrap the first platform administrator |
| `make down` | Stop all services |
| `make down-volumes` | Stop all services and delete all persistent volumes |

---

## Configuration Reference

```bash
# ── Domains ──────────────────────────────────────────────────────────────────
APP_DOMAIN=app.yourdomain.com          # Nuxt 3 frontend
API_DOMAIN=api.yourdomain.com          # FastAPI backend
ADMIN_PANEL_DOMAIN=admin.yourdomain.com

# ── TLS (Let's Encrypt) ──────────────────────────────────────────────────────
ACME_EMAIL=ssl@yourdomain.com          # Certificate expiry notifications

# ── Security ─────────────────────────────────────────────────────────────────
SECRET_KEY=                            # 256-bit key — openssl rand -hex 32
ACCESS_TOKEN_EXPIRE_MINUTES=60
REFRESH_TOKEN_EXPIRE_DAYS=7

# ── Database ─────────────────────────────────────────────────────────────────
POSTGRES_USER=notabene
POSTGRES_PASSWORD=
POSTGRES_DB=notabene_db
DATABASE_URL=postgresql+asyncpg://notabene:${POSTGRES_PASSWORD}@postgres/notabene_db

# ── Redis ─────────────────────────────────────────────────────────────────────
REDIS_URL=redis://redis:6379

# ── MinIO ─────────────────────────────────────────────────────────────────────
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=
MINIO_ENDPOINT=minio:9000
MINIO_BUCKET=notabene-files

# ── Optional ──────────────────────────────────────────────────────────────────
SENTRY_DSN=                            # Leave empty to disable error tracking
```

---

## API Documentation

FastAPI generates and serves OpenAPI documentation automatically from Pydantic schemas and route definitions. The docs are always in sync with the running code.

- **Swagger UI** (interactive) — `https://API_DOMAIN/docs`
- **ReDoc** (reference) — `https://API_DOMAIN/redoc`
- **OpenAPI JSON** — `https://API_DOMAIN/openapi.json`

---

## Developer

NotaBene was designed and built by **Adrián Vázquez** — AI Systems Architect and full-stack engineer specialising in production-grade web platforms, AI-integrated systems, and scalable backend infrastructure.

This project represents the complete rebuild of a 7,300-line Firebase HTML prototype into a maintainable, production-ready platform — typed end to end, containerised, and designed to run for years on institutional infrastructure without modification.

<br/>

<p align="center">
  <a href="https://www.vazquezdev.pro">
    <img src="https://img.shields.io/badge/vazquezdev.pro-%20-000000?style=for-the-badge&logo=google-chrome&logoColor=white" />
  </a>
</p>

<p align="center">
  Available for freelance projects, technical consulting, and AI systems architecture.<br/>
  <a href="https://www.vazquezdev.pro"><strong>www.vazquezdev.pro</strong></a>
</p>

---

## License

This project is proprietary software. All rights reserved.

---

<p align="center">
  <strong>NotaBene</strong> — Your lab data. Your server. Your control.
</p>
