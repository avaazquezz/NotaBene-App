# NotaBene — Admin Panel: Plan de Implementación Completo

> Análisis realizado el 2026-06-22. Cubre todos los bugs, mismatches de datos,
> strings hardcodeados, traducciones y mejoras funcionales. Cada tarea tiene
> fichero exacto, línea y solución concreta.

---

## RESUMEN DE PROBLEMAS ENCONTRADOS

| # | Severidad | Fichero | Problema |
|---|-----------|---------|---------|
| 1 | 🔴 CRÍTICO | `layouts/admin.vue` | Sidebar convierte `admin-audit-log` → `/admin/audit/log` (404) |
| 2 | 🔴 CRÍTICO | `pages/admin/index.vue` + `types/index.ts` | `AdminStats` del backend es un objeto anidado; el tipo frontend es plano → KPIs siempre "—" |
| 3 | 🔴 CRÍTICO | `pages/admin/system.vue` + `types/index.ts` | `SystemHealth` frontend espera `websocket.active_connections` y `storage_breakdown[]`; backend devuelve `ws_connections: int` y sin breakdown → error en runtime |
| 4 | 🔴 CRÍTICO | `stores/admin.ts` L84 | `impersonateUser()` tipado como `{ token }` pero backend devuelve `{ access_token, user }` → impersonación siempre falla |
| 5 | 🔴 CRÍTICO | `stores/admin.ts` L133 | `addUserToTeam()` envía `{ email }` pero backend espera `{ user_id: UUID }` → feature rota |
| 6 | 🟠 ALTO | `pages/admin/users.vue` | Decenas de strings hardcodeados en francés (confirmaciones, labels, botones) |
| 7 | 🟠 ALTO | `pages/admin/teams.vue` | Ídem — todos los confirms/labels en francés |
| 8 | 🟠 ALTO | `pages/admin/audit-log.vue` | Filtros de acción hardcodeados en francés; existen claves `audit_*` en locales pero no se usan |
| 9 | 🟡 MEDIO | `pages/admin/index.vue` | `team_health` no viene del backend `/api/admin/stats` → tabla "No data" siempre |
| 10 | 🟡 MEDIO | `pages/admin/index.vue` | Charts de registrations/experiments por semana → datos no mapeados correctamente |
| 11 | 🟡 MEDIO | `pages/admin/system.vue` | `storage_breakdown` es un endpoint separado (`/api/admin/system/storage-breakdown`), no viene en `/api/admin/system` |
| 12 | 🟡 MEDIO | `locales/en.json` + `locales/fr.json` | Faltan claves: `admin_users_title`, `admin_users_subtitle`, `admin_teams_title`, `admin_teams_subtitle`, `admin_never`, y todos los labels de confirm actions |
| 13 | 🟡 MEDIO | `pages/admin/users.vue` | Filtro de roles tiene valores hardcodeados en francés (no usa `t('role_*')`) |
| 14 | 🟢 BAJO | `layouts/admin.vue` | `import.meta.client` guard correcto pero sidebar activo-link usa la misma lógica rota de `/` replace |
| 15 | 🟢 BAJO | `pages/admin/teams.vue` | Drawer de equipo no tiene botones Suspend/Reactivate aunque el backend lo soporta |

---

## BLOQUE 1 — BUGS CRÍTICOS (sin esto el panel no funciona)

### TAREA 1.1 — Fix ruta Audit Log (sidebar)
**Fichero:** `frontend/layouts/admin.vue`

**Problema:** La lógica de navegación convierte hyphens a slashes:
```ts
:to="`/${item.key.replace(/-/g, '/')}`"
// 'admin-audit-log' → '/admin/audit/log'   ← 404
// Correcto debería ser: '/admin/audit-log'
```

**Fix:** Cambiar la lógica de routing para que solo convierta el PRIMER hyphen:
```ts
const sidebarItems = [
  { key: 'admin',              path: '/admin',              ... },
  { key: 'admin-users',        path: '/admin/users',        ... },
  { key: 'admin-teams',        path: '/admin/teams',        ... },
  { key: 'admin-system',       path: '/admin/system',       ... },
  { key: 'admin-announcements',path: '/admin/announcements',...},
  { key: 'admin-audit-log',    path: '/admin/audit-log',    ... },
]
// En template: :to="item.path"  (no más replace dinámico)
// isActive: route.path.startsWith(item.path)
```

