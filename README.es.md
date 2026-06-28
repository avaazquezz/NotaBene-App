<p align="center">
  <img src="https://img.shields.io/badge/Nuxt_3-00DC82?style=for-the-badge&logo=nuxt.js&logoColor=white" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/PostgreSQL_16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" />
  <img src="https://img.shields.io/badge/Redis_7-DC382D?style=for-the-badge&logo=redis&logoColor=white" />
  <img src="https://img.shields.io/badge/MinIO-C72E49?style=for-the-badge&logo=minio&logoColor=white" />
  <img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white" />
  <img src="https://img.shields.io/badge/Traefik_v2-24A1C1?style=for-the-badge&logo=traefikproxy&logoColor=white" />
</p>

<h1 align="center">NotaBene — Cuaderno de Laboratorio Digital</h1>

<p align="center">
  <strong>Una plataforma autoalojada y respetuosa con la privacidad para equipos de investigación científica.</strong><br/>
  Gestiona experimentos, inventario, protocolos y animales de laboratorio — en tiempo real, en tu propia infraestructura.
</p>

<p align="center">
  <a href="README.md">English</a> &nbsp;|&nbsp;
  <a href="README.fr.md">Français</a> &nbsp;|&nbsp;
  <a href="README.es.md">Español</a>
</p>

---

## ¿Qué es NotaBene?

Los laboratorios de investigación generan cantidades enormes de datos — registros de experimentos, existencias de reactivos, ficheros de animales, versiones de protocolos, observaciones del equipo. Hoy en día, gran parte de esta información vive en cuadernos de papel, hojas de cálculo dispersas o servicios cloud de consumo que nunca fueron diseñados para el rigor científico ni para la protección de datos.

**NotaBene** está construido para cambiar eso. Es un cuaderno de laboratorio digital diseñado específicamente para equipos de investigación universitarios e institucionales, dando a los científicos un único lugar estructurado para registrar todo lo que sucede en el laboratorio — desde la primera hipótesis hasta el resultado final — manteniendo todos los datos en una infraestructura que poseen y controlan.

### ¿Para quién está diseñado?

NotaBene está pensado para **equipos de investigación en laboratorio húmedo** de universidades e institutos de investigación, especialmente aquellos que operan bajo las regulaciones europeas de protección de datos (RGPD). Fue concebido originalmente en la Universidad de Lieja (Bélgica) y moldeado en torno a las realidades cotidianas de la investigación biomédica y de ciencias de la vida.

### Principios fundamentales

- **Soberanía de los datos** — Cada byte reside en tu propio servidor. Sin cloud de terceros, sin suscripción SaaS, sin datos que salgan de tu institución.
- **Cumplimiento del RGPD por diseño** — La arquitectura autoalojada elimina la necesidad de acuerdos de tratamiento de datos con proveedores externos.
- **Colaboración en tiempo real** — Varios investigadores pueden trabajar simultáneamente en el mismo experimento, con los cambios apareciendo en directo en todos los clientes conectados.
- **Rigor científico** — Las instantáneas inmutables de protocolos, las trazas de auditoría completas y la entrada de datos estructurada imponen buenas prácticas de documentación.
- **Control de acceso centrado en el equipo** — Los permisos se conceden a nivel de módulo por miembro del equipo, de modo que cada persona ve solo lo que necesita.

---

## Funcionalidades

### Experimentos

El experimento es la unidad central de NotaBene. Cada experimento sigue un ciclo de vida estructurado con seguimiento de estado (`borrador → activo → completado → archivado`) y puede agruparse bajo proyectos.

- Gestión completa del ciclo de vida con título, tipo, objetivo y estado
- Pasos de protocolo con casillas de verificación colaborativas en tiempo real — cualquier miembro del equipo puede marcar un paso y todos lo ven instantáneamente
- Notas colaborativas en tres categorías: **observación**, **resultado** e **incidente** — con entrada de voz a texto via la API Web Speech
- Archivos adjuntos para PDFs, imágenes y datos brutos — almacenados en MinIO con validación de tipo y un límite de 50 MB
- Importación de protocolos en PDF con extracción automática de campos
- Seguimiento de anticuerpos y reactivos por experimento
- Gestión de figuras para imágenes de microscopía y gráficos de datos
- Organización por etiquetas y búsqueda de texto completo
- Protocolos vinculados con instantáneas inmutables en el momento de la vinculación
- Exportación a PDF, Word y Excel

