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
FROM node:20-alpine AS deps

WORKDIR /app

# Copy only manifests first — maximises layer cache
COPY package*.json ./

# npm install (no lock file yet); once package-lock.json is committed, switch to npm ci
RUN npm install

# ─ Stage 2: Build production bundle ──────────────────────────────────────────
FROM node:20-alpine AS builder

WORKDIR /app

COPY --from=deps /app/node_modules ./node_modules
COPY . .

RUN npm run build

# ─ Stage 3: Production runtime ───────────────────────────────────────────────
FROM node:20-alpine AS runtime

WORKDIR /app

# Only copy the Nuxt output — nothing else needed at runtime
COPY --from=builder /app/.output /app/.output

EXPOSE 3000

ENV HOST=0.0.0.0
ENV PORT=3000
ENV NODE_ENV=production

HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD wget -qO- http://localhost:3000 || exit 1

CMD ["node", ".output/server/index.mjs"]
