# ─────────────────────────────────────────────────────────────────────────────
# NotaBene — Makefile
# Run all targets from the repository root.
# ─────────────────────────────────────────────────────────────────────────────

COMPOSE      := docker compose --project-directory . -f docker/docker-compose.yml
COMPOSE_PROD := docker compose --project-directory . -f docker/docker-compose.prod.yml

# Colours
CYAN  := \033[0;36m
RESET := \033[0m

.DEFAULT_GOAL := help

.PHONY: help dev dev-detach prod rebuild rebuild-prod \
        logs logs-backend logs-frontend \
        shell-backend shell-frontend shell-db \
        migrate migrate-down migrate-history migrate-create \
        test test-cov \
        backup \
        down down-prod down-volumes ps

# ─── Help ─────────────────────────────────────────────────────────────────────
help: ## Show available targets
	@echo ""
	@echo "  NotaBene — available make targets"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  $(CYAN)%-22s$(RESET) %s\n", $$1, $$2}'
	@echo ""

# ─── Development ──────────────────────────────────────────────────────────────
dev: ## Build and start all services in dev mode (hot-reload, foreground)
	@test -f .env.dev || (echo "❌  .env.dev not found — cópialo de .env.dev.example y edítalo" && exit 1)
	$(COMPOSE) up --build

dev-detach: ## Build and start all services in dev mode (background)
	@test -f .env.dev || (echo "❌  .env.dev not found — cópialo de .env.dev.example y edítalo" && exit 1)
	$(COMPOSE) up --build -d
	@echo "✅  Dev services started. Run 'make logs' to follow output."

# ─── Production ───────────────────────────────────────────────────────────────
prod: ## Build and start all services in production mode (Traefik + HTTPS)
	@test -f .env || (echo "❌  .env not found — configura el entorno de producción" && exit 1)
	$(COMPOSE_PROD) up -d --build
	@echo "✅  Production stack started."

# ─── Build ────────────────────────────────────────────────────────────────────
rebuild: ## Rebuild all images from scratch (no cache) — dev
	$(COMPOSE) build --no-cache

rebuild-prod: ## Rebuild all production images from scratch (no cache)
	$(COMPOSE_PROD) build --no-cache

# ─── Logs ─────────────────────────────────────────────────────────────────────
logs: ## Stream logs from all services (Ctrl+C to stop)
	$(COMPOSE) logs -f

logs-backend: ## Stream backend logs only
	$(COMPOSE) logs -f backend

logs-frontend: ## Stream frontend logs only
	$(COMPOSE) logs -f frontend

# Use docker exec directly to avoid OCI CWD namespace issues with --project-directory
EXEC_BACKEND  := docker exec -w /app notabene_backend
EXEC_FRONTEND := docker exec -w /app notabene_frontend
EXEC_POSTGRES := docker exec notabene_postgres

# ─── Shells ───────────────────────────────────────────────────────────────────
shell-backend: ## Open a bash shell inside the backend container
	docker exec -it -w /app notabene_backend bash

shell-frontend: ## Open a sh shell inside the frontend container
	docker exec -it -w /app notabene_frontend sh

shell-db: ## Open psql inside the postgres container
	docker exec -it notabene_postgres sh -c 'psql -U $$POSTGRES_USER -d $$POSTGRES_DB'

# ─── Database Migrations (Alembic) ────────────────────────────────────────────
migrate: ## Apply all pending migrations (alembic upgrade head)
	$(EXEC_BACKEND) alembic upgrade head

migrate-down: ## Roll back the last migration
	$(EXEC_BACKEND) alembic downgrade -1

migrate-history: ## Show full migration history
	$(EXEC_BACKEND) alembic history --verbose

migrate-create: ## Create a new migration (usage: make migrate-create MSG="add users table")
	$(EXEC_BACKEND) alembic revision --autogenerate -m "$(MSG)"

# ─── Tests ────────────────────────────────────────────────────────────────────
test: ## Run backend test suite
	$(EXEC_BACKEND) pytest -v --tb=short

test-cov: ## Run tests with coverage report
	$(EXEC_BACKEND) pytest --cov=app --cov-report=term-missing -v

# ─── Backup ───────────────────────────────────────────────────────────────────
backup: ## Dump PostgreSQL database to backups/<timestamp>.sql (7-day retention)
	@mkdir -p backups
	@TIMESTAMP=$$(date +%Y-%m-%d_%H); \
	docker exec notabene_postgres sh -c \
		'pg_dump -U $$POSTGRES_USER $$POSTGRES_DB' \
		> backups/notabene_$$TIMESTAMP.dump && \
	echo "✅  Backup saved to backups/notabene_$$TIMESTAMP.dump"
	@# Remove backups older than 7 days
	@find backups -name 'notabene_*.dump' -mtime +7 -delete 2>/dev/null; true

# ─── Admin (Branch 15) ────────────────────────────────────────────────────────
define _CREATE_ADMIN_PY
import asyncio
from app.core.database import AsyncSessionLocal
from sqlalchemy import select
from app.models.user import User

async def main():
    async with AsyncSessionLocal() as db:
        r = await db.execute(select(User).where(User.email == "$(EMAIL)"))
        u = r.scalar_one_or_none()
        if not u:
            print("No user found with email $(EMAIL)")
            return
        u.is_admin = True
        await db.commit()
        print("$(EMAIL) is now a platform admin")

asyncio.run(main())
endef
export _CREATE_ADMIN_PY

create-admin: ## Bootstrap the first platform admin (usage: make create-admin EMAIL=founder@lab.com)
	@test -n "$(EMAIL)" || (echo "❌  Usage: make create-admin EMAIL=founder@lab.com" && exit 1)
	@printf '%s' "$$_CREATE_ADMIN_PY" | docker exec -i -w /app notabene_backend python

# ─── Lifecycle ────────────────────────────────────────────────────────────────
down: ## Stop and remove all containers (volumes are preserved) — dev
	$(COMPOSE) down

down-prod: ## Stop and remove all production containers (volumes are preserved)
	$(COMPOSE_PROD) down

down-volumes: ## Stop containers AND delete all data volumes ⚠️  DESTRUCTIVE
	@echo "⚠️   This will DELETE all database and storage data. Press Ctrl+C to abort."
	@sleep 3
	$(COMPOSE) down -v

ps: ## Show status of all containers
	$(COMPOSE) ps