### Gestión de inventario

- Reactivos y consumibles rastreados con número de lote, proveedor, referencia y condiciones de almacenamiento
- Alertas automáticas de stock bajo cuando la cantidad cae por debajo o igual al umbral configurado
- Alertas de vencimiento próximo para artículos que expiran en 14 días
- Flujo de pedidos: `pendiente → pedido → recibido` — recibir un pedido actualiza automáticamente las cantidades de inventario correspondientes
- Seguimiento de lotes por producto

### Animalario

- Fichas de animales de laboratorio: especie, genotipo, identificador de jaula, sexo, fecha de nacimiento y de entrada
- Ciclo de vida de estado: `vivo`, `eutanasiado`, `muerte natural`, `transferido`
- Alertas automáticas para animales en destete durante más de 21 días
- Vínculos directos desde las fichas de animales a los experimentos en los que participan

### Biblioteca de protocolos

- Biblioteca centralizada de protocolos reutilizables con categorías y etiquetas
- Archivar y duplicar protocolos sin perder historial
- Vincular protocolos a experimentos — se guarda una instantánea del protocolo en el momento de la vinculación
- Importación y exportación JSON para compartir entre equipos
- Contador de uso por protocolo

### Colaboración de equipo

- Crear un equipo e invitar miembros mediante un código de invitación único de 6 caracteres
- Permisos por módulo por miembro: experimentos, inventario, animales, protocolos y alertas pueden otorgarse o restringirse de forma independiente
- Actualizaciones en tiempo real: cualquier cambio realizado por un usuario se propaga instantáneamente a todos los miembros conectados del equipo via WebSocket
- Navegar y consultar los cuadernos de experimentos de los miembros del equipo

### Alertas

- Alertas generadas automáticamente por trabajos en segundo plano: stock bajo, artículos vencidos, pedidos pendientes, destetes de animales retrasados
- Alertas manuales con tres niveles de gravedad: `info`, `advertencia`, `crítico`
- Filtrado por categoría y flujo de resolución
- Contador de badge en tiempo real en la barra de navegación, actualizado sin recargar la página
- Deduplicación de alertas mediante clave única (`team_id + categoría + source_entity_id`)

### Panel de control

- Cuatro indicadores clave: experimentos activos, artículos con stock bajo, animales vivos, alertas pendientes
- Gráfico de distribución de experimentos por estado
- Línea de tiempo de actividad de los últimos 30 días
- Tabla de experimentos recientes con enlaces directos

### Administración

- Gestión de usuarios y equipos a nivel de plataforma
- Anuncios del sistema visibles para todos los usuarios
- Registro de auditoría completo de las acciones administrativas
- Panel de salud del sistema (conectividad de base de datos, Redis, MinIO)
- Comando de inicialización para crear la primera cuenta de administrador

---

## Arquitectura

```
                         INTERNET
                             │
                      ┌──────▼──────┐
                      │   Traefik   │  Proxy inverso + terminación TLS
                      │   v2.11     │  HTTPS automático (Let's Encrypt)
                      └──────┬──────┘
                             │
               ┌─────────────┼─────────────┐
               │             │             │
        ┌──────▼──────┐ ┌────▼─────┐ ┌────▼──────┐
        │  Frontend   │ │ Backend  │ │   MinIO   │
        │  Nuxt 3     │ │ FastAPI  │ │  Consola  │
        │  SSR :3000  │ │  :8000   │ │   :9001   │
        └─────────────┘ └────┬─────┘ └───────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
       ┌──────▼──────┐ ┌─────▼─────┐ ┌────▼──────┐
       │ PostgreSQL  │ │   Redis   │ │   MinIO   │
       │     16      │ │     7     │ │ Almacén.  │
       │   :5432     │ │   :6379   │ │   :9000   │
       └─────────────┘ └───────────┘ └───────────┘
          Base de        Pub/Sub +    Almacenamiento
          datos          broker WS    de archivos
```

