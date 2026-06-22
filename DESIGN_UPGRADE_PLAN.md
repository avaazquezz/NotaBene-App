# NotaBene — Design Upgrade Plan
> Análisis experto + plan completo de implementación
> Base: screenshots reales 2026-06-22 (desktop 1456px + iPhone XR 414px)

---

## Diagnóstico del estado actual

### Lo que ya funciona bien (no tocar)
- Sistema de colores dark (--bg, --cyan) — identidad sólida
- Circuit grid pattern en `body::before` — identidad visual OK
- Loading screen `#nb-loading` — ya implementada
- Sidebar drawer en móvil — funciona, animación OK
- Sidebar icon-only en tablet (64px) — funciona
- Modales full-screen en móvil — modalUp animation ya existe
- Font-size 16px en inputs móvil — ya en CSS
- Touch targets mínimos — parcialmente implementados
- Toasts + confirms — sistema completo

### Problemas críticos detectados (screenshots)

#### MOBILE — Bloqueantes de "native app feel"
| Problema | Impacto | Archivo |
|----------|---------|---------|
| **No hay bottom navigation** — usuario tiene que abrir drawer para navegar | Crítico | layout nuevo |
| **Tablas con scroll horizontal en móvil** — experiments, animals, inventory, admin | Crítico | todas las páginas |
| **Tabs de Animals se parten en 2 filas** — `Register/Matings/Litters` + `Cohorts/Statistics/Archives` | Alto | animals.vue |
| **Tabs de Alerts se parten en 2 filas** — `All/Automatic/Manual/Mentions/Resolved` | Alto | alerts.vue |
| **KPI cards en desktop de experiments tienen texto "exp."** truncado | Alto | experiments/ |
| **Page header: botones apilados verticalmente** en móvil pero demasiado anchos | Medio | global |

#### DESKTOP — Mejoras de impacto visual
| Problema | Impacto |
|----------|---------|
| Stat cards demasiado planas — sin la línea de color superior activa | Alto |
| Sidebar user card demasiado básica | Medio |
| Topbar center completamente vacío — desperdicio de espacio | Medio |
| Empty states con icon opacity 0.15 — invisibles, sin personalidad | Alto |
| Project cards en experiments muestran "exp." — nombre truncado | Alto |
| Dashboard sin sparklines/tendencias | Medio |
| Settings muestra "Membre" hardcoded en Account information | Bajo |

---

## Estrategia de implementación

### Principio: Mobile-First, Impact-First
Orden de prioridad: (1) Lo que bloquea la sensación de app nativa → (2) Lo más visible → (3) Polish fino

---

## BLOQUE A — Mobile Native Feel (HACER PRIMERO)
> Sin esto, la app en móvil es una web adaptada. Con esto, se siente app nativa.

### A.1 — Bottom Navigation Bar
**Impacto: ⭐⭐⭐⭐⭐ | Esfuerzo: Medio**

Barra fija en la parte inferior en ≤768px con las 5 rutas principales.
Oculta el sidebar drawer; la navegación principal pasa a la barra inferior.

```
┌────────────────────────────────────────────────────────────┐
│                      [Contenido]                            │
│                                                             │
├──────┬──────┬──────┬──────┬──────────────────────────────── │
│  🏠  │  🧪  │  🎒  │  🐾  │  📋  │  ···more               │
│ Home │ Exp  │ Inv  │ Anim │ Prot │                         │
└──────┴──────┴──────┴──────┴──────────────────────────────── │
```

**Implementación:**
- Nuevo componente `components/layout/TheBottomNav.vue`
- Montado en `layouts/default.vue`
- Solo visible en `@media (max-width: 768px)`
- 5 ítems: Dashboard, Experiments, Inventory, Animals, Protocols
- Ítem activo: texto cyan + fondo `var(--cyan-dim)` + dot indicator
- Altura: 60px + safe-area-inset-bottom
- Background: `rgba(6,13,24,0.97)` + `backdrop-filter: blur(20px)`
- Borde superior: `1px solid var(--border2)`
- Badge rojo en Alerts (si hay alertas activas) — mostrar en el ícono
- El sidebar drawer en móvil pasa a ser secundario (sólo para Settings y Team)

