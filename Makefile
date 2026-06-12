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

.PHONY: help dev dev-detach prod rebuild \
        logs logs-backend logs-frontend \
        shell-backend shell-frontend shell-db \
        migrate migrate-down migrate-history migrate-create \
        test test-cov \
        backup \
        down down-volumes ps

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
	@test -f .env || (echo "❌  .env not found — run: cp .env.example .env && edit it" && exit 1)
	$(COMPOSE) up --build

dev-detach: ## Build and start all services in dev mode (background)
	@test -f .env || (echo "❌  .env not found — run: cp .env.example .env && edit it" && exit 1)
	$(COMPOSE) up --build -d
	@echo "✅  Services started. Run 'make logs' to follow output."

# ─── Production ───────────────────────────────────────────────────────────────
prod: ## Build and start all services in production mode (Traefik + HTTPS)
	@test -f .env || (echo "❌  .env not found — run: cp .env.example .env && edit it" && exit 1)
	$(COMPOSE_PROD) up -d --build
	@echo "✅  Production stack started."

# ─── Build ────────────────────────────────────────────────────────────────────
rebuild: ## Rebuild all images from scratch (no cache)
	$(COMPOSE) build --no-cache

# ─── Logs ─────────────────────────────────────────────────────────────────────
logs: ## Stream logs from all services (Ctrl+C to stop)
	$(COMPOSE) logs -f

logs-backend: ## Stream backend logs only
	$(COMPOSE) logs -f backend

logs-frontend: ## Stream frontend logs only
	$(COMPOSE) logs -f frontend

# ─── Shells ───────────────────────────────────────────────────────────────────
shell-backend: ## Open a bash shell inside the backend container
	$(COMPOSE) exec -w /app backend bash

shell-frontend: ## Open a sh shell inside the frontend container
	$(COMPOSE) exec -w /app frontend sh

shell-db: ## Open psql inside the postgres container
	$(COMPOSE) exec postgres sh -c 'psql -U $$POSTGRES_USER -d $$POSTGRES_DB'

# ─── Database Migrations (Alembic) ────────────────────────────────────────────
migrate: ## Apply all pending migrations (alembic upgrade head)
	$(COMPOSE) exec -w /app backend alembic upgrade head

migrate-down: ## Roll back the last migration
	$(COMPOSE) exec -w /app backend alembic downgrade -1

migrate-history: ## Show full migration history
	$(COMPOSE) exec -w /app backend alembic history --verbose

migrate-create: ## Create a new migration (usage: make migrate-create MSG="add users table")
	$(COMPOSE) exec -w /app backend alembic revision --autogenerate -m "$(MSG)"

# ─── Tests ────────────────────────────────────────────────────────────────────
test: ## Run backend test suite
	$(COMPOSE) exec -w /app backend pytest -v --tb=short

test-cov: ## Run tests with coverage report
	$(COMPOSE) exec -w /app backend pytest --cov=app --cov-report=term-missing -v

# ─── Backup ───────────────────────────────────────────────────────────────────
backup: ## Dump PostgreSQL database to backups/<timestamp>.sql
	@mkdir -p backups
	@TIMESTAMP=$$(date +%Y%m%d_%H%M%S); \
	$(COMPOSE) exec -T postgres sh -c \
		'pg_dump -U $$POSTGRES_USER $$POSTGRES_DB' \
		> backups/notabene_$$TIMESTAMP.sql && \
	echo "✅  Backup saved to backups/notabene_$$TIMESTAMP.sql"

# ─── Lifecycle ────────────────────────────────────────────────────────────────
down: ## Stop and remove all containers (volumes are preserved)
	$(COMPOSE) down

down-volumes: ## Stop containers AND delete all data volumes ⚠️  DESTRUCTIVE
	@echo "⚠️   This will DELETE all database and storage data. Press Ctrl+C to abort."
	@sleep 3
	$(COMPOSE) down -v

ps: ## Show status of all containers
	$(COMPOSE) ps