**Aislamiento de red en producción:** Traefik, el frontend y el backend están en la red `web` orientada al público. La base de datos, Redis y MinIO están exclusivamente en una red `internal` — nunca son accesibles directamente desde internet.

---

## Stack tecnológico

| Capa | Tecnología | Propósito |
|---|---|---|
| Framework frontend | Nuxt 3 (Vue 3, SSR) | Renderizado en servidor, enrutamiento basado en archivos |
| Gestión de estado | Pinia | Un store por módulo, reactivo entre componentes |
| Framework backend | FastAPI 0.115 | Python asíncrono, docs OpenAPI autogeneradas |
| ORM | SQLAlchemy 2.0 (async) | Acceso a base de datos tipado con asyncpg |
| Base de datos | PostgreSQL 16 | Integridad relacional, JSONB, claves UUID |
| Tiempo real | WebSocket + Redis pub/sub | Difusión multi-servidor, colaboración en vivo |
| Almacenamiento de archivos | MinIO | Compatible con S3, totalmente autoalojado |
| Autenticación | JWT (HS256) + bcrypt | Tokens de acceso cortos, refresh tokens rotativos |
| Trabajos en segundo plano | APScheduler | Motor de alertas cada 6 horas |
| Migraciones | Alembic | Evolución del esquema versionada |
| Proxy inverso | Traefik v2.11 | TLS automático, descubrimiento de servicios Docker |
| Contenedorización | Docker + Docker Compose | Despliegue con un solo comando |
| Internacionalización | @nuxtjs/i18n | Francés, Inglés, Español (1 204 claves por idioma) |
| Logging | structlog | Logs JSON estructurados en producción |
| Seguimiento de errores | Sentry SDK (opcional) | Monitorización de excepciones |

---

## Frontend

El frontend es una aplicación **Nuxt 3** que utiliza renderizado en servidor (SSR) con Vue 3 Composition API en todo el proyecto. Se comunica con el backend exclusivamente a través de un composable `$api` tipado que inyecta el token JWT de acceso y gestiona el refresco automático del token ante respuestas 401.

### Estructura de directorios

```
frontend/
├── pages/                     # Enrutamiento basado en archivos (convención Nuxt)
│   ├── index.vue              # Panel de control
│   ├── auth.vue               # Inicio de sesión / registro
│   ├── experiments/
│   │   ├── index.vue          # Lista de experimentos
│   │   └── [id].vue           # Detalle de experimento (vista colaborativa)
│   ├── inventory.vue
│   ├── animals.vue
│   ├── protocols.vue
│   ├── alerts.vue
│   ├── team.vue
│   ├── settings.vue
│   └── admin/                 # Páginas exclusivas para administradores
├── components/
│   ├── ui/                    # Primitivas genéricas reutilizables
│   ├── layout/                # AppHeader, AppSidebar, shells de maquetación
│   └── modules/               # Componentes específicos por funcionalidad
│       ├── experiments/       # Tarjetas de notas, lista de pasos, panel de archivos
│       ├── inventory/         # Tarjetas de reactivos, formularios de pedidos
│       ├── animals/           # Tabla de animales, badges de estado, vista animalario
│       ├── protocols/         # Lista de protocolos, editor de pasos, import/export
│       ├── alerts/            # Lista de alertas, badges de gravedad, modal de resolución
│       └── team/              # Lista de miembros, editor de permisos, flujo de invitación
├── stores/                    # Stores Pinia — uno por dominio
│   ├── auth.ts                # Sesión, usuario, lógica de refresco de tokens
│   ├── experiments.ts
│   ├── inventory.ts
│   ├── animals.ts
│   ├── protocols.ts
│   ├── alerts.ts
│   ├── team.ts
│   ├── dashboard.ts
│   └── admin.ts
├── composables/
│   ├── useAuth.ts             # Estado de auth, helpers de login/logout
│   ├── useWebSocket.ts        # Cliente WebSocket a nivel de experimento
│   ├── useWsBase.ts           # Ciclo de vida de conexión WS compartido
│   ├── useToast.ts            # Sistema global de notificaciones
│   ├── useConfirm.ts          # Composable de diálogo de confirmación
│   └── useI18nDate.ts         # Formateo de fechas según la locale
├── locales/
│   ├── en.json                # 1 204 claves de traducción
│   ├── fr.json
│   └── es.json
├── types/
│   └── index.ts               # Definiciones de interfaces TypeScript (560 líneas)
└── nuxt.config.ts
```

