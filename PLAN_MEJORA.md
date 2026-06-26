# NotaBene — Plan de Mejora & Acabado

> **Objetivo**: Transformar el MVP en una app de startup seria, con UX impecable, diseño espectacular en todos los dispositivos y funcionalidad completa.
> 
> **Estado general**: ✅ Fases 1–6 + Olas 1–5 completadas (27-jun-2026). Ola 4: @menciones + alertas inteligentes + read/unread comentarios. Ola 5: animalario completo (folder cards, destete modal, mensajes animales, import CSV, stats completas, cruces compatibilidad, camadas, cohortes export).

---

## Leyenda de estados
- ✅ Completado
- 🟡 Parcial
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
| 3A.1 | **Móvil (320–767px)**: sidebar como drawer animado (slide desde izquierda), overlay oscuro | ✅ | Implementado en `TheSidebar.vue` + `main.css` (transform cubic-bezier) |
| 3A.2 | **Tablet (768–1023px)**: sidebar colapsado a iconos (60px de ancho), hover expande con tooltip | ✅ | CSS breakpoint 768px, tooltips via `::after` |
| 3A.3 | **Desktop (1024px+)**: sidebar completo 234px, layout actual — auditar padding, tipografía y espaciados | 🟡 | Sidebar a 234px (spec 240px), sin auditoría formal |
| 3A.4 | Topbar responsivo — en móvil: solo hamburger + logo + avatar. En desktop: logo + breadcrumb + controles completos | ✅ | Hamburger visible en móvil, breadcrumb oculto |
| 3A.5 | Tablas → cards en móvil (todas las páginas con tablas: inventario, animales, protocolos, equipo) | 🟡 | ✅ inventory + animals / ❌ protocols + team + admin |
| 3A.6 | Modales full-screen en móvil (width: 100%, height: 100%, border-radius solo top) | ✅ | Implementado en `main.css` |
| 3A.7 | Touch targets mínimo 44px en todos los botones e iconos interactivos | ✅ | `.btn min-height: 44px`, `.nav-item min-height: 48px` en CSS |
| 3A.8 | Inputs con `font-size: 16px` en móvil para evitar zoom automático de iOS | ✅ | `font-size: 16px !important` en CSS |
| 3A.9 | Swipe gesture en sidebar móvil (abrir/cerrar deslizando) | ✅ | Touch listeners en `TheSidebar.vue`, zona edge 44px, umbral 55px |
| 3A.10 | **BONUS** Bottom nav en móvil — 4 rutas principales + More | ✅ | `TheBottomNav.vue` — no estaba en el plan original |

**Pendiente en 3A:**
- Cards móvil en `protocols.vue`, `team.vue` y tablas de admin

### 3B — Paridad de diseño con old_version

> Auditoría completada el 2026-06-26. La app actual **supera** al prototipo en todas las áreas: mejores shadows, animaciones de entrada, gradientes, blur más intenso, accent bars, lift effects. El prototipo era un MVP estático sin animaciones ni efectos.

| # | Tarea | Estado | Notas |
|---|-------|--------|-------|
| 3B.1 | Circuit pattern de fondo (`body::before` con grid cyan 44×44px) | ✅ | Implementado en `main.css` con linear-gradients |
| 3B.2 | Loading screen animada al arrancar (logo + spinner + "Loading…") | ✅ | `plugins/loading-screen.client.ts` + CSS fade-out |
| 3B.3 | Auditoría auth page vs old_version | ✅ | App actual: blur(20px) vs blur(16px) proto, animación slideUp, shadow 3 capas con glow cyan, botón gradient idéntico. **Mejorado** |
| 3B.4 | Auditoría dashboard vs old_version | ✅ | App actual: stat cards con gradiente + barra top + lift hover + dark shadow vs tarjetas planas del proto. **Mejorado** |
| 3B.5 | Auditoría experimentos vs old_version | ✅ | Lista con filtros, project grid, detalle con tabs, steps, notes, files — paridad completa. **Mejorado con drag&drop** |
| 3B.6 | Auditoría inventario vs old_version | ✅ | Tabla con badges de stock, modal edición, tabs stock/orders/alerts — paridad completa |
| 3B.7 | Auditoría animales vs old_version | ✅ | Registro + matings + litters + cohorts — supera al prototipo que era una tabla simple |
| 3B.8 | Auditoría protocolos vs old_version | ✅ | Grid/list view, preview, import PDF, archive, duplicate — paridad completa |
| 3B.9 | Auditoría team vs old_version | ✅ | TeamEmpty (create/join), TeamView (invite code box monoespaciado, member cards, kick/leave) — paridad completa |
| 3B.10 | Auditoría settings vs old_version | ✅ | Perfil + idioma + cambio de contraseña — supera al prototipo (que solo tenía nombre/lab) |
| 3B.11 | Auditoría admin panel | ✅ | Dashboard con KPIs + charts Chart.js + team health table — supera al prototipo (que no tenía panel admin) |