---

### TAREA 1.2 — Fix AdminStats: tipo plano vs objeto anidado del backend
**Ficheros:** `frontend/types/index.ts` L355-370 y `frontend/pages/admin/index.vue`

**Problema:** El backend devuelve:
```json
{
  "users":       { "total": 2, "active": 2, "admins": 1, "new_this_week": 0 },
  "teams":       { "total": 1, "active": 1, "suspended": 0 },
  "experiments": { "total": 0, "in_progress": 0, "completed": 0 },
  "animals":     { "total": 0 },
  "inventory":   { "total": 0, "low_stock": 0, "out_of_stock": 0 },
  "storage":     { "total_gb": 0.0, "used_gb": 0.0, "files_count": 0 },
  "active_sessions": 27,
  "alerts_unresolved": 0,
  "registrations_by_week": [...],
  "experiments_by_week": [...]
}
```

Pero el tipo frontend espera: `total_users`, `total_teams`, `total_storage`, `active_alerts`... (plano).

**Fix en `types/index.ts`:**
```ts
export interface AdminStats {
  users:        { total: number; active: number; admins: number; new_this_week: number }
  teams:        { total: number; active: number; suspended: number }
  experiments:  { total: number; in_progress: number; completed: number }
  animals:      { total: number }
  inventory:    { total: number; low_stock: number; out_of_stock: number }
  storage:      { total_gb: number; used_gb: number; files_count: number }
  active_sessions: number
  alerts_unresolved: number
  registrations_by_week: { week: string; count: number }[]
  experiments_by_week:   { week: string; count: number }[]
}
```

**Fix en `pages/admin/index.vue`** — actualizar todos los accesos:
```ts
// Antes (roto):
store.stats.total_users        → store.stats?.users.total
store.stats.total_teams        → store.stats?.teams.total
store.stats.total_storage      → store.stats?.storage.used_gb + ' GB'
store.stats.active_sessions    → store.stats?.active_sessions  ✓ (ya correcto)
store.stats.total_experiments  → store.stats?.experiments.total
store.stats.active_alerts      → store.stats?.alerts_unresolved
```

---

### TAREA 1.3 — Fix SystemHealth: tipo vs realidad del backend
**Ficheros:** `frontend/types/index.ts` L430 y `frontend/pages/admin/system.vue`

**Problema backend devuelve:**
```json
{
  "services": { "postgres": {...}, "redis": {...}, "minio": {...} },
  "alert_engine": { "last_run": "...", "next_run": "...", "status": "..." },
  "ws_connections": 27,          ← int, NO objeto
  "refresh_tokens_count": 5,
  "sentry_dsn_configured": false,
  "sentry_recent_errors": null
}
```

**Fix en `types/index.ts`:**
```ts
export interface SystemHealth {
  services: {
    postgres: ServiceStatus
    redis:    ServiceStatus
    minio:    ServiceStatus
  }
  alert_engine: {
    last_run:  string | null
    next_run:  string | null
    status:    string
  }
  ws_connections:        number   // era websocket.active_connections
  refresh_tokens_count:  number
  sentry_dsn_configured: boolean
  sentry_recent_errors?: any[] | null
}
```

**Fix en `stores/admin.ts`** — añadir llamada separada para storage breakdown:
```ts
async function fetchSystemHealth() {
  try {
    systemHealth.value = await getApi()<SystemHealth>('/api/admin/system')
    // Storage breakdown es endpoint separado
    storageBreakdown.value = await getApi()<StorageBreakdown[]>('/api/admin/system/storage-breakdown')
  } catch {
    systemHealth.value = null
    storageBreakdown.value = []
  }
}
```

**Fix en `pages/admin/system.vue`** — actualizar referencias:
```ts
// websocket.active_connections → ws_connections
// storage_breakdown ya viene de store.storageBreakdown (llamada separada)
```

---

### TAREA 1.4 — Fix impersonateUser: campo de respuesta
**Fichero:** `frontend/stores/admin.ts` L84