**Cambios necesarios:**
- `TheBottomNav.vue` (nuevo)
- `layouts/default.vue` — añadir `<TheBottomNav />`
- `main.css` — `.main { padding-bottom }` en móvil aumentar a `calc(80px + env(safe-area-inset-bottom))`
- `main.css` — `.toast-container { bottom }` ajustar en móvil

---

### A.2 — Tables → Responsive Cards en móvil
**Impacto: ⭐⭐⭐⭐⭐ | Esfuerzo: Alto**

Actualmente las tablas tienen `min-width: 540px` y scroll horizontal. En móvil, cada fila debe convertirse en una card apilada con los datos relevantes.

**Patrón a implementar (`<ResponsiveTable>` o con CSS puro):**

```
DESKTOP: tabla normal
┌─────────┬──────────┬───────────┬─────────┐
│ Nombre  │ Tipo     │ Estado    │ Acciones│
├─────────┼──────────┼───────────┼─────────┤
│ Exp. A  │ PCR      │ ● Activo  │ ✏️ 🗑️   │
└─────────┴──────────┴───────────┴─────────┘

MOBILE: card
┌─────────────────────────────────────────┐
│ Exp. A                    ● Activo      │
│ PCR · Proyecto Alpha                    │
│ Creado 22 Jun                ✏️  🗑️     │
└─────────────────────────────────────────┘
```

**Páginas afectadas:**
| Página | Tabla a convertir |
|--------|-------------------|
| `experiments/index.vue` | Lista de experimentos |
| `inventory.vue` | Stock & Lots, Orders |
| `animals.vue` | Register de animales |
| `protocols.vue` | Ya es grid de cards — revisar |
| `admin/index.vue` | Team health table |
| `admin/teams.vue` | Teams table |
| `admin/users.vue` | Users table |

**Implementación:**
- Usar `@media (max-width: 768px)` + `display: none` en `<table>`
- Añadir contenedor `<div class="mobile-cards">` con `display: none` en desktop y `display: flex flex-col gap-2` en móvil
- Pattern: `v-for` duplicado una vez para desktop y otra para mobile (con `class="desktop-only"` y `class="mobile-only"`)

---

### A.3 — Tabs overflow fix (Animals, Alerts)
**Impacto: ⭐⭐⭐⭐ | Esfuerzo: Bajo**

En móvil, los tabs se parten en múltiples filas. Solución: scroll horizontal sin wrap.

**Animals:** `Register / Matings / Litters / Cohorts / Statistics / Archives`
- Son 6 tabs → en 414px no caben en 1 fila
- Solución A: scroll horizontal sin wrap (ya hay `.sub-nav { overflow-x: auto }` pero `flex-wrap` puede estarlo cancelando)
- Solución B: en móvil, ocultar `Statistics` y `Archives` detrás de un "···" dropdown

**Alerts:** `All / Automatic / Manual / Mentions / Resolved`
- Misma solución: scroll horizontal garantizado + `flex-wrap: nowrap`

**Fix CSS:**
```css
@media (max-width: 768px) {
  .sub-nav { flex-wrap: nowrap !important; overflow-x: auto; }
  .sub-nav-btn { min-width: fit-content; flex-shrink: 0; }
}
```

---

### A.4 — Swipe gesture para sidebar móvil
**Impacto: ⭐⭐⭐ | Esfuerzo: Medio**

Añadir soporte para abrir/cerrar el drawer con swipe horizontal.
- Swipe derecha desde borde izquierdo (dentro de ~40px) → abre sidebar
- Swipe izquierda cuando el sidebar está abierto → cierra
- Usar Touch API nativo (sin librerías externas)
- Implementar en `TheSidebar.vue`

---

## BLOQUE B — Visual Polish Global
> Mejoras que se ven en todas las páginas simultáneamente

### B.1 — Sidebar Desktop Premium
**Impacto: ⭐⭐⭐⭐ | Esfuerzo: Bajo**

El sidebar actual es funcional pero plano. Mejoras:

```
ANTES:
[AV] Adrián Vázquez
     Student
[icon] Dashboard    ← active: fondo cyan-dim
[icon] Experiments

DESPUÉS:
┌─────────────────────────────────────────┐
│  ┌──────────────────────────────┐       │
│  │ AV  Adrián Vázquez    Student│ ← card│
│  │     Team: TEST               │       │
│  └──────────────────────────────┘       │
│                                         │
│ ▌ Dashboard         ← active: left bar  │
│   Experiments                           │
│   Inventory                             │
```

**Mejoras concretas:**
- User card: añadir el nombre del team debajo del rol
- Active item: el `::before` left-bar ya existe — hacerlo más ancho (4px) y con glow
- Hover: añadir un shimmer/glow sutil `box-shadow: inset 0 0 0 1px var(--cyan-soft)`
- Nav icons: en activo, usar `stroke: var(--cyan)` explícitamente (ya funciona via `color`)
- Footer mobile: añadir logout button directamente en el sidebar drawer (mejor UX)

---

### B.2 — Topbar con Breadcrumb (desktop)
**Impacto: ⭐⭐⭐ | Esfuerzo: Bajo**

El topbar center está completamente vacío en desktop. Aprovechar ese espacio.

```
DESKTOP:
[NB NotaBene]  [Dashboard]                    [● Adrián] [Logout]
               [Experiments › ProjectAlpha › ExperimentName]
```

**Implementación:**
- Breadcrumb computed en `TheTopbar.vue` basado en `useRoute().path`
- Mapa: `/` → `Dashboard`, `/experiments` → `Experiments`, `/experiments/[id]` → `Experiments › {title}`
- Estilo: `font-size: 13px`, `color: var(--text2)`, separador `›` con `color: var(--muted)`
- Ocultar en móvil (ya tiene el logo centrado)

---

### B.3 — Stat Cards Enhancement
**Impacto: ⭐⭐⭐⭐ | Esfuerzo: Bajo**

Las stat cards ya tienen `.stat-card::before { height: 2px }` pero `opacity: 0.4` — apenas visible.

**Mejoras:**
- Aumentar `opacity: 0.4` → `opacity: 0.8` en el gradiente superior
- Añadir `background:` en `::before` con el color de la variante (blue/green/orange/red)
- Micro-animación: al hover, el número hace `transform: scale(1.05)` con transition
- Añadir `subtitle` con tendencia: "▲ 12% esta semana" en verde, "▼ 3%" en rojo
- El icon container: añadir `box-shadow: 0 4px 16px {color}40`

**CSS adicional en main.css:**
```css
.stat-card.blue::before  { background: linear-gradient(90deg, var(--blue), transparent); }
.stat-card.green::before { background: linear-gradient(90deg, var(--green), transparent); }
.stat-card.orange::before { background: linear-gradient(90deg, var(--orange), transparent); }
.stat-card.red::before   { background: linear-gradient(90deg, var(--red), transparent); }
.stat-card:hover .stat-value { transform: scale(1.04); }
.stat-value { transition: transform var(--t-spring); }
```

---

### B.4 — Empty States Redesign
**Impacto: ⭐⭐⭐ | Esfuerzo: Medio**

Los empty states actuales tienen `opacity: 0.15` en el SVG — prácticamente invisibles.

**Nuevo diseño:**
```
              ╔═══════════════════════╗
              ║   [icono coloreado]   ║  ← 64px, opacity 1, con color suave
              ║                       ║
              ║  No experiments yet   ║  ← título
              ║  Create your first    ║  ← subtítulo
              ║  experiment to start  ║
              ║                       ║
              ║  [+ New experiment]   ║  ← CTA button directo
              ╚═══════════════════════╝
```

**Cambios en `.empty`:**
- `.empty svg { opacity: 0.12 → 0.35, color: var(--cyan) }`
- Añadir CTA button (slot o prop en cada empty state)
- Fondo sutil en el empty container: `background: rgba(0,212,255,0.02); border: 1px dashed var(--border2);`
- Border-radius: `var(--radius-xl)`

---

### B.5 — Page Transitions
**Impacto: ⭐⭐⭐ | Esfuerzo: Bajo**

Añadir transiciones suaves entre páginas con `<NuxtPage :transition>`.

**En `layouts/default.vue`:**
```vue
<NuxtPage :transition="{ name: 'page', mode: 'out-in' }" />
```