**Decisión de diseño confirmada:** sidebar como lista vertical (estilo actual) en lugar del grid 2 columnas del prototipo — más estándar para web, mejor legibilidad.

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
| 4.1 | Flujo completo proyectos: crear → editar → archivar → borrar | 🟡 | Stores tienen métodos CRUD, no verificado end-to-end |
| 4.2 | Flujo completo experimentos: crear → pasos → notas → comentarios → cambio de estado | ✅ | Añadidos `deleteNote`, `updateNote`, `deleteStep`, `updateStep`, `deleteComment` al store y wired en `[id].vue` + `ExpNoteList` + `ExpChat` |
| 4.3 | Subida de archivos en detalle de experimento (drag & drop) | ✅ | `@dragover`/`@dragenter`/`@dragleave`/`@drop` en `ExpFileTable.vue`, visual feedback con clase `upload-zone--drag` |
| 4.4 | Exportar experimento a Word (.docx) + PDF | ✅ | `ExpExportModal.vue` + `export_service.py` backend — weasyprint (PDF) + python-docx (Word). Endpoints POST /export/pdf y /export/word |
| 4.5 | Inventario CRUD completo + alertas de stock bajo | ✅ | CRUD completo + tab Alertas con out-of-stock/expired/low-stock generadas automáticamente |
| 4.6 | Animales CRUD completo | ✅ | CRUD + Matings + Litters + Cohorts completamente implementado |
| 4.7 | Protocolos CRUD completo + import PDF | ✅ | Create/Edit/Delete/Archive/Duplicate/Preview/Link + `ProtocolImportModal` |
| 4.8 | Equipo — crear equipo, invite code, unirse, kick member, permisos | ✅ | `TeamEmpty` (create/join) + `TeamView` (invite code, kick, leave, disband) |
| 4.9 | Alertas — crear, acknowledge, filtrar por tipo/prioridad | ✅ | Manual alert create + resolve + delete + filter por nivel |
| 4.10 | Settings — perfil, cambio de contraseña, preferencias | ✅ | Perfil + idioma + formulario cambio de contraseña con `auth.changePassword()` |
| 4.11 | Admin — gestión de usuarios, suspensión, anuncios, audit log | 🟡 | Dashboard completo, páginas admin/ existen, pendiente verificar end-to-end |
| 4.12 | WebSocket — indicador tiempo real en topbar, actualizaciones en vivo en experimento abierto | ✅ | `useWebSocket.ts` con auto-reconexión exponencial (3s–30s); indicador color en topbar |

---

## Fase 5 — Calidad & Producción

| # | Tarea | Estado | Notas |
|---|-------|--------|-------|
| 5.1 | i18n completo — todas las claves presentes en FR y EN, sin claves faltantes | ✅ | Completado en Fase 3C (~970+ claves incluyendo password change) |
| 5.2 | Cero errores en consola del navegador en flujo normal | ⬜ | Requiere runtime testing |
| 5.3 | Cero warnings en terminal de Nuxt | ⬜ | Requiere build log inspection |
| 5.4 | Performance — lazy loading de páginas pesadas, imágenes optimizadas | ✅ | `manualChunks` en `nuxt.config.ts`: chunks separados para `charts`, `admin`, `experiments` |
| 5.5 | SEO básico — meta tags, title dinámico por página | ✅ | `useHead()` en todas las páginas principales con títulos dinámicos (incluyendo título del experimento activo) |
| 5.6 | PWA — manifest, service worker, installable en móvil | ✅ | `public/sw.js` con cache-first para assets + network-first para API + offline fallback + `plugins/sw-register.client.ts` |

---

## Lo que realmente falta (resumen ejecutivo)

| Prioridad | Tarea | Esfuerzo | Estado |
|-----------|-------|----------|--------|
| 🔴 Alta | Cards móvil en `protocols.vue`, `team.vue`, tablas admin (3A.5 incompleto) | Medio | ⬜ |
| 🟡 Media | Runtime: cero errores consola y warnings Nuxt (5.2/5.3) | Variable | ⬜ |
| 🟢 Baja | Admin pages verificar end-to-end (users, teams, announcements, audit log) | Medio | ⬜ |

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
| 2026-06-26 | Análisis | ✅ Análisis real del proyecto — descubierto ~75% completado (plan desactualizado). 3A casi completa, 3B.1/3B.2 hechas, 4.12 WebSocket completo |
| 2026-06-26 | Fase 4 | ✅ 4.3 Drag & drop real en `ExpFileTable.vue` — handlers dragover/dragenter/dragleave/drop + visual `upload-zone--drag` |
| 2026-06-26 | Fase 4 | ✅ 4.2 Delete de notas (`deleteNote`) y comentarios (`deleteComment`) en store + `ExpNoteList` + `ExpChat` + `[id].vue` |
| 2026-06-26 | Fase 4 | ✅ 4.2 Métodos `updateStep`, `updateNote` añadidos al store de experiments |
| 2026-06-26 | Fase 4 | ✅ 4.10 Cambio de contraseña — formulario en `settings.vue` + `auth.changePassword()` en auth store |
| 2026-06-26 | Fase 5 | ✅ 5.5 SEO dinámico — `useHead()` en todas las páginas (dashboard, experiments, [id], inventory, animals, alerts, protocols, team, settings, auth) |
| 2026-06-26 | Fase 5 | ✅ 5.4 Lazy loading — `manualChunks` en `nuxt.config.ts` para charts, admin, experiments |
| 2026-06-26 | Fase 5 | ✅ 5.6 PWA completa — `public/sw.js` (cache-first assets, network-first API, offline fallback) + `plugins/sw-register.client.ts` |
| 2026-06-26 | i18n | ✅ 8 claves nuevas añadidas (settings_password, settings_current_password, settings_new_password, settings_confirm_password, settings_change_password, settings_password_changed, settings_password_mismatch, exp_drop_now) |
| 2026-06-26 | Fase 3B | ✅ Auditorías 3B.3–3B.11 completadas — old_version localizado en `old-version/notabene-app.html`. App actual supera al prototipo en todas las áreas (mejor shadow, animaciones, gradientes, blur). Sidebar lista vertical confirmado como decisión de diseño. |
| 2026-06-26 | Fase 3A | ✅ 3A.5 Cards móvil — `protocols.vue` list view, `AdminUserTable.vue`, `AdminTeamTable.vue` (data-label + CSS @media), `TeamView.vue` (header responsive). Fix bug variable shadowing `v-for="t in tags"`. |
| 2026-06-26 | Types | ✅ Fix TS — `Experiment` añadidos `notes?: ExpNote[]` + `files?: ExpFile[]`; `Comment` añadido `id?: string`; `plugins/api.ts` cast `options as any` en retry 401 |
| 2026-06-26 | i18n | ✅ Claves nuevas: `general_actions`, `prot_dup_action` en EN/FR |
| 2026-06-26 | Fase 6 | ✅ i18n Español — `locales/es.json` (~970 claves), `nuxt.config.ts` registro `es`, `settings.vue` botón 🇪🇸, `i18n-locale.client.ts` detección automática de navegador en español |
| 2026-06-26 | Fase 6 | ✅ Fechas localizadas 3 idiomas — `composables/useI18nDate.ts` (nuevo): BCP-47 mapping + `fmtDate`/`fmtDateTime`/`fmtDateShort`/`voiceLang`. Aplicado en 13 archivos (pages + components) |
| 2026-06-26 | Fase 6 | ✅ Badges de estado (inventario + pedidos) traducidos — `statusLabel()`, `orderStatusLabel()`, `cohortStatusLabel()` con claves i18n. Filtros conservan valores DB en FR |
| 2026-06-26 | Fase 6 | ✅ Toggle idioma admin.vue cicla FR→EN→ES con `setLocale()` + localStorage |
| 2026-06-26 | Fase 7B | ✅ Botón "Modificar experimento" prominente + `ExpEditModal.vue` (todos los campos) + barra de acciones rápidas (resultado, reactivo, animal, nota, PDF, Word) |
| 2026-06-26 | Fase 8A | ✅ `ExpReagentTable.vue` → "Reactivos y elementos usados" (10 tipos) + `InventoryPickerModal.vue` + snapshot inmutable al vincular desde inventario (campo `inventory_item_id` + datos fijos) |
| 2026-06-26 | Fase 12 | ✅ Protocolo: reactivos/anticuerpos recomendados, condiciones, archivos vinculados + endpoint "usado en X experimentos" + snapshot inmutable en experimento (`protocol_snapshot` JSONB) + filtros avanzados (proyecto, fechas, etiquetas, autor) |
| 2026-06-26 | Migración | ✅ `0006_ola1_protocol_fields_and_snapshot.py` — añade campos a `protocols` y `protocol_snapshot` a `experiments` |
| 2026-06-26 | Fase 7C | ✅ `ExpFigurePanel.vue` overhaul completo (891 líneas): 4 layouts (single/side-by-side/triple/grid-2x2), sublabels A/B/C/D, drag-drop upload, título/leyenda/interpretación por figura, numeración automática, checkbox "incluir en export". Figuras movidas al tab Resultados. |
| 2026-06-26 | Fase 11 | ✅ `ExpExportModal.vue` + `backend/app/services/export_service.py` (1082 líneas): PDF via weasyprint (portada, secciones científicas, figuras, tablas) + Word via python-docx (headings reales, tablas editables, imágenes embebidas). Endpoints POST /export/pdf y /export/word. |
| 2026-06-26 | i18n | ✅ 1083 claves sincronizadas en FR/EN/ES — fig_* (figuras) + exp_export_* (modal export) + claves protocolo OLA1 |
| 2026-06-26 | Fix | ✅ CORS dev — `backend/app/main.py` añade `http://localhost:3000` siempre (no solo en ENVIRONMENT=development) |
| 2026-06-26 | Fix | ✅ Auth "Failed to fetch" — `plugins/api.ts` detecta `hostname === 'localhost'` y usa `http://localhost:8000` como baseURL (evita CORS con API de producción) |
| 2026-06-26 | Fix | ✅ Vite HMR WebSocket en Docker — `nuxt.config.ts` configura `hmr.port: 24678`, `docker-compose.yml` expone `24678:24678` |

