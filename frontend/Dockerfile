# ─────────────────────────────────────────────────────────────────────────────
# NotaBene Frontend — Dockerfile (multi-stage)
#
# Stage  deps     → node_modules only (used by dev compose: target: deps)
# Stage  builder  → production build (.output/)
# Stage  runtime  → minimal runtime image (used by prod compose: target: runtime)
#
# Dev compose overrides: target=deps, CMD=npm run dev, mounts source via volume
# ─────────────────────────────────────────────────────────────────────────────

# ─ Stage 1: Install dependencies ─────────────────────────────────────────────
# Node 24 (LTS activa). Node 20 llegó a EOL en abril de 2026 y su imagen ya no recibe parches.
FROM node:24-alpine AS deps

WORKDIR /app

# Copy only manifests first — maximises layer cache
COPY package*.json ./

# package-lock.json is committed → reproducible install
RUN npm ci --no-audit --no-fund

# ─ Stage 2: Build production bundle ──────────────────────────────────────────
FROM node:24-alpine AS builder

WORKDIR /app

COPY --from=deps /app/node_modules ./node_modules
COPY . .

RUN npm run build

# ─ Stage 3: Production runtime ───────────────────────────────────────────────
FROM node:24-alpine AS runtime

# Security hardening:
#  · apk upgrade → OS packages (busybox, musl, openssl, zlib…) patched even if the base tag lags
#  · npm/npx/corepack are not needed to run `node .output/server/index.mjs`, and the npm bundled
#    in the base image ships its own vulnerable deps (cross-spawn, tar, glob…) → remove them
RUN apk upgrade --no-cache \
    && rm -rf /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/corepack \
              /usr/local/bin/npm /usr/local/bin/npx /usr/local/bin/corepack

WORKDIR /app

# Only copy the Nuxt output — nothing else needed at runtime
COPY --from=builder /app/.output /app/.output

EXPOSE 3000

ENV HOST=0.0.0.0
ENV PORT=3000
ENV NODE_ENV=production

HEALTHCHECK --interval=30s --timeout=10s --start-period=90s --retries=3 \
    CMD node -e "require('http').get('http://127.0.0.1:3000',r=>process.exit(r.statusCode<500?0:1)).on('error',()=>process.exit(1))"

CMD ["node", ".output/server/index.mjs"]