### Gestión de estado

Cada módulo de la aplicación tiene un store Pinia dedicado. Los stores son responsables de todas las llamadas a la API, las mutaciones de estado locales y el caché. Los componentes nunca llaman a la API directamente — despachan acciones al store apropiado, lo que centraliza la superficie de la API y facilita las pruebas.

El store `auth` gestiona el ciclo de vida de los tokens: almacena el token de acceso en memoria (nunca en `localStorage`) y el refresh token en `localStorage` bajo la clave `nb_rt`. Ante cualquier respuesta 401 de la API, la instancia `$api` llama automáticamente al endpoint de refresco, rota la pareja de tokens y reintenta la solicitud original de forma transparente.

### Colaboración en tiempo real

Las conexiones WebSocket se establecen por experimento cuando un usuario abre la vista de detalle (`/experiments/[id]`). El composable `useWebSocket` gestiona el ciclo de vida de la conexión, la lógica de reconexión y el despacho de mensajes. Los eventos entrantes (nota añadida, paso marcado, archivo subido) se enrutan al store Pinia correspondiente para actualizar el estado local sin recargar la página.

### Internacionalización

La aplicación soporta **francés**, **inglés** y **español** con 1 204 claves de traducción por idioma. La locale por defecto es el francés (`fr`). La preferencia de idioma se persiste por cuenta de usuario y se aplica tras la hidratación para evitar discrepancias SSR/cliente. Las rutas URL no llevan prefijo de código de locale (`strategy: 'no_prefix'`), por lo que la experiencia es fluida independientemente del idioma.

---

## Backend

El backend es una aplicación **FastAPI** que se ejecuta sobre Uvicorn (ASGI). Toda la E/S de base de datos es completamente asíncrona mediante SQLAlchemy 2.0 con el driver `asyncpg`, lo que permite al servidor gestionar muchas conexiones concurrentes sin hilos.

### Estructura de directorios

```
backend/
├── app/
│   ├── main.py                # Fábrica FastAPI, registro de routers, hooks lifespan
│   ├── api/                   # Manejadores de rutas HTTP
│   │   ├── auth.py            # /api/auth — login, registro, refresh, logout
│   │   ├── teams.py           # /api/teams — CRUD equipos, miembros, códigos de invitación
│   │   ├── experiments.py     # /api/experiments — ciclo de vida completo
│   │   ├── projects.py        # /api/projects — agrupación de experimentos
│   │   ├── inventory.py       # /api/inventory — reactivos, lotes, pedidos
│   │   ├── animals.py         # /api/animals — animalario y fichas de animales
│   │   ├── protocols.py       # /api/protocols — biblioteca de protocolos
│   │   ├── alerts.py          # /api/alerts — gestión de alertas
│   │   ├── dashboard.py       # /api/dashboard — agregaciones KPI
│   │   ├── files.py           # /api/files — subida, descarga, eliminación
│   │   ├── admin.py           # /api/admin — gestión usuarios/equipos, auditoría, sistema
│   │   └── ws.py              # /api/ws/experiments/{id} — endpoint WebSocket
│   ├── models/                # Definiciones de modelos ORM SQLAlchemy
│   ├── schemas/               # Esquemas Pydantic de validación request/response
│   ├── services/              # Lógica de negocio (clases de servicio sin estado)
│   │   ├── minio_service.py   # Subida, descarga, generación de URLs presignadas
│   │   ├── ws_manager.py      # Registro de conexiones WS + bridge Redis pub/sub
│   │   ├── alert_engine.py    # Tarea APScheduler — se ejecuta cada 6 horas
│   │   ├── export_service.py  # PDF (WeasyPrint), Word (python-docx), Excel
│   │   ├── bootstrap.py       # Creación de la cuenta administrador inicial
│   │   └── cache_service.py   # Helpers Redis get/set/delete
│   ├── repositories/          # Capa de acceso a datos
│   └── core/
│       ├── config.py          # Pydantic Settings — todas las variables de entorno tipadas
│       ├── database.py        # Motor async, fábrica de sesiones, dependencia
│       ├── security.py        # Creación/verificación JWT, hashing bcrypt
│       ├── deps.py            # Inyección de dependencias FastAPI
│       └── exceptions.py      # Clases de excepciones HTTP personalizadas
├── alembic/                   # Scripts de migración de base de datos
├── tests/                     # Suite de tests pytest + pytest-asyncio
└── requirements.txt
```