```ts
// Antes (roto):
async function impersonateUser(userId: string) {
  return await getApi()<{ token: string }>(...)
}
// users.vue: const { token } = await store.impersonateUser(id)

// Fix:
async function impersonateUser(userId: string) {
  return await getApi()<{ access_token: string; user: AdminUser }>(...)
}
// users.vue: const { access_token } = await store.impersonateUser(id)
```

---

### TAREA 1.5 — Fix addUserToTeam: email → user_id
**Fichero:** `frontend/stores/admin.ts` L133 y `frontend/pages/admin/teams.vue`

El backend espera `{ user_id: UUID }`. Opciones:

**Opción A (recomendada):** Cambiar el backend para aceptar email también:
```python
# En backend/app/api/admin.py — endpoint add-user
# Buscar usuario por email si se recibe email en lugar de user_id
class AdminAddUserToTeam(BaseModel):
    user_id: uuid.UUID | None = None
    email: str | None = None
    # Validar que al menos uno esté presente
```

**Opción B:** En el frontend, hacer primero GET users filtrado por email, obtener ID, luego llamar con user_id.

> **Usar Opción A** (backend change) — más limpio UX para el admin que escribe emails.

---

## BLOQUE 2 — TRADUCCIONES (i18n 100%)

### TAREA 2.1 — Claves faltantes a añadir en `en.json` y `fr.json`

Añadir al final de cada fichero de locales:

```json
// en.json
"admin_users_title":        "User Management",
"admin_users_subtitle":     "Search, filter and manage accounts",
"admin_teams_title":        "Team Management",
"admin_teams_subtitle":     "Manage lab teams and subscriptions",
"admin_never":              "Never",
"admin_confirm_suspend":    "Suspend account of {name}?",
"admin_confirm_reactivate": "Reactivate account of {name}?",
"admin_confirm_delete_user":"Permanently delete {name}? This action is irreversible.",
"admin_confirm_delete_team":"Permanently delete team \"{name}\"? This action is irreversible.",
"admin_confirm_regen_code": "Regenerate invite code for \"{name}\"?",
"admin_confirm_logout":     "Force logout all sessions for {name}?",
"admin_btn_force_logout":   "Force Logout",
"admin_btn_suspend":        "Suspend Account",
"admin_btn_reactivate":     "Reactivate Account",
"admin_btn_delete":         "Delete Account",
"admin_btn_delete_team":    "Delete Team",
"admin_btn_regen_code":     "Regenerate Code",
"admin_btn_add_member":     "Add Member",
"admin_add_member_label":   "User email to add",
"admin_team_members":       "Members",
"admin_team_created":       "Created",
"admin_impersonate_warning":"You are now impersonating {name}. Be careful.",
"admin_sys_ws":             "WebSocket Connections",
"admin_sys_tokens":         "Active Refresh Tokens",
"admin_sys_sentry":         "Sentry",
"admin_sys_configured":     "Configured",
"admin_sys_not_configured": "Not configured",
"admin_sys_trigger_alert":  "Run Alert Engine",
"admin_sys_trigger_success":"Alert engine triggered successfully",
"admin_storage_breakdown":  "Storage Breakdown",
"admin_no_errors":          "No recent errors"
```

```json
// fr.json (equivalentes en francés)
"admin_users_title":        "Gestion des utilisateurs",
"admin_users_subtitle":     "Recherchez, filtrez et gérez les comptes",
"admin_teams_title":        "Gestion des équipes",
"admin_teams_subtitle":     "Gérez les équipes de laboratoire et les abonnements",
"admin_never":              "Jamais",
"admin_confirm_suspend":    "Suspendre le compte de {name} ?",
"admin_confirm_reactivate": "Réactiver le compte de {name} ?",
"admin_confirm_delete_user":"Supprimer définitivement {name} ? Cette action est irréversible.",
"admin_confirm_delete_team":"Supprimer définitivement l'équipe \"{name}\" ? Cette action est irréversible.",
"admin_confirm_regen_code": "Régénérer le code d'invitation de \"{name}\" ?",
"admin_confirm_logout":     "Forcer la déconnexion de toutes les sessions de {name} ?",
"admin_btn_force_logout":   "Forcer déconnexion",
"admin_btn_suspend":        "Suspendre le compte",
"admin_btn_reactivate":     "Réactiver le compte",
"admin_btn_delete":         "Supprimer le compte",
"admin_btn_delete_team":    "Supprimer l'équipe",
"admin_btn_regen_code":     "Régénérer le code",
"admin_btn_add_member":     "Ajouter un membre",
"admin_add_member_label":   "Email de l'utilisateur à ajouter",
"admin_team_members":       "Membres",
"admin_team_created":       "Créée le",
"admin_impersonate_warning":"Vous incarnez actuellement {name}. Agissez avec précaution.",
"admin_sys_ws":             "Connexions WebSocket",
"admin_sys_tokens":         "Tokens de rafraîchissement actifs",
"admin_sys_sentry":         "Sentry",
"admin_sys_configured":     "Configuré",
"admin_sys_not_configured": "Non configuré",
"admin_sys_trigger_alert":  "Lancer le moteur d'alertes",
"admin_sys_trigger_success":"Moteur d'alertes déclenché avec succès",
"admin_storage_breakdown":  "Utilisation par équipe",
"admin_no_errors":          "Aucune erreur récente"
```

