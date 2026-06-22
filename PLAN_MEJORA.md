# NotaBene — Plan de Mejora & Acabado

> **Objetivo**: Transformar el MVP en una app de startup seria, con UX impecable, diseño espectacular en todos los dispositivos y funcionalidad completa.
> 
> **Estado general**: 🟡 En progreso — Fase 3C completada, 3A/3B pendientes

---

## Leyenda de estados
- ✅ Completado
- 🔄 En progreso
- ⬜ Pendiente
- ❌ Bloqueado

---

## Fase 1 — Infraestructura Crítica
> Sin esto la app no es usable. Bloquea todo lo demás.

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 1.1 | Persistir `refreshToken` en `localStorage` en `setTokens()` + limpiar en `clearState()` | `stores/auth.ts` | ✅ | Base para restauración de sesión |
| 1.2 | Plugin `auth-restore.client.ts` — lee localStorage, llama `/refresh`, inyecta `accessToken` en Pinia **antes** de que corra el middleware | `plugins/auth-restore.client.ts` (nuevo) | ✅ | **Elimina el F5-logout** |
| 1.3 | Guard de equipo en middleware — si `user.team_id === null`, solo permitir `/team` y `/settings` | `middleware/auth.global.ts` | ✅ | **Elimina el 403** en users sin equipo |
| 1.4 | `pathPrefix: false` en nuxt.config → `TheTopbar`/`TheSidebar` resuelven por filename | `nuxt.config.ts` | ✅ | Elimina warnings de componentes |
| 1.5 | Quitar `readonly()` del return del auth store (Pinia ya protege el estado) | `stores/auth.ts` | ✅ | Elimina los 3 readonly warnings de DevTools |
| 1.6 | Limpiar `middleware: ['auth', 'admin']` en 6 páginas admin — quitar `'auth'` redundante | `pages/admin/*.vue` | ✅ | Elimina "Unknown route middleware: auth" en admin |

---

## Fase 2 — Feedback Visual
> Sin esto la app parece rota aunque funcione.

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 2.1 | Sistema de toasts global — `useToast()` singleton + `<AppToast>` con iconos + TransitionGroup | `composables/useToast.ts` + `components/ui/AppToast.vue` | ✅ | Slide from right, 4 tipos |
| 2.2 | `useConfirm()` singleton + `<AppConfirm>` modal — reemplaza todos los `confirm()` nativos | `composables/useConfirm.ts` + `components/ui/AppConfirm.vue` | ✅ | Promise-based, variante danger |
| 2.3 | `AppButton` con prop `loading` — spinner inline, deshabilita mientras petición en vuelo | `components/ui/AppButton.vue` | ✅ | Evita doble submit |
| 2.4 | Montar `<AppToast />` + `<AppConfirm />` en los dos layouts | `layouts/default.vue` + `layouts/admin.vue` | ✅ | |
| 2.5 | Error boundary global Vue — captura errores no manejados | `plugins/error-handler.client.ts` | ✅ | |
| 2.6 | Toasts + confirm en experiments — proyectos y experimentos | `pages/experiments/index.vue` + `[id].vue` | ✅ | Creación, renombrado, archivado, borrado, cambio estado |
| 2.7 | Toasts + confirm en inventory — artículos, lotes, comandas | `pages/inventory.vue` | ✅ | confirm antes de borrar, toast en import |
| 2.8 | Toasts + confirm en animals | `pages/animals.vue` | ✅ | |
| 2.9 | Toasts + confirm en protocols | `pages/protocols.vue` | ✅ | Archive, duplicate, delete, link, save |
| 2.10 | Toasts + confirm en alerts | `pages/alerts.vue` | ✅ | Resolve, delete, created |
| 2.11 | Settings — convertir feedback inline a toast | `pages/settings.vue` | ✅ | Eliminados los divs .feedback |
| 2.12 | TeamEmpty — toast éxito al crear/unirse a equipo | `components/modules/team/TeamEmpty.vue` | ✅ | |
| 2.13 | Fix `auth-restore.client.ts` — usar tipo `AuthResponse` correcto | `plugins/auth-restore.client.ts` | ✅ | Eliminaba error TS |

---

## Fase 3 — Diseño & Responsivo
> La app debe verse **espectacular** en móvil (como app nativa), tablet y escritorio.

### 3A — Responsivo multiplataforma

| # | Tarea | Estado | Notas |
|---|-------|--------|-------|
| 3A.1 | **Móvil (320–767px)**: sidebar como drawer animado (slide desde izquierda), overlay oscuro, bottom nav opcional para las 4 rutas principales | ⬜ | Target: se siente app nativa iOS/Android |
| 3A.2 | **Tablet (768–1023px)**: sidebar colapsado a iconos (64px de ancho), hover expande, contenido a pantalla completa | ⬜ | |
| 3A.3 | **Desktop (1024px+)**: sidebar completo 240px, layout actual — auditar padding, tipografía y espaciados | ⬜ | |
| 3A.4 | Topbar responsivo — en móvil: solo hamburger + logo + avatar. En desktop: logo + breadcrumb + controles completos | ⬜ | |
| 3A.5 | Tablas → cards en móvil (todas las páginas con tablas: inventario, animales, protocolos, equipo) | ⬜ | |
| 3A.6 | Modales full-screen en móvil (width: 100%, height: 100%, border-radius solo top) | ⬜ | |
| 3A.7 | Touch targets mínimo 44px en todos los botones e iconos interactivos | ⬜ | Estándar Apple HIG / Material |
| 3A.8 | Inputs con `font-size: 16px` en móvil para evitar zoom automático de iOS | ⬜ | |
| 3A.9 | Swipe gesture en sidebar móvil (abrir/cerrar deslizando) | ⬜ | Nice-to-have |