### Arquitectura en capas

El backend sigue un patrón en capas estricto:

```
Solicitud HTTP
    │
    ▼
Capa API (app/api/)              — Manejadores de rutas, parsing, formateo de respuestas
    │
    ▼
Capa Service (app/services/)     — Lógica de negocio, preocupaciones transversales
    │
    ▼
Capa Repository (app/repos/)     — Todas las consultas BDD, abstraídas en métodos tipados
    │
    ▼
SQLAlchemy + asyncpg
    │
    ▼
PostgreSQL 16
```

### Flujo de autenticación

1. **Registro / Inicio de sesión** — El cliente envía credenciales en POST a `/api/auth/login`. La contraseña se verifica contra el hash bcrypt. Si es correcta, el servidor genera una pareja de tokens: un token de acceso de 60 minutos (JWT HS256) y un refresh token de 7 días, ambos con un `jti` único. El refresh token se persiste en la tabla `refresh_tokens`.

2. **Solicitudes autenticadas** — El cliente envía el token de acceso en la cabecera `Authorization: Bearer`. La dependencia `get_current_user` (inyectada en cada ruta protegida) decodifica y verifica la firma y la caducidad del token.

3. **Rotación de tokens** — Cuando el token de acceso caduca, el cliente envía el refresh token en POST a `/api/auth/refresh`. El servidor valida la firma, comprueba la tabla `refresh_tokens` (asegurándose de que no ha sido revocado) y devuelve una nueva pareja de tokens. Los refresh tokens caducados para ese usuario se eliminan en cada llamada de refresco.

4. **Autenticación WebSocket** — El endpoint WS `/api/ws/experiments/{id}` acepta el token de acceso como parámetro de consulta (`?token=...`). El servidor lo decodifica y verifica antes de actualizar la conexión.

### Arquitectura en tiempo real

El servicio `WebSocketManager` mantiene un registro en memoria de las conexiones activas indexadas por ID de experimento. Cuando un usuario realiza un cambio (añade una nota, marca un paso, sube un archivo), el manejador de ruta publica un mensaje JSON en un canal Redis (`experiment:{id}`). El `WebSocketManager` se suscribe a este canal y difunde el mensaje a todos los clientes conectados para ese experimento.

### Motor de alertas

El `AlertEngine` es una tarea APScheduler que se ejecuta cada 6 horas. Analiza todos los equipos y genera alertas para:

- Artículos de inventario donde `cantidad ≤ umbral_alerta`
- Artículos que vencen en los próximos 14 días
- Pedidos que llevan más de 7 días en estado `pendiente`
- Animales en destete durante más de 21 días

Cada alerta tiene una `alert_key` única compuesta por `team_id + categoría + source_entity_id`, lo que evita la creación de alertas duplicadas en ejecuciones sucesivas.

---

## Base de datos

PostgreSQL 16 con claves primarias UUID (`gen_random_uuid()`), columnas JSONB para datos estructurados flexibles y columnas `ARRAY` para etiquetas. Todas las migraciones son gestionadas por Alembic.