---

### TAREA 2.2 — Sustituir strings hardcodeados en `users.vue`

Reemplazar en `pages/admin/users.vue`:
- L65-66: `Suspendre...` / `Réactiver...` → `t('admin_confirm_suspend', { name })` / `t('admin_confirm_reactivate', { name })`
- L73: `Supprimer définitivement...` → `t('admin_confirm_delete_user', { name })`
- L264: `'Jamais'` → `t('admin_never')`
- H1/subtitle hardcodeados → `t('admin_users_title')` / `t('admin_users_subtitle')`
- Botones del drawer: → usar `t('admin_btn_force_logout')`, etc.
- Filtro de roles: → usar `t('role_chercheur')`, `t('role_technicien')`, etc.

---

### TAREA 2.3 — Sustituir strings hardcodeados en `teams.vue`

Reemplazar en `pages/admin/teams.vue`:
- Todos los confirms → `t('admin_confirm_delete_team', { name })`, `t('admin_confirm_regen_code', { name })`
- H1/subtitle → `t('admin_teams_title')` / `t('admin_teams_subtitle')`
- Email input label → `t('admin_add_member_label')`

---

### TAREA 2.4 — Fix filtros en `audit-log.vue`

Las opciones del filtro de acción están hardcodeadas en francés. Ya existen claves `audit_*` en locales. Cambiar a:
```ts
const actionOptions = [
  { value: '', label: t('admin_all') },
  { value: 'user_ban',          label: t('audit_user_ban') },
  { value: 'user_unban',        label: t('audit_user_unban') },
  { value: 'user_delete',       label: t('audit_user_delete') },
  { value: 'user_promote',      label: t('audit_user_promote') },
  { value: 'user_demote',       label: t('audit_user_demote') },
  { value: 'user_impersonate',  label: t('audit_user_impersonate') },
  { value: 'user_force_logout', label: t('audit_user_force_logout') },
  { value: 'team_suspend',      label: t('audit_team_suspend') },
  { value: 'team_delete',       label: t('audit_team_delete') },
  // ... etc.
]
```

---

## BLOQUE 3 — MEJORAS FUNCIONALES

### TAREA 3.1 — Dashboard: mapeo correcto de KPIs y team_health

**`pages/admin/index.vue`:**

KPIs — actualizar con los paths correctos del objeto anidado (ver Tarea 1.2).

**Team health** — No viene en `/api/admin/stats`. Opciones:
- **Opción A (recomendada):** Añadir `team_health` al endpoint `/api/admin/stats` en el backend. Hacer JOIN teams + members_count + experiments_count.
- **Opción B:** En el frontend, cargar `store.fetchTeams()` y construir la tabla desde los datos de teams.

> Usar **Opción B** (no requiere cambio de backend). En `onMounted` cargar también `fetchTeams({ limit: '10', sort: 'activity' })` y mostrar esos datos.

**Charts (registrations_by_week / experiments_by_week):**

Los datos vienen correctamente del backend. Verificar que en `index.vue` el mapeo sea:
```ts
// Datos de chart:
store.stats?.registrations_by_week.map(w => ({ x: w.week, y: w.count }))
store.stats?.experiments_by_week.map(w => ({ x: w.week, y: w.count }))
```

---

### TAREA 3.2 — System page: fix completo