---

## Fases 6–12 — Especificaciones funcionales consolidadas (26-jun-2026)

> Estas fases cubren todas las funcionalidades del documento "Especificaciones funcionales consolidadas". Priorizadas según la tabla P0/P1/P2 del documento (§10).
>
> **Regla central del documento**: No duplicar información ya introducida en "Nueva experiencia". La ficha de experimento reutiliza datos existentes y permite enriquecer progresivamente.

---

## Fase 6 — i18n Español *(P0 — base imprescindible)*

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 6.1 | Crear `locales/es.json` con todas las ~970 claves traducidas al español | `locales/es.json` (nuevo) | ✅ | ~970 claves, terminología científica española |
| 6.2 | Registrar `es` en `nuxt.config.ts` i18n locales | `nuxt.config.ts` | ✅ | `{ code: 'es', file: 'es.json', name: 'Español' }` |
| 6.3 | Añadir opción "Español" al selector de idioma en Settings | `pages/settings.vue` | ✅ | Botón 🇪🇸 + detección automática de navegador en ES |
| 6.4 | Guardar preferencia de idioma por usuario en backend (campo `preferred_language` en User) | `stores/auth.ts` + backend | ⬜ | Restaurar al reconectar — requiere cambio en backend (diferido) |
| 6.5 | Fechas localizadas en los 3 idiomas (composable `useI18nDate`) — fix dashboard, alertas, animales, inventario, protocolos, experimentos, componentes | `composables/useI18nDate.ts` (nuevo) + 13 archivos | ✅ | BCP-47: fr→fr-FR, es→es-ES, en→en-GB |
| 6.6 | Toggle de idioma en admin.vue cicla FR→EN→ES con `setLocale()` | `layouts/admin.vue` | ✅ | Persistido en localStorage |
| 6.7 | Badges de estado inventario y pedidos traducidos (valores DB en FR conservados, labels i18n) | `pages/inventory.vue` + `OrderModal.vue` | ✅ | `statusLabel()` + `orderStatusLabel()` + 9 claves nuevas en EN/FR/ES |
| 6.8 | Reconocimiento de voz adaptado al idioma activo (`voiceLang` en `useI18nDate`) | `pages/experiments/[id].vue` | ✅ | fr-FR / es-ES / en-US según locale |

---

## Fase 7 — Experimentos: Proyectos y Ficha avanzada *(P0/P1)*

