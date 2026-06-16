.PHONY: help install start stop restart logs clean test lint format build deploy

# Colors
BLUE := \033[0;34m
GREEN := \033[0;32m
RED := \033[0;31m
NC := \033[0m # No Color

help: ## Show this help message
	@echo "$(BLUE)NVIDIA AI Platform - Available Commands$(NC)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(GREEN)%-20s$(NC) %s\n", $$1, $$2}'
	@echo ""

# Setup
install: ## Install dependencies and setup environment
	@echo "$(BLUE)Installing dependencies...$(NC)"
	@cp -n .env.example .env || true
	@mkdir -p backend/uploads
	@mkdir -p infrastructure/monitoring
	@echo "$(GREEN)✓ Setup complete. Please configure .env with your API keys.$(NC)"

# Docker Compose Commands
start: ## Start all services
	@echo "$(BLUE)Starting all services...$(NC)"
	@docker-compose up -d
	@echo "$(GREEN)✓ Services started$(NC)"
	@echo "Backend API: http://localhost:8000"
	@echo "API Docs: http://localhost:8000/docs"
	@echo "Frontend: http://localhost:3000"

stop: ## Stop all services
	@echo "$(BLUE)Stopping all services...$(NC)"
	@docker-compose down
	@echo "$(GREEN)✓ Services stopped$(NC)"

restart: ## Restart all services
	@echo "$(BLUE)Restarting all services...$(NC)"
	@docker-compose restart
	@echo "$(GREEN)✓ Services restarted$(NC)"

logs: ## View logs (use CTRL+C to exit)
	@docker-compose logs -f

logs-backend: ## View backend logs only
	@docker-compose logs -f backend

logs-frontend: ## View frontend logs only
	@docker-compose logs -f frontend

status: ## Show service status
	@docker-compose ps

# Database Commands
db-shell: ## Open PostgreSQL shell
	@docker-compose exec postgres psql -U postgres -d ai_platform

db-migrate: ## Run database migrations
	@docker-compose exec backend alembic upgrade head

db-migration: ## Create new migration (use MSG="description")
	@docker-compose exec backend alembic revision --autogenerate -m "$(MSG)"

db-backup: ## Backup database
	@echo "$(BLUE)Backing up database...$(NC)"
	@docker-compose exec postgres pg_dump -U postgres ai_platform > backup_$$(date +%Y%m%d_%H%M%S).sql
	@echo "$(GREEN)✓ Backup created$(NC)"

db-restore: ## Restore database (use FILE=backup.sql)
	@echo "$(BLUE)Restoring database from $(FILE)...$(NC)"
	@docker-compose exec -T postgres psql -U postgres ai_platform < $(FILE)
	@echo "$(GREEN)✓ Database restored$(NC)"

# Development
dev-backend: ## Start backend in development mode
	@cd backend && python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dev-frontend: ## Start frontend in development mode
	@cd frontend && npm start

# Testing
test: ## Run all tests
	@echo "$(BLUE)Running backend tests...$(NC)"
	@docker-compose exec backend pytest tests/ -v
	@echo "$(BLUE)Running frontend tests...$(NC)"
	@cd frontend && npm test -- --watchAll=false

test-backend: ## Run backend tests only
	@docker-compose exec backend pytest tests/ -v --cov=app

test-frontend: ## Run frontend tests only
	@cd frontend && npm test -- --watchAll=false

test-coverage: ## Generate test coverage report
	@docker-compose exec backend pytest tests/ --cov=app --cov-report=html
	@echo "$(GREEN)Coverage report generated in backend/htmlcov/index.html$(NC)"

# Code Quality
lint: ## Run linters
	@echo "$(BLUE)Linting backend...$(NC)"
	@cd backend && flake8 app/ --max-line-length=100
	@cd backend && mypy app/ --ignore-missing-imports
	@echo "$(BLUE)Linting frontend...$(NC)"
	@cd frontend && npm run lint

format: ## Format code
	@echo "$(BLUE)Formatting backend...$(NC)"
	@cd backend && black app/
	@cd backend && isort app/
	@echo "$(BLUE)Formatting frontend...$(NC)"
	@cd frontend && npm run format || true
	@echo "$(GREEN)✓ Code formatted$(NC)"

# Build
build: ## Build Docker images
	@echo "$(BLUE)Building Docker images...$(NC)"
	@docker-compose build --no-cache
	@echo "$(GREEN)✓ Images built$(NC)"

build-backend: ## Build backend image only
	@docker-compose build --no-cache backend

build-frontend: ## Build frontend image only
	@docker-compose build --no-cache frontend

# Deployment
deploy-staging: ## Deploy to staging environment
	@echo "$(BLUE)Deploying to staging...$(NC)"
	@kubectl apply -f infrastructure/kubernetes/ -n ai-platform-staging
	@echo "$(GREEN)✓ Deployed to staging$(NC)"

deploy-production: ## Deploy to production environment
	@echo "$(BLUE)Deploying to production...$(NC)"
	@kubectl apply -f infrastructure/kubernetes/ -n ai-platform
	@echo "$(GREEN)✓ Deployed to production$(NC)"

# Kubernetes
k8s-apply: ## Apply Kubernetes manifests
	@kubectl apply -f infrastructure/kubernetes/

k8s-delete: ## Delete Kubernetes resources
	@kubectl delete -f infrastructure/kubernetes/

k8s-status: ## Show Kubernetes pod status
	@kubectl get pods -n ai-platform

k8s-logs: ## Show Kubernetes logs (use POD=pod-name)
	@kubectl logs -f $(POD) -n ai-platform

# Monitoring
metrics: ## Open Prometheus metrics
	@open http://localhost:9090 || xdg-open http://localhost:9090 || start http://localhost:9090

grafana: ## Open Grafana dashboard
	@open http://localhost:3001 || xdg-open http://localhost:3001 || start http://localhost:3001

jaeger: ## Open Jaeger tracing UI
	@open http://localhost:16686 || xdg-open http://localhost:16686 || start http://localhost:16686

# Cleanup
clean: ## Remove all containers and volumes
	@echo "$(RED)⚠ This will remove all containers and volumes$(NC)"
	@read -p "Are you sure? (y/N): " confirm && [ "$$confirm" = "y" ] || exit 1
	@docker-compose down -v
	@echo "$(GREEN)✓ Cleanup complete$(NC)"

clean-logs: ## Remove log files
	@find . -name "*.log" -type f -delete
	@echo "$(GREEN)✓ Log files removed$(NC)"

clean-cache: ## Remove Python cache files
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete
	@find . -type f -name "*.pyo" -delete
	@echo "$(GREEN)✓ Cache cleaned$(NC)"

# Health Checks
health: ## Check service health
	@echo "$(BLUE)Checking service health...$(NC)"
	@curl -f http://localhost:8000/health && echo " $(GREEN)✓ Backend healthy$(NC)" || echo " $(RED)✗ Backend unhealthy$(NC)"
	@curl -f http://localhost:8000/health/ready && echo " $(GREEN)✓ Backend ready$(NC)" || echo " $(RED)✗ Backend not ready$(NC)"

# Documentation
docs: ## Generate API documentation
	@echo "$(BLUE)Opening API documentation...$(NC)"
	@open http://localhost:8000/docs || xdg-open http://localhost:8000/docs || start http://localhost:8000/docs

# Quick actions
quick-start: install start health ## Quick start (install + start + health check)
	@echo ""
	@echo "$(GREEN)=========================================$(NC)"
	@echo "$(GREEN)  Platform is ready!$(NC)"
	@echo "$(GREEN)=========================================$(NC)"
	@echo ""
	@echo "Access points:"
	@echo "  • Backend API:  http://localhost:8000"
	@echo "  • API Docs:     http://localhost:8000/docs"
	@echo "  • Frontend:     http://localhost:3000"
	@echo ""

shell-backend: ## Open shell in backend container
	@docker-compose exec backend /bin/bash

shell-postgres: ## Open shell in PostgreSQL container
	@docker-compose exec postgres /bin/bash

# Security
security-scan: ## Run security scans
	@echo "$(BLUE)Running security scans...$(NC)"
	@cd backend && safety check || true
	@cd frontend && npm audit || true
	@echo "$(GREEN)✓ Security scan complete$(NC)"

update-deps: ## Update dependencies
	@echo "$(BLUE)Updating dependencies...$(NC)"
	@cd backend && pip list --outdated
	@cd frontend && npm outdated
	@echo "$(GREEN)✓ Check complete. Run 'pip install --upgrade' or 'npm update' to update$(NC)"