**`pages/admin/system.vue`:**

1. Cambiar `system.websocket?.active_connections` → `system.ws_connections`
2. `storage_breakdown` → viene de `store.storageBreakdown` (llamada separada en store, ver Tarea 1.3)
3. Añadir visualización de `refresh_tokens_count`
4. Mostrar estado Sentry: `system.sentry_dsn_configured ? t('admin_sys_configured') : t('admin_sys_not_configured')`
5. Sección de errores Sentry: si `system.sentry_recent_errors?.length`, listarlos; si no, `t('admin_no_errors')`

---

### TAREA 3.3 — Users: acciones completas en drawer

**`pages/admin/users.vue` — drawer de detalle:**

Acciones que ya existen en el backend y deben estar en la UI:

| Acción | Endpoint | Estado actual |
|--------|----------|---------------|
| Ver detalles | `GET /admin/users/{id}` | ✓ existe |
| Suspender / Reactivar | `PATCH /admin/users/{id} { is_active }` | ✓ existe pero label FR |
| Promover/Revocar admin | `PATCH /admin/users/{id} { is_admin }` | ✓ existe |
| Forzar logout | `POST /admin/users/{id}/force-logout` | ✓ existe pero label FR |
| Impersonar | `POST /admin/users/{id}/impersonate` | 🔴 roto (fix en 1.4) |
| Eliminar definitivamente | `DELETE /admin/users/{id}` | ✓ existe pero label FR |

Todos los botones deben usar `t('admin_btn_*')` (Tarea 2.2).

---

### TAREA 3.4 — Teams: añadir Suspend/Reactivate en drawer

**`pages/admin/teams.vue` — drawer de detalle:**

El backend soporta `PATCH /admin/teams/{id} { is_active: false }` pero la UI solo tiene Delete.

Añadir en el drawer:
```vue
<button class="btn btn-outline" @click="toggleSuspend(selectedTeam)">
  {{ selectedTeam.is_active ? t('admin_action_suspend') : t('admin_action_reactivate') }}
</button>
```

Y la función:
```ts
async function toggleSuspend(team: AdminTeam) {
  await store.updateTeam(team.id, { is_active: !team.is_active })
  toast.success(team.is_active ? 'Team suspended' : 'Team reactivated')
}
```

---

### TAREA 3.5 — Fix addUserToTeam en backend

**Fichero:** `backend/app/api/admin.py` — endpoint `POST /admin/teams/{id}/add-user`

Cambiar el schema para aceptar email además de user_id:

```python
class AdminAddUserToTeam(BaseModel):
    user_id: uuid.UUID | None = None
    email: str | None = None

    @model_validator(mode='after')
    def check_one_present(self) -> 'AdminAddUserToTeam':
        if self.user_id is None and self.email is None:
            raise ValueError('Either user_id or email must be provided')
        return self

# En el endpoint:
async def add_user_to_team(..., body: AdminAddUserToTeam, ...):
    if body.user_id:
        user = await db.get(User, body.user_id)
    else:
        user = await db.scalar(select(User).where(User.email == body.email))
    if not user:
        raise HTTPException(404, 'User not found')
    ...
```

---

## BLOQUE 3B — SYSTEM STATUS DASHBOARD (nuevo)

### TAREA 3.6 — Página System: mostrar estado real de TODOS los servicios

**Objetivo:** El admin ve de un vistazo si la app está sana — cada servicio con punto de color, latencia en ms y mensaje de error si lo hay.

**Servicios a mostrar:**

| Servicio | Fuente del dato | Métrica clave |
|----------|----------------|---------------|
| PostgreSQL | ping `SELECT 1` en backend | latencia ms + ok/error |
| Redis | `PING` asyncio | latencia ms + ok/error |
| MinIO | `bucket_exists` | latencia ms + bucket ok/not found |
| API (FastAPI) | self-report (siempre ok si responde) | latencia 0 ms |
| Frontend (Nuxt) | `httpx.get(FRONTEND_URL)` desde backend | latencia ms + HTTP status |