### 7A — Proyectos/carpetas mejorados

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 7A.1 | Tarjetas de proyecto estilo Google Drive: nombre, nº experimentos, última modificación, estado badge, etiquetas, menú acciones (renombrar, archivar, eliminar, exportar) | `pages/experiments/index.vue` | ✅ | Reemplazar grid actual por tarjetas más ricas |
| 7A.2 | Estados de proyecto visibles en tarjeta: Activo / En pausa / Terminado / Archivado — badge de color | `pages/experiments/index.vue` | ✅ | |
| 7A.3 | Al abrir proyecto: vista filtrada con botón "← Volver" + lista de experimentos del proyecto | `pages/experiments/index.vue` | ✅ | |
| 7A.4 | Drag & drop de experimento → proyecto: zona de depósito visual sobre tarjeta de proyecto, resaltado durante arrastre, asociar al soltar | `pages/experiments/index.vue` | ✅ | HTML5 DragEvent (ya usado en ExpFileTable) |
| 7A.5 | Menú contextual "Mover a proyecto" para móvil (alternativa al drag & drop) | `pages/experiments/index.vue` | ✅ | Especificación móvil explícita del doc |
| 7A.6 | Proyecto "Sin clasificar" creado automáticamente para experimentos sin proyecto | `stores/experiments.ts` | ✅ | Virtual (frontend only, filtra project_id === null) |

### 7B — Ficha de experimento: acciones y edición

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 7B.1 | Botón "Modificar experimento" visible y prominente en la ficha — abre modal de edición completa | `pages/experiments/[id].vue` + `ExpEditModal.vue` (nuevo) | ✅ | Campos: título, proyecto, tipo protocolo, etiquetas, objetivo, read-out, descripción/notas, estado |
| 7B.2 | Botón "Modificar protocolo" dentro de la sección Protocolo de la ficha | `pages/experiments/[id].vue` | ✅ | Abre `ExpModal` para editar protocolo del experimento |
| 7B.3 | Resumen superior no editable en ficha: título, proyecto, tipo protocolo, estado badge, fecha creación, etiquetas | `pages/experiments/[id].vue` | ✅ | Cabecera con badge de estado, meta-chip de proyecto, fecha, tags |
| 7B.4 | Acciones visibles en barra superior de ficha: añadir resultado, vincular reactivo, vincular animal, añadir nota, descargar PDF, descargar Word | `pages/experiments/[id].vue` | ✅ | Barra `.action-bar` con scroll horizontal en móvil |

### 7C — Figuras integradas en Resultados

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 7C.1 | Mover figuras dentro de la sección "Resultados" (no sección aparte) | `pages/experiments/[id].vue` + `ExpFigurePanel.vue` | ✅ | Subsección dentro del tab Resultados, tras las notas |
| 7C.2 | Disposiciones múltiples: 1 imagen ancho completo, 2 lado a lado, 3 alineadas, cuadrícula 2x2 | `components/modules/experiments/ExpFigurePanel.vue` | ✅ | Selector visual de layout con íconos |
| 7C.3 | Por figura: título, leyenda, explicación/interpretación, numeración automática (Figura 1, 2…), reordenamiento | `components/modules/experiments/ExpFigurePanel.vue` | ✅ | Botones ↑↓, numeración Figura 1/2/3… |
| 7C.4 | Para figuras con varias imágenes: sublabels A, B, C, D con leyenda corta por imagen | `components/modules/experiments/ExpFigurePanel.vue` | ✅ | Automático según layout (side-by-side: A/B, triple: A/B/C, 2x2: A/B/C/D) |

### 7D — Comentarios de equipo avanzados

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 7D.1 | Menciones @nombre en comentarios: autocompletado al escribir @, resaltado visual de la mención | `components/modules/experiments/ExpChat.vue` | ⬜ | Crear alerta automática al mencionar |
| 7D.2 | Menciones @All: alerta para todos los miembros del equipo | `components/modules/experiments/ExpChat.vue` | ⬜ | |
| 7D.3 | Estado leído/no leído por comentario. Badge "nuevo mensaje" en ficha y en lista de experimentos | `components/modules/experiments/ExpChat.vue` + `pages/experiments/index.vue` | ⬜ | |
| 7D.4 | Opción "Incluir comentarios de equipo" en export (excluidos por defecto) | `pages/experiments/[id].vue` | ⬜ | |

---

## Fase 8 — Inventario: Lotes, Pedidos y Trazabilidad *(P0/P1)*

### 8A — Reactivos en experimentos

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 8A.1 | Renombrar "Tabla de anticuerpos" → "Reactivos y elementos usados". Tipos ampliados: anticuerpo primario, anticuerpo secundario, reactivo, kit, buffer, enzima, sonda, solvente, consumible, otro | `components/modules/experiments/ExpReagentTable.vue` | ✅ | 10 tipos en dropdown |
| 8A.2 | Botón "Vincular desde inventario": modal de búsqueda por nombre/tipo/proveedor/lote. Al seleccionar: autocompletar nombre, tipo, proveedor, referencia, lote, fecha caducidad, localización, cantidad disponible | `components/modules/experiments/ExpReagentTable.vue` + `InventoryPickerModal.vue` (nuevo) | ✅ | El usuario solo añade: cantidad usada, dilución, canal, condiciones, comentario |
| 8A.3 | Si el item no existe en inventario: permitir añadirlo manualmente en el experimento | `components/modules/experiments/ExpReagentTable.vue` | ✅ | Botón "Añadir manual" crea fila vacía editable |
| 8A.4 | La vinculación guarda snapshot del item (nombre, referencia, lote, caducidad, fecha de uso) — no cambia si el inventario cambia | `stores/experiments.ts` + `products_used` JSON | ✅ | Campo `inventory_item_id` + datos fijos en snapshot. Badge 📦 identifica items vinculados |