### 3B — Paridad de diseño con old_version

| # | Tarea | Estado | Notas |
|---|-------|--------|-------|
| 3B.1 | Circuit pattern de fondo (`body::before` con grid cyan 3% 40×40px) | ⬜ | Identidad visual de NotaBene |
| 3B.2 | Loading screen animada al arrancar (logo + spinner + "Loading…") | ⬜ | |
| 3B.3 | Auditoría auth page vs old_version — card, tabs, inputs, botón gradient | ⬜ | |
| 3B.4 | Auditoría dashboard vs old_version — stat cards, sección experimentos recientes, alertas activas | ⬜ | |
| 3B.5 | Auditoría experimentos vs old_version — lista con filtros, detalle con steps/notes/files | ⬜ | |
| 3B.6 | Auditoría inventario vs old_version — tabla, badges de stock, modal edición | ⬜ | |
| 3B.7 | Auditoría animales vs old_version | ⬜ | |
| 3B.8 | Auditoría protocolos vs old_version | ⬜ | |
| 3B.9 | Auditoría team vs old_version — empty state onboarding, member cards, invite code box | ⬜ | |
| 3B.10 | Auditoría settings vs old_version | ⬜ | |
| 3B.11 | Auditoría admin panel | ⬜ | |

---

## Fase 3C — i18n Completo ✅
> Con el navegador en inglés, la app sigue mostrando texto en francés. El problema NO son claves faltantes (ambos archivos tienen 398 claves idénticas) sino **strings hardcodeados en francés** directamente en los templates Vue, saltándose el sistema i18n.

### Diagnóstico (resuelto)
- `fr.json` y `en.json`: **~970 claves** cada uno, completamente sincronizadas
- Todos los strings hardcodeados en francés reemplazados por llamadas `t()`
- Valores de DB en francés (species, status) conservados correctamente como `value=` con label traducido

### Tareas

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 3C.1 | Sustituir strings en `experiments/index.vue` | `pages/experiments/index.vue` | ✅ | |
| 3C.2 | Sustituir en `experiments/[id].vue` | `pages/experiments/[id].vue` | ✅ | |
| 3C.3 | Sustituir en `ExpModal.vue` | `components/modules/experiments/ExpModal.vue` | ✅ | |
| 3C.4 | Sustituir en `animals.vue` | `pages/animals.vue` | ✅ | |
| 3C.5 | Sustituir en modales de animales | `components/modules/animals/` (6 modales) | ✅ | Computed maps para species/status/tracking/sex |
| 3C.6 | Sustituir en `protocols.vue` + `ProtocolModal.vue` + `ProtocolImportModal.vue` + `ProtocolCard.vue` + `ProtocolPreview.vue` | `pages/protocols.vue` + componentes | ✅ | |
| 3C.7 | Sustituir en `inventory.vue` | `pages/inventory.vue` | ✅ | |
| 3C.8 | Sustituir en `alerts.vue` + componentes | `pages/alerts.vue` + componentes | ✅ | |
| 3C.9 | Sustituir en panel admin (páginas + componentes) | `pages/admin/` + `components/admin/` | ✅ | AdminUserTable, AdminTeamTable, AdminAuditLog, AdminAnnouncementModal, AdminSystemHealth, admin/index.vue |
| 3C.10 | Sustituir en componentes de experiments | `ExpAnimalTable`, `ExpFileTable`, `ExpReagentTable`, `ExpChat`, `ExpNoteList`, `ExpFigurePanel` | ✅ | |
| 3C.11 | Sustituir en `AnimalStatsView` + `AppToast` | `components/modules/animals/` + `components/ui/` | ✅ | aria-label también |
| 3C.12 | Claves EN/FR sincronizadas — ~130 claves nuevas añadidas | `locales/en.json` + `locales/fr.json` | ✅ | Build limpio, sin errores |

---

## Fase 4 — Funcionalidad Completa