**Cambios backend — `backend/app/schemas/admin.py`:**
```python
# Reemplazar ServiceHealth (strings simples) por objetos estructurados
class ServiceStatus(BaseModel):
    status: str          # 'ok' | 'error' | 'unknown'
    latency_ms: float | None = None
    message: str | None = None

class ServiceHealth(BaseModel):
    postgres: ServiceStatus
    redis:    ServiceStatus
    minio:    ServiceStatus
    api:      ServiceStatus   # ← nuevo
    frontend: ServiceStatus   # ← nuevo

# AlertEngineInfo: añadir next_run_at y status string
class AlertEngineInfo(BaseModel):
    running: bool
    last_run_at: datetime | None
    last_run_error: str | None
    last_run_alerts_created: int
    next_run_at: datetime | None = None   # ← nuevo
    status: str = 'unknown'               # 'running'|'stopped'|'error'
```

**Cambios backend — `backend/app/api/admin.py` endpoint `GET /system`:**
```python
import time, httpx

# Para cada servicio: medir latencia con time.perf_counter()
t0 = time.perf_counter()
await db.execute(text("SELECT 1"))
pg_latency = round((time.perf_counter() - t0) * 1000, 2)
pg = ServiceStatus(status="ok", latency_ms=pg_latency)

# API self-report
api_svc = ServiceStatus(status="ok", latency_ms=0.0, message="Self-reporting")

# Frontend ping
async with httpx.AsyncClient(timeout=3.0) as client:
    resp = await client.get(settings.FRONTEND_URL)  # e.g. http://notabene_frontend:3000
fe = ServiceStatus(status="ok" if resp.status_code < 500 else "error", latency_ms=...)
```

**Cambios frontend — `frontend/types/index.ts`:**
```ts
// ServiceStatus: status es 'ok'|'error'|'unknown' (no 'healthy'|'degraded'|'down')
export interface ServiceStatus {
  status: 'ok' | 'error' | 'unknown'
  latency_ms?: number | null
  message?: string | null
}

// SystemHealth: añadir api y frontend, corregir campos
export interface SystemHealth {
  services: {
    postgres: ServiceStatus
    redis:    ServiceStatus
    minio:    ServiceStatus
    api:      ServiceStatus    // ← nuevo
    frontend: ServiceStatus    // ← nuevo
  }
  alert_engine: {
    running: boolean
    last_run_at: string | null
    last_run_error: string | null
    last_run_alerts_created: number
    next_run_at?: string | null
    status: string
  }
  ws_connections: number          // era websocket.active_connections
  refresh_tokens_count: number    // ← nuevo
  sentry_dsn_configured: boolean  // ← nuevo
  sentry_recent_errors?: any[] | null
}
```

**Cambios frontend — `components/admin/AdminSystemHealth.vue`:**
- Grid de 5 service cards (postgres, redis, minio, api, frontend)
- Punto de color: verde=ok, rojo=error, gris=unknown
- Latencia en ms debajo del status
- Mensaje de error en naranja si `status === 'error'`
- Corregir `health.websocket.active_connections` → `health.ws_connections`
- Corregir `health.alert_engine.last_run` → `health.alert_engine.last_run_at`
- Añadir tarjeta de Refresh Tokens activos
- Storage breakdown: llamar endpoint separado `/api/admin/system/storage-breakdown`

**Cambios frontend — `stores/admin.ts`:**
```ts
async function fetchSystemHealth() {
  try {
    systemHealth.value = await getApi()<SystemHealth>('/api/admin/system')
    // Storage breakdown es endpoint separado
    storageBreakdown.value = await getApi()<StorageBreakdown[]>('/api/admin/system/storage-breakdown')
  } catch {
    systemHealth.value = null
    storageBreakdown.value = []
  }
}
```

**Ficheros a modificar:**
- `backend/app/schemas/admin.py` — `ServiceStatus`, `ServiceHealth`, `AlertEngineInfo`
- `backend/app/api/admin.py` — endpoint `GET /system` con latencias reales + frontend ping
- `frontend/types/index.ts` — `ServiceStatus`, `SystemHealth`
- `frontend/stores/admin.ts` — `fetchSystemHealth` llama también a storage-breakdown
- `frontend/components/admin/AdminSystemHealth.vue` — 5 service cards + campos corregidos
- `frontend/pages/admin/system.vue` — título i18n, pasar `store.storageBreakdown`

---

## BLOQUE 4 — POLISH Y CALIDAD