### 8B — Inventario por lotes

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 8B.1 | Estructura artículo general > lotes: cada artículo puede tener múltiples lotes (Lote A, B…) con fecha caducidad, cantidad y estado independientes | `pages/inventory.vue` + backend | ✅ | Tabla relacional `inventory_batches` + sección colapsable en InvModal |
| 8B.2 | Cuando lote llega a 0: marcarlo "Agotado", conservar historial, ocultar por defecto con opción de mostrar | `pages/inventory.vue` | ✅ | Soft-delete (status=Agotado), toggle "Mostrar agotados" |
| 8B.3 | Acción "Añadir stock": crea nuevo lote o actualiza el existente. Campos: número lote, cantidad, fecha caducidad, localización | `pages/inventory.vue` | ✅ | InvBatchModal.vue nuevo |
| 8B.4 | En inventario: mostrar pedido en curso, fecha, responsable y estado junto al artículo | `pages/inventory.vue` | ✅ | Badge "📦 Pedido en curso" en tabla de stock |

### 8C — Seguimiento de pedidos mejorado

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 8C.1 | Modal "Crear pedido" completa: artículo, proveedor, cantidad, unidad, responsable, fecha de pedido, fecha prevista de entrega, enlace web, comentario | `pages/inventory.vue` | ✅ | Ya existía en Ola 2 |
| 8C.2 | Estados de pedido: No pedido / A pedir / Pedido en curso / Recibido / Cancelado / Retrasado | `pages/inventory.vue` | ✅ | Ya existía en Ola 2 |
| 8C.3 | Al marcar pedido como "Recibido": flujo para añadir stock (número lote, fecha caducidad, localización), actualizar inventario y cerrar alerta relacionada | `pages/inventory.vue` | ✅ | OrderReceiveModal crea batch automáticamente; banner informativo añadido |
| 8C.4 | Alerta automática "Pedido retrasado" si fecha prevista superada sin recibir | Backend + `pages/alerts.vue` | ⬜ | Pendiente para Ola 4 |

### 8D — Trazabilidad cruzada inventario ↔ experimentos

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 8D.1 | En ficha de reactivo/inventario: sección "Experimentos donde fue usado" (fecha, cantidad, autor, enlace a experimento) | `pages/inventory.vue` | ✅ | Sección colapsable en InvModal, carga lazy |
| 8D.2 | Al vincular reactivo a experimento: el experimento aparece en el historial del item de inventario | Backend | ✅ | Query JSONB `products_used @> [{"inventory_item_id": "..."}]` |
| 8D.3 | Alertas visuales en inventario inline: badge "Caducado", badge "Caduca pronto", badge "Stock bajo", badge "Lote no indicado", badge "Referencia ausente" | `pages/inventory.vue` | ⬜ | Pendiente para Ola 4 |

---

## Fase 9 — Alertas: Separación y Menciones *(P1)*

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 9.1 | Separar UI en dos secciones: "Alertas automáticas" (generadas por sistema) y "Alertas manuales" (creadas por usuario) | `pages/alerts.vue` | ⬜ | |
| 9.2 | Cada alerta muestra: tipo, fuente (inventario/animalario/experimento/protocolo/equipo), prioridad, fecha, responsable, personas mencionadas, estado | `pages/alerts.vue` | ⬜ | |
| 9.3 | Alertas automáticas de inventario: "Stock bajo" + acción rápida "Crear pedido"; "Stock agotado" + "Crear pedido"; "Caducidad próxima"; "Pedido retrasado" | `pages/alerts.vue` + backend | ⬜ | Si cantidad < umbral → badge en inventario |
| 9.4 | Alertas manuales mejoradas: destinatarios (miembros específicos, @All, o sin destinatario), fecha límite, responsable, fuente vinculada opcional | `pages/alerts.vue` | ⬜ | |
| 9.5 | Acciones rápidas en alertas de inventario: crear pedido, añadir enlace de pedido, marcar como pedido, marcar como recibido, resolver alerta | `pages/alerts.vue` | ⬜ | |
| 9.6 | Menciones @nombre en alertas manuales, comentarios de experimento y notas de equipo: autocompletado + resaltado visual + alerta automática al mencionado | `pages/alerts.vue` + `ExpChat.vue` | ⬜ | Badge "mención" o "has sido identificado" al usuario afectado |
| 9.7 | @All: crea alerta para todos los miembros del equipo | Múltiples componentes | ⬜ | |
| 9.8 | Alerta debe contener: autor, personas mencionadas, fuente, extracto del mensaje, enlace directo al elemento, fecha/hora, estado leído/no leído | Backend + `pages/alerts.vue` | ⬜ | |

---

## Fase 10 — Animalario: Ficha completa y flujos avanzados *(P1/P2)*

### 10A — Estructura y navegación

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 10A.1 | Tarjetas/carpetas clicables en parte superior: Colonias, Cruces, Camadas, Cohortes, Animales activos, Archivo, Estadísticas | `pages/animals.vue` | ⬜ | Estilo Google Drive / carpetas clicables |
| 10A.2 | Registro global de animales conservado debajo de las tarjetas de sección | `pages/animals.vue` | ⬜ | |

### 10B — Ficha animal y creación progresiva

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 10B.1 | Ficha animal completa: ID definitivo, ID temporal si no destetado, fecha nacimiento (con opción "fecha desconocida"), fecha aproximada/incierta, genotipo, línea, colonia, generación, jaula, padre, madre, camada de origen, estado vital, estado de seguimiento, uso actual, proyecto, cohorte | `components/modules/animals/` | ⬜ | |
| 10B.2 | Creación progresiva: permitir crear animal con solo especie + sexo. Resto de campos opcionales completables después | `components/modules/animals/` | ⬜ | Regla del documento: no obligar datos que no se tienen |
| 10B.3 | Fecha desconocida: opción "fecha desconocida" para animales importados. No activar alertas J+21 sin fecha válida | `components/modules/animals/` | ⬜ | |
| 10B.4 | Genotipo progresivo: puede quedar vacío. Estados: "no indicado", "a genotipar", "genotipado en curso", "genotipo confirmado" | `components/modules/animals/` | ⬜ | |
| 10B.5 | Experimentos vinculados visibles en la ficha animal | `components/modules/animals/` | ⬜ | |