| Tabla | Descripción |
|---|---|
| `users` | Cuentas de usuario: email, nombre, rol (`user` / `admin`), laboratorio, preferencia de idioma |
| `teams` | Equipos de investigación con código de invitación único de 6 caracteres |
| `team_members` | Tabla de unión entre usuarios y equipos; columna JSONB `permissions` para acceso por módulo |
| `projects` | Agrupaciones de experimentos (nombre, descripción, color) |
| `experiments` | Entidad central: título, tipo, objetivo, estado, etiquetas (ARRAY), anticuerpos (JSONB) |
| `exp_steps` | Elementos de lista de pasos con `completed_by` y `completed_at` |
| `exp_notes` | Notas colaborativas con tipo (`observación`, `resultado`, `incidente`) |
| `exp_files` | Metadatos de archivos (clave MinIO, nombre, tipo MIME, tamaño) |
| `protocols` | Biblioteca de protocolos: título, categoría, etiquetas, pasos (JSONB), contador de uso |
| `inventory` | Reactivos y consumibles con stock, umbral, caducidad, lote, proveedor |
| `inventory_batch` | Registros de seguimiento de lotes por artículo de inventario |
| `orders` | Pedidos vinculados a artículos de inventario con flujo de estado |
| `animals` | Fichas de animales: especie, genotipo, jaula, sexo, fechas nacimiento/entrada/muerte, estado |
| `alerts` | Alertas del sistema y manuales con `alert_key` para deduplicación |
| `admin_audit_log` | Registro append-only de todas las acciones administrativas |
| `system_announcements` | Mensajes a nivel de plataforma publicados por administradores |
| `refresh_tokens` | Almacén de refresh tokens JWT: `jti`, `user_id`, `expires_at` |

---

## Infraestructura y despliegue

### Entorno de desarrollo

```bash
# Iniciar el stack de desarrollo
make dev

# Ver logs agregados
make logs

# Aplicar una nueva migración
make migrate

# Abrir una shell en el contenedor backend
make shell-backend

# Abrir una sesión psql
make shell-db
```

### Entorno de producción

El stack de producción introduce una separación estricta de red:

- **Red `web`** — Traefik, el frontend Nuxt y el backend FastAPI. Solo estos servicios son accesibles desde internet.
- **Red `internal`** — PostgreSQL, Redis y MinIO. Aislados de internet; solo el backend puede acceder a ellos.

```bash
# Configuración inicial
cp .env.example .env
# Rellenar APP_DOMAIN, API_DOMAIN, ADMIN_PANEL_DOMAIN,
# ACME_EMAIL, SECRET_KEY, credenciales de BDD

docker network create traefik_net

make prod
make migrate
make create-admin EMAIL=admin@tuinstitucion.edu
```

### Referencia de comandos Makefile

| Comando | Descripción |
|---|---|
| `make dev` | Iniciar todos los servicios en modo desarrollo |
| `make prod` | Iniciar todos los servicios en modo producción |
| `make rebuild` | Reconstruir imágenes desde cero y reiniciar |
| `make migrate` | Aplicar todas las migraciones Alembic pendientes |
| `make logs` | Seguir los logs de todos los contenedores |
| `make test` | Ejecutar la suite completa de tests backend |
| `make backup` | Dump PostgreSQL en `backups/notabene_YYYYMMDD_HHMMSS.sql` |
| `make create-admin EMAIL=x` | Inicializar el primer administrador de la plataforma |
| `make down` | Detener todos los servicios |
| `make down-volumes` | Detener todos los servicios y eliminar volúmenes persistentes |

---

## Seguridad

| Preocupación | Enfoque |
|---|---|
| Almacenamiento de contraseñas | bcrypt con salado de 12 rondas — texto plano nunca persistido |
| Tokens de acceso | JWT HS256, TTL de 60 minutos, `jti` único por token |
| Refresh tokens | TTL de 7 días, almacenados en BDD, invalidados en la rotación |
| Aislamiento de datos | Todas las consultas están limitadas por `team_id`; restricciones de claves foráneas |
| Subida de archivos | Lista blanca de extensión + tipo MIME, límite estricto de 50 MB |
| Seguridad del transporte | HTTPS impuesto via Traefik + Let's Encrypt en producción |
| CORS | Restringido a los `APP_DOMAIN` y `ADMIN_PANEL_DOMAIN` configurados |
| Limitación de velocidad | Aplicada a todos los endpoints `/api/auth` via slowapi |
| Aislamiento de red | BDD, Redis y MinIO en red interna inaccesible desde internet |
| Infraestructura | Sin servicios cloud externos — todos los datos permanecen en tu servidor |