### TAREA 4.1 — Admin sidebar: active state correcto para audit-log

Después del fix de rutas (Tarea 1.1), verificar que el active state funciona:
```ts
// isActive logic:
const isActive = (item) => {
  if (item.path === '/admin') return route.path === '/admin'
  return route.path.startsWith(item.path)
}
```

### TAREA 4.2 — Dashboard KPI cards: mostrar subvalores

Aprovechar los datos ricos del backend para los KPI cards:

| Card | Valor principal | Subtexto |
|------|----------------|---------|
| Users | `stats.users.total` | `+{new_this_week} this week` |
| Teams | `stats.teams.total` | `{suspended} suspended` |
| Storage | `stats.storage.used_gb` GB | `{files_count} files` |
| Sessions | `stats.active_sessions` | — |
| Experiments | `stats.experiments.total` | `{in_progress} in progress` |
| Alerts | `stats.alerts_unresolved` | — |

### TAREA 4.3 — Announcements: traducción completa

Verificar que `pages/admin/announcements.vue` usa claves i18n para todos sus labels.
Las claves `admin_ann_*` ya existen en locales — verificar que ningún string esté hardcodeado.

### TAREA 4.4 — Audit log: paginación y fecha legible

- Verificar que la paginación funciona (store.fetchAuditLog con params de página)
- El campo `performed_at` / `created_at` mostrar en formato localizado: `new Intl.DateTimeFormat(locale).format(new Date(entry.created_at))`

---

## ORDEN DE IMPLEMENTACIÓN

```
Semana 1 — Bugs bloqueantes:
  [ ] 1.1  Fix ruta audit-log sidebar
  [ ] 1.2  Fix AdminStats tipo + index.vue KPIs
  [ ] 1.3  Fix SystemHealth tipo + system.vue
  [ ] 1.4  Fix impersonateUser campo access_token
  [ ] 1.5  Fix addUserToTeam (backend acepta email)

Semana 2 — Traducciones:
  [ ] 2.1  Añadir claves faltantes en en.json + fr.json
  [ ] 2.2  Sustituir strings FR en users.vue
  [ ] 2.3  Sustituir strings FR en teams.vue
  [ ] 2.4  Fix filtros audit-log con claves audit_*

Semana 3 — Funcionalidad completa:
  [ ] 3.1  Dashboard team_health desde store.teams + charts mapeados
  [ ] 3.2  System page: ws_connections, storage breakdown, sentry
  [ ] 3.3  Users: todas las acciones con i18n
  [ ] 3.4  Teams: añadir suspend/reactivate en drawer
  [ ] 3.5  Backend: addUserToTeam acepta email
  [ ] 3.6  System status dashboard: 5 servicios con latencia real (postgres/redis/minio/api/frontend)

Semana 4 — Polish:
  [x] 4.1  Active state sidebar correcto
  [x] 4.2  KPI subvalores en dashboard
  [x] 4.3  Announcements i18n check
  [x] 4.4  Audit log paginación + fechas
```

---

## FICHEROS A MODIFICAR (resumen)

| Fichero | Cambios |
|---------|---------|
| `frontend/layouts/admin.vue` | Fix sidebar paths + active state |
| `frontend/types/index.ts` | Fix `AdminStats`, `SystemHealth` interfaces |
| `frontend/stores/admin.ts` | Fix `impersonateUser`, `addUserToTeam`, `fetchSystemHealth` |
| `frontend/pages/admin/index.vue` | Mapeo KPIs, team_health desde teams, charts |
| `frontend/pages/admin/system.vue` | ws_connections, storage breakdown, sentry |
| `frontend/pages/admin/users.vue` | i18n completo, fix impersonation |
| `frontend/pages/admin/teams.vue` | i18n completo, suspend/reactivate en drawer |
| `frontend/pages/admin/audit-log.vue` | Filtros con claves `audit_*` |
| `frontend/locales/en.json` | +35 claves admin faltantes |
| `frontend/locales/fr.json` | +35 claves admin faltantes |
| `backend/app/api/admin.py` | addUserToTeam acepta email |
| `backend/app/schemas/admin.py` | `AdminAddUserToTeam` acepta email opcional |

---

*Plan generado por análisis estático completo del código. Cada fix tiene fichero y línea exactos.*