**CSS en main.css:**
```css
.page-enter-active { animation: pageIn 0.18s ease; }
.page-leave-active { animation: pageOut 0.12s ease; }
@keyframes pageIn  { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: translateY(0); } }
@keyframes pageOut { from { opacity: 1; } to { opacity: 0; } }
```

---

## BLOQUE C — Mejoras por Página

### C.1 — Dashboard
**Impacto: ⭐⭐⭐⭐ | Esfuerzo: Medio**

**Desktop:**
- Stat cards: 4 en fila (`repeat(4, 1fr)` en desktop, 2x2 en tablet, 1 en móvil)
- "Recent experiments" section: mostrar como lista de cards mini (no solo texto)
  - Cada experimento: título, tipo (badge), estado (badge coloreado), fecha
- "Active alerts" section: mostrar las alertas con el nivel de color (warning=orange, critical=red)
- Añadir una sección "Quick actions" con 3 botones: `+ New experiment`, `+ Add product`, `+ New protocol`

**Mobile:**
- KPI cards: grid 2x2 (ya funciona, pero mejorar la padding interna)
- Bottom spacing correcto con la bottom nav

### C.2 — Experiments (index)
**Impacto: ⭐⭐⭐⭐ | Esfuerzo: Medio**

**Project cards (actualmente muestran "exp." truncado):**
- Las cards de proyecto muestran el nombre truncado a 3-4 chars
- Fix: usar `text-overflow: ellipsis` con `min-width: 0` en el contenedor
- Añadir el conteo de experimentos en la card: `3 experiments`
- Hover effect: borde cyan, ligera elevación

**Lista de experimentos:**
- Desktop: tabla con columnas (Title, Type, Projects, Status, Progress, Created)
- Mobile: cada experimento como card con info clave (título, estado, progreso)
- Añadir columna de progreso visual (barra de progreso pequeña)

**Toolbar mobile:**
- Search + filter en línea: search ocupa todo el ancho
- "All statuses" dropdown debajo del search
- "+ New experiment" button: full-width y prominente

### C.3 — Inventory
**Impacto: ⭐⭐⭐ | Esfuerzo: Medio**

**Tabs:** `Stock & Lots | Orders | Alerts` — bien pero los filtros debajo son dobles selects en la misma fila que en móvil se rompen
- Mobile: filtros se apilan verticalmente pero con label visible

**Stock & Lots mobile:**
- Cada producto como card:
  ```
  ┌────────────────────────────────────────┐
  │ [icon] Antibody IgG      In stock ●   │
  │ Lot: LOT-2024-01 · Exp: 2025-03       │
  │ Qty: 45 mL                    [···]   │
  └────────────────────────────────────────┘
  ```

### C.4 — Animals
**Impacto: ⭐⭐⭐ | Esfuerzo: Alto**

**Tab overflow FIX (crítico en móvil):**
- 6 tabs no caben en 414px — hacer scroll horizontal sin wrap

**Register table mobile:**
- Cada animal como card:
  ```
  ┌────────────────────────────────────────┐
  │ 🐭 M-2024-001            ● Vivant     │
  │ C57BL/6J · Cage 12 · ♂               │
  │ Born: 2024-01-15           [···]      │
  └────────────────────────────────────────┘
  ```

**Stats page:**
- En móvil, los charts deben ser scrollables horizontalmente si no caben
- KPI stats: grid 2x2 en móvil

### C.5 — Protocols
**Impacto: ⭐⭐ | Esfuerzo: Bajo**

- La página ya usa cards (no tablas) — bien
- En móvil, las cards ya se ven bien
- Mejoras: card hover con cyan border glow
- Search bar: en móvil ocupar 100% del ancho
- Los botones Import + New protocol: en móvil, ambos full-width apilados

### C.6 — Team
**Impacto: ⭐⭐⭐ | Esfuerzo: Bajo**

**Desktop:**
- El Invite Code box podría ser más prominente — tarjeta propia con instrucciones de uso
- Member cards: añadir avatar con colores distintos por rol
- "Danger zone" section: separar visualmente más (borde rojo)

**Mobile:**
- Ya se ve bien en las screenshots
- Mejora: Invite code box full-width
- Member cards: mantener el diseño actual (funciona bien)