---

## Configuración

Copia `.env.example` a `.env` y rellena las siguientes variables:

```bash
# ── Dominios ────────────────────────────────────────────────────────────────
APP_DOMAIN=app.tudominio.com
API_DOMAIN=api.tudominio.com
ADMIN_PANEL_DOMAIN=admin.tudominio.com

# ── TLS ─────────────────────────────────────────────────────────────────────
ACME_EMAIL=ssl@tudominio.com

# ── Seguridad ─────────────────────────────────────────────────────────────────
SECRET_KEY=tu-clave-secreta-256-bits

# ── Base de datos ─────────────────────────────────────────────────────────────
POSTGRES_USER=notabene
POSTGRES_PASSWORD=contraseña-fuerte
POSTGRES_DB=notabene_db

# ── Redis ─────────────────────────────────────────────────────────────────────
REDIS_URL=redis://redis:6379

# ── MinIO ────────────────────────────────────────────────────────────────────
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=contraseña-minio-fuerte
MINIO_ENDPOINT=minio:9000

# ── Opcional: seguimiento de errores ──────────────────────────────────────────
SENTRY_DSN=https://...@sentry.io/...
```

---

## Documentación de la API

Cuando el backend está en ejecución, la documentación interactiva de la API está disponible en:

- **Swagger UI:** `https://API_DOMAIN/docs`
- **ReDoc:** `https://API_DOMAIN/redoc`

El esquema OpenAPI es autogenerado por FastAPI a partir de los esquemas Pydantic y las definiciones de rutas.

---

## Copia de seguridad y recuperación

```bash
# Crear una copia de seguridad con marca de tiempo (guardada en ./backups/)
make backup

# Restaurar desde un archivo de copia de seguridad
cat backups/notabene_20260628_120000.sql | docker exec -i notabene_postgres psql -U notabene -d notabene_db
```

Las copias de seguridad de más de 7 días son eliminadas automáticamente por el comando `make backup`.

---

## Contribución

Todos los cambios pasan por ramas de características y pull requests. Los commits directos a `main` no están permitidos.

```bash
# Crear una rama de característica
git checkout -b feature/nombre-de-tu-caracteristica

# Hacer commit siguiendo Conventional Commits
git commit -m "feat: añadir exportación masiva a Excel"

# Subir y abrir un pull request
git push origin feature/nombre-de-tu-caracteristica
```

Prefijos de mensajes de commit: `feat:`, `fix:`, `refactor:`, `docs:`, `test:`, `chore:`.

---

## Licencia

Este proyecto es software propietario. Todos los derechos reservados.

---

## Desarrollador

NotaBene fue diseñado y construido por **Adrián Vázquez** — arquitecto de sistemas de IA e ingeniero full-stack especializado en plataformas web de producción, sistemas integrados con IA e infraestructuras backend escalables.

Este proyecto representa la reconstrucción completa de un prototipo Firebase HTML de 7.300 líneas en una plataforma mantenible y lista para producción — tipada de extremo a extremo, contenedorizada y diseñada para funcionar durante años en infraestructura institucional sin modificaciones.

<br/>

<p align="center">
  <a href="https://www.vazquezdev.pro">
    <img src="https://img.shields.io/badge/vazquezdev.pro-%20-000000?style=for-the-badge&logo=google-chrome&logoColor=white" />
  </a>
</p>

<p align="center">
  Disponible para proyectos freelance, consultoría técnica y arquitectura de sistemas de IA.<br/>
  <a href="https://www.vazquezdev.pro"><strong>www.vazquezdev.pro</strong></a>
</p>

---

<p align="center">
  <strong>NotaBene</strong> — Tus datos de laboratorio, tu servidor, tu control.
</p>