### 10C — Destete e ID definitivo

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 10C.1 | Alerta automática "Destete a planificar" a J+21 desde fecha de nacimiento | Backend + `pages/alerts.vue` | ⬜ | Solo si fecha de nacimiento conocida |
| 10C.2 | Badge "A destetar" visible en registro de animales | `pages/animals.vue` | ⬜ | |
| 10C.3 | Botón "Marcar como destetado / asignar ID": modal con ID definitivo, jaula, sexo (si se conoce), genotipo (si se conoce), nota | `components/modules/animals/` | ⬜ | Reemplaza ID temporal, estado = Destetado, guarda evento en historial |

### 10D — Notas y mensajes en animales

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 10D.1 | Notas en ficha animal con importancia: normal / importante / crítica. Estado: activa / resuelta / archivada | `components/modules/animals/` | ⬜ | |
| 10D.2 | Badges en registro: Nota, Atención, Crítica | `pages/animals.vue` | ⬜ | |
| 10D.3 | Sección "Discusión / Mensajes" en ficha animal: mensajes, respuestas, menciones @nombre, adjunto simple, leído/no leído, badge nuevo mensaje | `components/modules/animals/` | ⬜ | |

### 10E — Cruces y camadas avanzados

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 10E.1 | Cruces: tarjetas estilo carpetas. Campos: nombre, macho, hembra, jaula, fecha de cruce, proyecto, objetivo, genotipos esperados, notas | `components/modules/animals/` | ⬜ | |
| 10E.2 | Estados de cruce: planificado / activo / separado / camada obtenida / sin camada / fracaso / terminado / archivado | `components/modules/animals/` | ⬜ | |
| 10E.3 | Controles de compatibilidad en crear cruce: estado vital compatible, no eutanasiado/fallecido/transferido, compatibilidad de sexo, alerta si ya en cruce activo | `components/modules/animals/` | ⬜ | |
| 10E.4 | Ficha de cruce: info general, padres vinculados, historial, notas, mensajes, camada obtenida, animales resultantes | `components/modules/animals/` | ⬜ | |
| 10E.5 | Botón "Declarar camada" desde ficha de cruce: modal con fecha nacimiento (aproximada/incierta), número de crías, jaula, colonia, línea, generación | `components/modules/animals/` | ⬜ | Crea automáticamente recién nacidos con estado "Recién nacido" |
| 10E.6 | Ficha de camada: padres, fecha nacimiento, número crías, jaula, línea, colonia, generación, estado, lista de crías, historial, notas y mensajes | `components/modules/animals/` | ⬜ | |

### 10F — Líneas, colonias, generaciones y cohortes

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 10F.1 | Campos estructurantes "Línea", "Colonia", "Generación" en animales, cruces, camadas. Filtrables y agrupables en el registro | `pages/animals.vue` + `components/modules/animals/` | ⬜ | |
| 10F.2 | Cohortes: ficha completa con nombre, proyecto, tipo de experimento, objetivo, animales incluidos, criterios de inclusión, puntos de seguimiento, fechas previstas/realizadas, estado, resultados, notas y mensajes | `components/modules/animals/` | ⬜ | |
| 10F.3 | Funciones en cohorte: añadir/retirar animales, ver experimentos vinculados, exportar cohorte, filtrar estadísticas por cohorte | `components/modules/animals/` | ⬜ | |

### 10G — Vínculos, archivo, import y estadísticas

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 10G.1 | Vínculo animal ↔ experimento bidireccional: vincular desde ficha experimento Y desde ficha animal. Al vincular: guardar experimento en ficha animal, fecha de uso, rol y tipo de uso | `pages/experiments/[id].vue` + `components/modules/animals/` | ⬜ | |
| 10G.2 | Confirmación para usos terminales: si uso = "Experimento terminal/eutanasia" o "Toma terminal" → confirmar → estado vital = Eutanasiado | `components/modules/animals/` | ⬜ | No cambiar estado automáticamente para usos no terminales |
| 10G.3 | Cambios manuales de estado vital con motivo: fallecimiento natural, eutanasia experimental, eutanasia sanitaria, malformación, genotipo incorrecto, transferencia, fin de seguimiento, otro | `components/modules/animals/` | ⬜ | |
| 10G.4 | Vista "Archivo de animales": animales eutanasiados, fallecidos, transferidos, archivados. Nunca eliminarlos, mantener vínculos a experimentos | `pages/animals.vue` | ⬜ | |
| 10G.5 | Import Excel/CSV de animales: formatos .xlsx/.xls/.csv, previsualización, correspondencia automática de columnas, corrección manual, detección de errores, validación, creación automática. Botón "Descargar plantilla Excel" | `pages/animals.vue` | ⬜ | |
| 10G.6 | Estadísticas animales: KPI (total vivos, eutanasiados, fallecidos, en experimento, en reproducción, a destetar, a genotipar), gráficos por estado vital/seguimiento/tipo de uso/proyecto/cohorte/línea/genotipo/evolución mensual. Filtros: periodo, proyecto, cohorte, especie, línea, colonia, genotipo, sexo | `pages/animals.vue` | ⬜ | |
| 10G.7 | Export estadísticas animales en Excel, CSV y PDF | `pages/animals.vue` | ⬜ | |
| 10G.8 | Historial cronológico completo por animal: creación, destete, asignación ID, cambio de jaula, genotipo, cambio de estado, vínculo a experimento, cruce, camada, eutanasia, fallecimiento, transferencia, notas, mensajes. Cada evento: fecha, tipo, usuario, comentario | `components/modules/animals/` | ⬜ | |

---

