.PHONY: dev-backend dev-desktop test test-backend test-desktop lint format migrate build-backend build-desktop deploy-dev seed-dev

# ===== Development =====

dev-backend:
	cd src/backend && uvicorn main:app --host 0.0.0.0 --port 8000 --reload

dev-desktop:
	dotnet run --project src/desktop/CI-MAS.Desktop.csproj

# ===== Testing =====

test: test-backend test-desktop

test-backend:
	cd src/backend && python -m pytest ../../tests/backend -v --tb=short

test-desktop:
	dotnet test tests/desktop/CI-MAS.Desktop.Tests.csproj -v

# ===== Linting & Formatting =====

lint:
	cd src/backend && ruff check .
	dotnet format src/desktop/CI-MAS.Desktop.csproj --verify-no-changes

format:
	cd src/backend && ruff format .
	cd src/backend && ruff check --fix .
	dotnet format src/desktop/CI-MAS.Desktop.csproj

# ===== Database =====

migrate:
	cd src/backend && alembic upgrade head

migrate-create:
	cd src/backend && alembic revision --autogenerate -m "$(msg)"

seed-dev:
	cd src/backend && python -m scripts.seed_dev_data

# ===== Build =====

build-backend:
	docker build -t cimas-backend:latest ./src/backend

build-desktop:
	dotnet publish src/desktop/CI-MAS.Desktop.csproj -c Release -r win-x64 --self-contained

# ===== Deploy =====

deploy-dev:
	@echo "Deploying backend to Azure Dev..."
	az containerapp update --name cimas-backend-dev --resource-group cimas-rg-dev --image cimas-backend:latest

# ===== Docker Compose =====

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f backend
