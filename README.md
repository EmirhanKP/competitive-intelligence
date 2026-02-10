# CI-MAS — Competitive Intelligence Multi-Agent System

KI-gestuetztes Multi-Agent-Assistenzsystem fuer Competitive Intelligence im Aftermarket (thyssenkrupp Automotive).

## Quick Start

### Prerequisites

- Python 3.12+
- .NET 8 SDK
- Docker & Docker Compose
- Azure CLI (for deployment)

### Local Development

```bash
# 1. Clone and setup
cp .env.example .env
# Edit .env with your API keys

# 2. Start PostgreSQL (with pgvector)
make up

# 3. Run database migrations
make migrate

# 4. Seed development data
make seed-dev

# 5. Start backend
make dev-backend
# API available at http://localhost:8000/docs

# 6. Start desktop app (Windows only, separate terminal)
make dev-desktop
```

### Testing

```bash
make test            # Run all tests
make test-backend    # Backend only (pytest)
make test-desktop    # Desktop only (xUnit)
make lint            # Check code style
make format          # Auto-format code
```

## Architecture

See [docs/architecture.md](docs/architecture.md) for full details.

```
Azure Cloud: Container Apps (FastAPI) + PostgreSQL + Blob Storage + Key Vault
     |
     | HTTPS / TLS 1.2+
     v
WPF Desktop App (.NET 8) — Thin Client, ZERO local state
```

## Project Structure

```
src/
  backend/          # Python FastAPI + LangGraph agents
  desktop/          # C# WPF .NET 8 thin client
  infra/            # Bicep IaC for Azure
tests/
  backend/          # pytest
  desktop/          # xUnit
docs/               # Architecture, API spec, signal model
```

## Key Commands

| Command | Description |
|---------|-------------|
| `make dev-backend` | FastAPI dev server |
| `make dev-desktop` | WPF debug mode |
| `make test` | All tests |
| `make lint` | Code style check |
| `make migrate` | Database migrations |
| `make seed-dev` | Populate dev database |
| `make build-backend` | Docker build |
| `make build-desktop` | MSIX package |