### C.7 — Alerts
**Impacto: ⭐⭐⭐ | Esfuerzo: Bajo**

**Tab overflow FIX (crítico):**
- `All / Automatic / Manual / Mentions / Resolved` — en móvil 2 filas
- Fix: scroll horizontal + nowrap

**Alert cards mobile:**
- Ya se muestran como cards (bien)
- Mejora: el indicador de nivel (critical/warning/info) más prominente en móvil

### C.8 — Settings
**Impacto: ⭐⭐ | Esfuerzo: Bajo**

**Desktop:**
- "Membre" en Account information → ya es string i18n, debe estar traducido
- Language selector: el diseño es bueno, mantener
- Profile card: añadir avatar colorido más grande

**Mobile:**
- La card de profile + formulario ya se ve bien
- El Language selector + Account info se ocultan abajo del scroll — considerar ponerlos más arriba o hacer un layout de 2 cols en desktop

### C.9 — Auth Page
**Impacto: ⭐⭐⭐ | Esfuerzo: Bajo**

Comparar con old_version y mejorar:
- Card border: `border-color: var(--border3)` → añadir un glow sutil en el borde
- Logo: ya tiene el SVG circular del NB — bien
- Tabs: Login/Crear cuenta — bien
- Input focus: ya tiene cyan glow
- Botón submit: gradient — ya está
- Añadir: texto de bienvenida pequeño debajo del logo: "Lab Notebook for Research Teams"
- Background: el radial-gradient ya existe — considerar añadir una partícula o motivo visual sutil

---

## BLOQUE D — Componentes UI Específicos

### D.1 — AppModal en móvil
**Estado actual:** `border-radius: var(--radius-2xl) var(--radius-2xl) 0 0` — bien
**Mejora:** Añadir una "handle bar" en la parte superior del modal móvil (como iOS sheets)
```css
.modal::before {
  content: '';
  position: absolute; top: 10px; left: 50%;
  transform: translateX(-50%);
  width: 36px; height: 4px;
  background: var(--border2); border-radius: 2px;
}
```

### D.2 — Mejorar el Avatar
**Actualmente:** Gradiente azul fijo para todos
**Mejora:** Generar color de avatar basado en el nombre del usuario (hash → hue HSL)
```js
function avatarColor(name) {
  const hue = name.split('').reduce((a, c) => a + c.charCodeAt(0), 0) % 360
  return `hsl(${hue}, 70%, 35%)`
}
```

### D.3 — Skeleton Loaders por página
**Actualmente:** Solo existe `.skeleton` class básica en CSS
**Mejora:** Crear skeletons específicos para cada tipo de contenido
- Skeleton de tabla: filas con ancho variable
- Skeleton de cards: placeholder rectangular con shimmer
- Skeleton de stat card: icon + valor + label

### D.4 — Topbar User Dropdown (futuro)
**Actualmente:** El avatar es solo decorativo + el nombre está al lado
**Mejora (opcional):** Hacer el avatar clickeable → dropdown con:
- Nombre + rol
- Link a Settings
- Logout
Esto quitaría el botón logout visible en la topbar (más limpio)

---

## BLOQUE E — Detalles de Typography y Spacing

### E.1 — Títulos de página inconsistentes
Las screenshots muestran:
- Dashboard: "Hello, Adrián" — blanco, 24px ✅
- Experiments: "Projects" — **cyan** — inconsistente con el resto
- Inventory: "Inventory" — blanco ✅
- Animals: "Animals" — blanco ✅

**Fix:** Todos los `.page-title` deben ser `color: var(--white)` — los que usan cyan son inconsistentes.

### E.2 — Spacing Mobile
En mobile, el `padding: 16px` del `.main` es correcto.
Pero en los subtítulos de página (`Register, matings, litters and cohorts`) el texto usa mucho espacio.
- `.page-subtitle`: en móvil `font-size: 12px` para ganar espacio vertical.

### E.3 — Mejorar el Sub-Nav (tabs)
El `.sub-nav-btn` active actual: solo tiene el border-bottom cyan.
**Mejora:** Añadir un fondo sutil en el botón activo:
```css
.sub-nav-btn.active {
  color: var(--cyan);
  border-bottom-color: var(--cyan);
  font-weight: 600;
  background: var(--cyan-soft); /* añadir */
}
```