## Fase 11 — Export PDF/Word: Informe científico *(P0)*

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 11.1 | Modal pre-exportación: seleccionar formato (PDF/Word), contenido a incluir (info general, protocolo, resultados, figuras, reactivos, animales, notas, historial, comentarios de equipo), opciones (imágenes alta calidad, tabla de contenidos si documento largo) | `ExpExportModal.vue` (nuevo) | ✅ | 9 secciones en checklist, 2 toggles, loading state, download automático |
| 11.2 | Plantilla científica separada de la UI: portada, resumen, métodos/protocolo, resultados con figuras, reactivos, animales, notas, historial, comentarios, anexos | `backend/app/services/export_service.py` (nuevo, 1082 líneas) | ✅ | Secciones vacías no aparecen. Usa `protocol_snapshot` (OLA1) y `products_used` snapshot |
| 11.3 | Calidad visual PDF: fondo blanco, A4, tipografía Georgia/Arial, márgenes adecuados, saltos de página, números de página en footer | Backend — weasyprint con CSS científico | ✅ | Sin elementos UI. `requirements.txt`: weasyprint==62.3, Pillow==10.4.0 |
| 11.4 | Figuras en export: dentro de sección Resultados, título, leyenda, numeración automática (Figura 1, 2…), sublabels A/B/C/D, imágenes embebidas | Backend — `export_service.py` | ✅ | Imágenes descargadas via httpx como base64 (PDF) o streams (Word) |
| 11.5 | Nombre de archivo: `NotaBene_[TituloExperimento]_[FechaExport].pdf` y `.docx`. Limpiar caracteres especiales automáticamente | Backend | ✅ | Reemplaza espacios por `_`, elimina `/\:*?"<>|` |
| 11.6 | Word editable: títulos Word reales, tablas editables, imágenes integradas, leyendas bajo figuras | Backend — python-docx==1.1.2 | ✅ | Heading 1/2/3 reales, Table Grid style, Caption style bajo figuras |
| 11.7 | Selección de figuras para exportación desde la ficha | `ExpFigurePanel.vue` | ✅ | Checkbox "Incluir en exportación" por figura. `selected_for_export` en el JSON de figuras |

---

## Fase 12 — Protocolos: Mejoras de trazabilidad *(P1)*

| # | Tarea | Archivo(s) | Estado | Notas |
|---|-------|-----------|--------|-------|
| 12.1 | Protocolo con campos adicionales: reactivos recomendados, anticuerpos recomendados, condiciones experimentales, archivos vinculados | `ProtocolModal.vue` + migración 0006 | ✅ | Campos JSONB en DB. Lista de strings con add/remove |
| 12.2 | En ficha de protocolo: "Este protocolo se ha usado en X experimentos" con lista de experimentos vinculados (nombre, fecha, autor, estado) | `ProtocolPreview.vue` + `GET /api/protocols/{id}/experiments` | ✅ | Endpoint nuevo en `backend/app/api/protocols.py`. Lista con enlaces a `/experiments/{id}` |
| 12.3 | Copia estable del protocolo en el experimento: cuando se vincula un protocolo, guardar snapshot inmutable. Si el protocolo fuente se modifica después, NO afectar experimentos ya realizados | `backend/app/api/experiments.py` + campo `protocol_snapshot` JSONB (migración 0006) | ✅ | Al crear experimento con `protocol_id`: snapshot automático. Badge "Snapshot" en UI |
| 12.4 | Filtros avanzados en biblioteca de protocolos: por tipo, proyecto, etiquetas, autor y fecha | `pages/protocols.vue` | ✅ | Panel colapsable con selector proyecto, rango de fechas, búsqueda por etiquetas. Badge "Filtres actifs" |

---

## Resumen de estado actual (26-jun-2026)

| Prioridad (PDF §10) | Fase | Tarea principal | Esfuerzo | Estado |
|---------------------|------|-----------------|----------|--------|
| 🔴 P0 — Base imprescindible | 6 | i18n Español completo | Medio | ✅ |
| 🔴 P0 — Base imprescindible | 7B | Botón "Modificar experimento" + barra de acciones | Bajo | ✅ |
| 🔴 P0 — Base imprescindible | 11 | Export PDF/Word informe científico real | Alto | ✅ |
| 🟡 P1 — Trazabilidad fuerte | 7A | Proyectos estilo Google Drive + drag & drop | Medio | ✅ OLA 3 |
| 🟡 P1 — Trazabilidad fuerte | 7C | Figuras integradas en Resultados | Medio | ✅ |
| 🟡 P1 — Trazabilidad fuerte | 7D | Menciones @nombre/@All en comentarios | Medio | ⬜ OLA 4 |
| 🟡 P1 — Trazabilidad fuerte | 8A | Reactivos vinculados desde inventario con snapshot | Medio | ✅ |
| 🟡 P1 — Trazabilidad fuerte | 8B–8C | Inventario por lotes + pedidos mejorados | Alto | ✅ OLA 3 |
| 🟡 P1 — Trazabilidad fuerte | 8D | Trazabilidad cruzada inventario ↔ experimentos | Medio | ✅ OLA 3 |
| 🟡 P1 — Trazabilidad fuerte | 9 | Alertas separadas + menciones @ | Medio | ⬜ OLA 4 |
| 🟡 P1 — Trazabilidad fuerte | 10A | Estructura navegación animalario | Bajo | ⬜ OLA 5 |
| 🟡 P1 — Trazabilidad fuerte | 10B–10D | Ficha animal completa + destete + notas/mensajes | Alto | ⬜ OLA 5 |
| 🟡 P1 — Trazabilidad fuerte | 10G.5 | Import Excel/CSV animales | Medio | ⬜ OLA 5 |
| 🟡 P1 — Trazabilidad fuerte | 12 | Protocolos: snapshot + reactivos recomendados + uso | Medio | ✅ |
| 🟢 P2 — Animalario avanzado | 10E–10F | Cruces completos + camadas + cohortes + colonias | Alto | ⬜ OLA 5 |
| 🟢 P2 — Animalario avanzado | 10G.6–10G.8 | Estadísticas animales + export + historial completo | Alto | ⬜ OLA 5 |

---

## Orden de implementación recomendado (Fases 7–12)

> Ordenado por **impacto en el usuario × urgencia del producto × esfuerzo**. Cada ola agrupa tareas que se pueden hacer en paralelo sin bloqueos entre sí. Las dependencias técnicas se indican explícitamente.

