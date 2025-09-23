# Legal Sim Platform Makefile
# Provides common tasks for development and operations

.PHONY: help up down logs smoke health build clean restart status
.DEFAULT_GOAL := help

# Colors
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[1;33m
RED := \033[0;31m
NC := \033[0m # No Color

# Variables
COMPOSE_FILE := docker-compose.yml
SERVICES := api-gateway evidence_processor storyboard-service timeline-compiler
INFRA_SERVICES := postgres redis minio temporal
ALL_SERVICES := $(INFRA_SERVICES) $(SERVICES)

help: ## Show this help message
	@echo "$(BLUE)Legal Sim Platform - Available Commands$(NC)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "$(GREEN)%-15s$(NC) %s\n", $$1, $$2}'
	@echo ""
	@echo "$(YELLOW)Service Management:$(NC)"
	@echo "  make up          - Start all services"
	@echo "  make down        - Stop all services"
	@echo "  make restart     - Restart all services"
	@echo "  make logs        - Follow logs for all services"
	@echo ""
	@echo "$(YELLOW)Health & Testing:$(NC)"
	@echo "  make health      - Check health of all services"
	@echo "  make smoke       - Run smoke tests"
	@echo ""
	@echo "$(YELLOW)Development:$(NC)"
	@echo "  make build       - Build all services"
	@echo "  make clean       - Clean up containers and volumes"

up: ## Start all services in detached mode
	@echo "$(BLUE)Starting Legal Sim services...$(NC)"
	docker-compose -f $(COMPOSE_FILE) up -d
	@echo "$(GREEN)Services started. Use 'make logs' to follow output.$(NC)"

down: ## Stop all services
	@echo "$(BLUE)Stopping Legal Sim services...$(NC)"
	docker-compose -f $(COMPOSE_FILE) down
	@echo "$(GREEN)Services stopped.$(NC)"

build: ## Build all service images
	@echo "$(BLUE)Building service images...$(NC)"
	docker-compose -f $(COMPOSE_FILE) build
	@echo "$(GREEN)Build complete.$(NC)"

restart: down up ## Restart all services

clean: ## Clean up containers, networks, and volumes
	@echo "$(BLUE)Cleaning up containers, networks, and volumes...$(NC)"
	docker-compose -f $(COMPOSE_FILE) down -v --remove-orphans
	docker system prune -f
	@echo "$(GREEN)Cleanup complete.$(NC)"

logs: ## Follow logs for all services
	@echo "$(BLUE)Following logs for all services (Ctrl+C to stop)...$(NC)"
	docker-compose -f $(COMPOSE_FILE) logs -f --tail=100

logs-infra: ## Follow logs for infrastructure services only
	@echo "$(BLUE)Following logs for infrastructure services...$(NC)"
	docker-compose -f $(COMPOSE_FILE) logs -f --tail=50 $(INFRA_SERVICES)

logs-app: ## Follow logs for application services only
	@echo "$(BLUE)Following logs for application services...$(NC)"
	docker-compose -f $(COMPOSE_FILE) logs -f --tail=50 $(SERVICES)

status: ## Show status of all services
	@echo "$(BLUE)Service Status:$(NC)"
	@docker-compose -f $(COMPOSE_FILE) ps

health: ## Check health endpoints for all services
	@echo "$(BLUE)Checking service health...$(NC)"
	@echo ""
	@echo "$(YELLOW)Infrastructure Services:$(NC)"
	@-curl -sf http://localhost:5432 >/dev/null 2>&1 && echo "$(GREEN)✓$(NC) Postgres (5432)" || echo "$(RED)✗$(NC) Postgres (5432)"
	@-curl -sf http://localhost:6380 >/dev/null 2>&1 && echo "$(GREEN)✓$(NC) Redis (6380)" || echo "$(RED)✗$(NC) Redis (6380)"
	@-curl -sf http://localhost:9000/minio/health/live >/dev/null 2>&1 && echo "$(GREEN)✓$(NC) MinIO (9000)" || echo "$(RED)✗$(NC) MinIO (9000)"
	@-curl -sf http://localhost:7233 >/dev/null 2>&1 && echo "$(GREEN)✓$(NC) Temporal (7233)" || echo "$(RED)✗$(NC) Temporal (7233)"
	@echo ""
	@echo "$(YELLOW)Application Services:$(NC)"
	@-curl -sf http://localhost:8000/health >/dev/null 2>&1 && echo "$(GREEN)✓$(NC) API Gateway (8000)" || echo "$(RED)✗$(NC) API Gateway (8000)"
	@-curl -sf http://localhost:8001/health >/dev/null 2>&1 && echo "$(GREEN)✓$(NC) Evidence Processor (8001)" || echo "$(RED)✗$(NC) Evidence Processor (8001)"
	@-curl -sf http://localhost:8002/health >/dev/null 2>&1 && echo "$(GREEN)✓$(NC) Storyboard Service (8002)" || echo "$(RED)✗$(NC) Storyboard Service (8002)"
	@-curl -sf http://localhost:8003/health >/dev/null 2>&1 && echo "$(GREEN)✓$(NC) Timeline Compiler (8003)" || echo "$(RED)✗$(NC) Timeline Compiler (8003)"

smoke: ## Run comprehensive smoke tests
	@echo "$(BLUE)Running smoke tests...$(NC)"
	@chmod +x scripts/smoke.sh
	@./scripts/smoke.sh

# Development helpers
shell-api: ## Open shell in API Gateway container
	docker-compose -f $(COMPOSE_FILE) exec api-gateway /bin/bash

shell-evidence: ## Open shell in Evidence Processor container
	docker-compose -f $(COMPOSE_FILE) exec evidence_processor /bin/bash

shell-db: ## Open PostgreSQL shell
	docker-compose -f $(COMPOSE_FILE) exec postgres psql -U legal_sim -d legal_sim

# Database operations
db-upgrade: ## Run database migrations
	@echo "$(BLUE)Running database migrations...$(NC)"
	docker-compose -f $(COMPOSE_FILE) exec api-gateway python scripts/run_migrations.py

db-seed: ## Seed database with development data
	@echo "$(BLUE)Seeding database with development data...$(NC)"
	docker-compose -f $(COMPOSE_FILE) exec api-gateway python scripts/seed_dev.py

db-shell: ## Open PostgreSQL shell
	docker-compose -f $(COMPOSE_FILE) exec postgres psql -U legal_sim -d legal_sim

test-and-seed: ## Run comprehensive test and seed (migrations + data + health checks)
	@echo "$(BLUE)Running comprehensive test and seed...$(NC)"
	docker-compose -f $(COMPOSE_FILE) exec api-gateway python scripts/test_and_seed.py

# Quick development workflow
dev: build up test-and-seed ## Build, start services, setup database, and test (full dev setup)
	@echo "$(GREEN)Development environment ready!$(NC)"
	@echo "$(YELLOW)API Gateway:$(NC) http://localhost:8000"
	@echo "$(YELLOW)API Docs:$(NC) http://localhost:8000/docs"
	@echo "$(YELLOW)MinIO Console:$(NC) http://localhost:9001"
	@echo "$(YELLOW)Frontend:$(NC) http://localhost:3002"

# CI/Testing targets
ci-test: build up smoke ## Full CI test pipeline
	@echo "$(GREEN)CI test pipeline completed successfully!$(NC)"

# Monitoring and debugging
top: ## Show real-time container resource usage
	docker stats $(shell docker-compose -f $(COMPOSE_FILE) ps -q)

inspect-%: ## Inspect a specific service (e.g., make inspect-api-gateway)
	docker-compose -f $(COMPOSE_FILE) exec $* /bin/bash

# Utility targets
check-deps: ## Check if required dependencies are installed
	@echo "$(BLUE)Checking dependencies...$(NC)"
	@command -v docker >/dev/null 2>&1 && echo "$(GREEN)✓$(NC) Docker" || echo "$(RED)✗$(NC) Docker (required)"
	@command -v docker-compose >/dev/null 2>&1 && echo "$(GREEN)✓$(NC) Docker Compose" || echo "$(RED)✗$(NC) Docker Compose (required)"
	@command -v curl >/dev/null 2>&1 && echo "$(GREEN)✓$(NC) curl" || echo "$(RED)✗$(NC) curl (required for health checks)"
	@command -v jq >/dev/null 2>&1 && echo "$(GREEN)✓$(NC) jq" || echo "$(YELLOW)!$(NC) jq (optional, improves some checks)"

# Show service URLs
urls: ## Show all service URLs
	@echo "$(BLUE)Service URLs:$(NC)"
	@echo "$(YELLOW)API Gateway:$(NC)       http://localhost:8000"
	@echo "$(YELLOW)API Documentation:$(NC) http://localhost:8000/docs"
	@echo "$(YELLOW)Evidence Service:$(NC)  http://localhost:8001"
	@echo "$(YELLOW)Storyboard Service:$(NC) http://localhost:8002"
	@echo "$(YELLOW)Timeline Service:$(NC)   http://localhost:8003"
	@echo "$(YELLOW)MinIO Console:$(NC)      http://localhost:9001"
	@echo "$(YELLOW)Temporal UI:$(NC)        http://localhost:8080 (if enabled)"