---

## Plan de implementación ordenado por impacto

### Sprint 1 — Responsive crítico (estimado: 1 sesión)
| Tarea | Archivo | Prioridad |
|-------|---------|-----------|
| A.1 Bottom Navigation | `TheBottomNav.vue` (nuevo) + `default.vue` | 🔴 Crítico |
| A.3 Fix tab overflow (Animals + Alerts) | `animals.vue`, `alerts.vue`, `main.css` | 🔴 Crítico |
| B.5 Page transitions | `layouts/default.vue`, `main.css` | 🟡 Alto |
| E.3 Sub-nav active background | `main.css` | 🟢 Fácil |
| E.1 Page titles consistency | `experiments/index.vue` + otras | 🟢 Fácil |

### Sprint 2 — Tables responsivas (estimado: 1-2 sesiones)
| Tarea | Archivo | Prioridad |
|-------|---------|-----------|
| A.2 Experiments list → cards mobile | `experiments/index.vue` | 🔴 Crítico |
| A.2 Inventory → cards mobile | `inventory.vue` | 🔴 Crítico |
| A.2 Animals register → cards mobile | `animals.vue` | 🔴 Crítico |
| A.2 Admin tables → cards mobile | `admin/index.vue`, `admin/users.vue` | 🟡 Alto |

### Sprint 3 — Visual polish global (estimado: 1 sesión)
| Tarea | Archivo | Prioridad |
|-------|---------|-----------|
| B.3 Stat cards enhancement | `main.css`, dashboard | 🟡 Alto |
| B.4 Empty states redesign | `main.css` + páginas | 🟡 Alto |
| B.1 Sidebar premium | `main.css`, `TheSidebar.vue` | 🟡 Alto |
| B.2 Topbar breadcrumb | `TheTopbar.vue` | 🟡 Alto |
| D.1 Modal handle bar | `main.css` | 🟢 Fácil |
| D.2 Avatar color por nombre | stores/auth.ts + componentes | 🟢 Fácil |

### Sprint 4 — Páginas específicas (estimado: 1-2 sesiones)
| Tarea | Archivo | Prioridad |
|-------|---------|-----------|
| C.1 Dashboard quick actions + experiment cards | `pages/index.vue` | 🟡 Alto |
| C.2 Experiments project cards fix | `experiments/index.vue` | 🟡 Alto |
| C.4 Animals stats mobile | `animals.vue`, `AnimalStatsView.vue` | 🟡 Alto |
| C.6 Team invite code box | `pages/team.vue` | 🟢 Medio |
| C.9 Auth page polish | `pages/auth.vue` | 🟢 Medio |

### Sprint 5 — Nice-to-have (estimado: 1 sesión)
| Tarea | Prioridad |
|-------|-----------|
| A.4 Swipe gesture sidebar | 🟢 Medio |
| D.3 Skeleton loaders específicos | 🟢 Medio |
| D.4 Topbar user dropdown | 🟢 Bajo |
| Dashboard sparklines | 🟢 Bajo |

---

## Referencia visual — Qué debe sentirse en cada dispositivo

### Mobile (≤768px) — Como Linear Mobile / Vercel Dashboard app
- Bottom nav fija con 5 ítems
- Contenido ocupa 100% del ancho sin scroll horizontal
- Modales suben desde abajo (sheet iOS)
- Cards con info clave visible sin expandir
- Touch targets mínimo 44px
- Animaciones suaves (150-250ms)
- Sin elementos duplicados o redundantes

### Tablet (769–1023px) — Como Notion tablet
- Sidebar icon-only (64px) — ya implementado
- Contenido a pantalla completa
- Tablas muestran columnas principales
- Modales centrados (no full-screen)

### Desktop (≥1024px) — Como Linear / Vercel Dashboard
- Sidebar completo 234px con user info
- Topbar con breadcrumb en el centro
- Stat cards en fila horizontal
- Tablas con todas las columnas
- Hover effects y micro-animaciones
- Espaciado generoso (padding: 28px 32px)