---

### ✅ Ola 1 — Ganancias rápidas P0 *(completada 26-jun-2026)*

| Orden | Fase | Tarea | Estado |
|-------|------|-------|--------|
| 1 | 7B | Botón "Modificar experimento" + `ExpEditModal.vue` + barra de acciones rápidas | ✅ |
| 2 | 8A | `ExpReagentTable.vue` + `InventoryPickerModal.vue` + snapshot inmutable | ✅ |
| 3 | 12 | Protocolo: snapshot en experimento + reactivos recomendados + "usado en X exp" + filtros avanzados | ✅ |

---

### ✅ Ola 2 — Output científico P0 *(completada 26-jun-2026)*

| Orden | Fase | Tarea | Estado |
|-------|------|-------|--------|
| 4 | 7C | `ExpFigurePanel.vue` overhaul: 4 layouts, sublabels A/B/C/D, numeración, reordenar, checkbox export | ✅ |
| 5 | 11 | `ExpExportModal.vue` + `export_service.py` backend: PDF (weasyprint) + Word (python-docx) científico | ✅ |

---

### ⬜ Ola 3 — Trazabilidad fuerte P1 *(pendiente)*

> Cierra el ciclo de inventario y organización de experimentos. Se puede paralelizar 8B+8C con 7A.

| Orden | Fase | Tarea | Esfuerzo | Razón |
|-------|------|-------|----------|-------|
| 6 | 8B + 8C | Inventario por lotes + pedidos mejorados (estados, flujo recepción, alertas retrasados) | Alto | P1 — Sin lotes, el inventario es una tabla simple sin trazabilidad real. 8C cierra el ciclo pedido→recepción→stock. |
| 7 | 8D | Trazabilidad cruzada inventario ↔ experimentos (historial bidireccional) | Medio | P1 — Depende de 8A (ya hecho). Completa el círculo: desde el reactivo se ven los experimentos donde se usó. |
| 8 | 7A | Proyectos estilo Google Drive + drag & drop + menú contextual móvil | Medio | P1 — Sin estructura de proyectos, la lista de experimentos crece sin orden. El drag & drop reutiliza la lógica de ExpFileTable. |

---

### ⬜ Ola 4 — Colaboración de equipo P1 *(pendiente)*

> Implementar el sistema de menciones **una sola vez** en 7D y reutilizarlo en alertas (9) y animalario (10D). El orden importa.

| Orden | Fase | Tarea | Esfuerzo | Razón |
|-------|------|-------|----------|-------|
| 9 | 7D | Menciones @nombre/@All en comentarios de experimento + estado leído/no leído | Medio | P1 — Núcleo del sistema de menciones compartido. Hecho aquí, se reutiliza directamente en 9.6 y 10D.3 sin duplicar lógica. |
| 10 | 9 | Alertas: separación automáticas/manuales + menciones @ + acciones rápidas inventario | Medio | P1 — Depende de 7D (sistema @ ya listo). Cierra el circuito de notificaciones y conecta inventario con alertas. |

---

### ⬜ Ola 5 — Animalario completo P1/P2 *(pendiente)*

> Módulo de mayor complejidad. Se construye de dentro hacia afuera: estructura → ficha → cruces → estadísticas.

| Orden | Fase | Tarea | Esfuerzo | Razón |
|-------|------|-------|----------|-------|
| 11 | 10A | Estructura de navegación: tarjetas/carpetas clicables (Colonias, Cruces, Camadas, Cohortes…) | Bajo | P1 — Prerrequisito UX para todo lo que sigue. Sin estructura clara, añadir fichas y cruces confunde la interfaz. |
| 12 | 10B–10D | Ficha animal completa + creación progresiva + destete + notas/mensajes con @menciones | Alto | P1 — Núcleo del animalario. Reutiliza el sistema @ de 7D. Sin esto los campos básicos (genotipo, colonia, camada) no existen. |
| 13 | 10G.5 | Import Excel/CSV de animales (plantilla, previsualización, correspondencia columnas) | Medio | P1 — Alta demanda en labs con registros existentes. No depende de 10E–10F: se puede hacer en paralelo con el punto 12. |
| 14 | 10E–10F | Cruces completos + camadas + cohortes + líneas + colonias + generaciones | Alto | P2 — Funcionalidad avanzada de reproducción. Solo iniciar tras 10B estable y probado. |
| 15 | 10G.6–10G.8 | Estadísticas animales (KPIs, gráficos, filtros) + export Excel/CSV/PDF + historial cronológico | Alto | P2 — Cierra el módulo. Requiere todos los datos estructurados de 10B–10F para que las métricas sean significativas. |

---

### Mapa visual de olas

```
✅ OLA 1 (completada)  ▶  7B ─ 8A ─ 12
                           ExpEditModal + ReactivoSnapshot + ProtocoloSnapshot

✅ OLA 2 (completada)  ▶  7C ─ 11
                           FigurePanel4Layouts + ExportPDF/Word

✅ OLA 3 (completa)    ▶  8B+8C ─ 8D ─ 7A
                           Inventario lotes + trazabilidad cruzada + proyectos Drive

✅ OLA 4 (completa)    ▶  7D ─ 9 ─ 8D.3
                           @menciones+All+read/unread · alertas source_type · badges inventario

✅ OLA 5 (completa)    ▶  10A ─ 10B-D ─ 10G.5 ─ 10E-F ─ 10G.6-8
                           Folder cards · ficha animal · AnimalWeanModal · mensajes animales
                           Import CSV wizard · stats+KPIs · cruces compatibilidad
                           camadas+crías · cohortes export · AnimalImportWizard
```

> **Regla de decisión**: si hay capacidad para trabajar en paralelo, combinar siempre tareas de **distinto módulo** de la misma ola (ej. 8B+8C en inventario mientras se hace 7A en experimentos). Nunca empezar una ola siguiente sin tener los prerrequisitos de la anterior estables.