| # | Tarea | Estado | Notas |
|---|-------|--------|-------|
| 4.1 | Flujo completo proyectos: crear → editar → archivar → borrar | ⬜ | |
| 4.2 | Flujo completo experimentos: crear → pasos → notas → comentarios → cambio de estado | ⬜ | |
| 4.3 | Subida de archivos en detalle de experimento (drag & drop) | ⬜ | |
| 4.4 | Exportar experimento a Word (.docx) | ⬜ | |
| 4.5 | Inventario CRUD completo + alertas de stock bajo | ⬜ | |
| 4.6 | Animales CRUD completo | ⬜ | |
| 4.7 | Protocolos CRUD completo + import PDF | ⬜ | |
| 4.8 | Equipo — crear equipo, invite code, unirse, kick member, permisos | ⬜ | |
| 4.9 | Alertas — crear, acknowledge, filtrar por tipo/prioridad | ⬜ | |
| 4.10 | Settings — perfil, cambio de contraseña, preferencias | ⬜ | |
| 4.11 | Admin — gestión de usuarios, suspensión, anuncios, audit log | ⬜ | |
| 4.12 | WebSocket — indicador tiempo real en topbar, actualizaciones en vivo en experimento abierto | ⬜ | |

---

## Fase 5 — Calidad & Producción

| # | Tarea | Estado | Notas |
|---|-------|--------|-------|
| 5.1 | i18n completo — todas las claves presentes en FR y EN, sin claves faltantes | ⬜ | |
| 5.2 | Cero errores en consola del navegador en flujo normal | ⬜ | |
| 5.3 | Cero warnings en terminal de Nuxt | ⬜ | |
| 5.4 | Performance — lazy loading de páginas pesadas, imágenes optimizadas | ⬜ | |
| 5.5 | SEO básico — meta tags, title dinámico por página | ⬜ | |
| 5.6 | PWA — manifest, service worker, installable en móvil | ⬜ | Nice-to-have |

---

## Log de cambios

| Fecha | Fase | Cambio |
|-------|------|--------|
| 2026-06-21 | Setup | Upgrade `@nuxtjs/i18n` v8 → v9 (fix `getActiveHead` SyntaxError) |
| 2026-06-21 | Setup | Fix `restructureDir: false` en nuxt.config para locales |
| 2026-06-21 | Setup | Fix plugin i18n-locale con `enforce: 'post'` y `nuxtApp.$i18n` |
| 2026-06-21 | Setup | Fix auth page tabs con `v-if`/`v-else` en lugar de CSS class toggling |
| 2026-06-21 | Setup | Eliminar `middleware: 'auth'` de todas las páginas (solo existe `auth.global.ts`) |
| 2026-06-21 | Setup | Fix `stores/experiments.ts` — `fetchExperiments`, `r.products_used`, `r.animals_used` |
| 2026-06-21 | Setup | Fix `settings.vue` — `teamStore.team` en lugar de `teamStore.currentTeam` |
| 2026-06-21 | Fase 1 | ✅ `import.meta.server` guard en middleware — SSR ya no redirige antes de que el plugin corra |
| 2026-06-21 | Fase 1 | ✅ Persistencia sesión con `nb_rt` en localStorage + plugin `auth-restore.client.ts` — F5 RESUELTO |
| 2026-06-21 | Fase 1 | ✅ Guard de equipo en `auth.global.ts` — usuarios sin `team_id` van a `/team` |
| 2026-06-21 | Fase 1 | ✅ `pathPrefix: false` en nuxt.config — `TheTopbar`/`TheSidebar` resuelven correctamente |
| 2026-06-21 | Fase 1 | ✅ Quitado `readonly()` en auth store — elimina warnings de Vue DevTools |
| 2026-06-21 | Fase 1 | ✅ Limpieza `middleware: ['auth','admin']` → `['admin']` en 6 páginas admin |
| 2026-06-21 | Fase 2 | ✅ `useToast()` singleton + `AppToast.vue` rebuilt (TransitionGroup, iconos por tipo, slide animation) |
| 2026-06-21 | Fase 2 | ✅ `useConfirm()` singleton + `AppConfirm.vue` (modal teleport, variante danger) |
| 2026-06-21 | Fase 2 | ✅ `AppButton` con prop `loading` + spinner inline |
| 2026-06-21 | Fase 2 | ✅ `<AppToast>` + `<AppConfirm>` montados en `default.vue` y `admin.vue` |
| 2026-06-21 | Fase 2 | ✅ `plugins/error-handler.client.ts` — error boundary global Vue |
| 2026-06-21 | Fase 2 | ✅ Toasts + confirm en todas las páginas CRUD (experiments, inventory, animals, protocols, alerts, settings, team) |
| 2026-06-21 | Fase 2 | ✅ Fix `auth-restore.client.ts` — tipo `AuthResponse` correcto para `setTokens()` |
| 2026-06-21 | Fase 3C | ✅ i18n completo — todos los strings hardcodeados en francés reemplazados por `t()` en ~30 archivos Vue |
| 2026-06-21 | Fase 3C | ✅ ~130 claves nuevas añadidas a `en.json` y `fr.json` (sincronizadas) — total ~970 claves |
| 2026-06-21 | Fase 3C | ✅ Patrón computed maps para valores de DB en francés (species, status, tracking, sex) con labels traducidos |
| 2026-06-21 | Fase 3C | ✅ Fix error `Invalid linked format` en vue-i18n — eliminado `@name` de placeholders |
| 2026-06-22 | Fase 3C | ✅ Completada — build limpio, cero errores de compilación, Vite HMR estable |
