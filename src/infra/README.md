# CI-MAS Azure Infrastructure

## Overview

CI-MAS runs entirely on Microsoft Azure. All infrastructure is defined as code using Bicep templates in the `/src/infra/modules/` directory. This document describes the required Azure resources, environment variables, and deployment procedures.

---

## Azure Resource List

### Compute

| Resource | Type | Purpose |
|---|---|---|
| **ci-mas-backend** | Azure Container App | FastAPI backend API server (always-on) |
| **ci-mas-daily-scan** | Azure Container Apps Job | Daily competitor scan pipeline (cron: `0 6 * * *`) |
| **ci-mas-weekly-report** | Azure Container Apps Job | Weekly report generation (cron: `0 8 * * 1`) |
| **ci-mas-env** | Container Apps Environment | Shared environment for all containers |
| **cimasacr** | Azure Container Registry | Docker image storage for backend |

### Data

| Resource | Type | Purpose |
|---|---|---|
| **ci-mas-db** | Azure PostgreSQL Flexible Server | Primary database (Burstable B2ms) |
| -- | PostgreSQL Extension: pgvector | Vector similarity search for deduplication |
| -- | PostgreSQL Extension: uuid-ossp | UUID generation |
| **cimasstg** | Azure Storage Account (Blob) | Reports, scan artifacts, email archives |
| -- | Container: `weekly-reports` | Weekly report HTML/PDF files |
| -- | Container: `scan-artifacts` | Raw scan data and intermediate results |
| -- | Container: `email-archives` | Sent email copies |

### Security & Identity

| Resource | Type | Purpose |
|---|---|---|
| **ci-mas-kv** | Azure Key Vault | Secrets: DB connection string, API keys, SMTP credentials |
| **ci-mas-app** | Entra ID App Registration | OAuth 2.0/OIDC for backend API |
| **ci-mas-desktop-app** | Entra ID App Registration | MSAL client for WPF desktop app |
| -- | Entra ID Group: `CI-MAS-Admins` | Admin role assignment |
| -- | Entra ID Group: `CI-MAS-Viewers` | Viewer role assignment |
| **ci-mas-appconfig** | Azure App Configuration | Feature flags, scan config, thresholds |

### Networking & Gateway

| Resource | Type | Purpose |
|---|---|---|
| **ci-mas-apim** | Azure API Management | API gateway, rate limiting, JWT validation |
| -- | API: ci-mas-api | API definition imported from OpenAPI spec |
| -- | Product: ci-mas | Rate limit policy (100 req/min/user) |

### Communication

| Resource | Type | Purpose |
|---|---|---|
| **ci-mas-comm** | Azure Communication Services | Email delivery for alerts and weekly reports |
| -- | Email Domain | Verified sender domain for email |

### Monitoring

| Resource | Type | Purpose |
|---|---|---|
| **ci-mas-insights** | Application Insights | Request tracing, metrics, error tracking |
| **ci-mas-workspace** | Log Analytics Workspace | Centralized log aggregation |
| -- | Dashboard: CI-MAS Operations | Custom dashboard with key metrics |
| -- | Alert: Scan Failure | Alert when daily scan fails |
| -- | Alert: High Error Rate | Alert when API error rate > 5% |

---

## Environment Variables

### Backend Container App (`ci-mas-backend`)

| Variable | Source | Description |
|---|---|---|
| `DATABASE_URL` | Key Vault ref | PostgreSQL connection string |
| `AZURE_STORAGE_CONNECTION_STRING` | Key Vault ref | Blob Storage connection string |
| `BRAVE_SEARCH_API_KEY` | Key Vault ref | Brave Search API key |
| `AZURE_AI_FOUNDRY_ENDPOINT` | App Config | Azure AI Foundry endpoint URL |
| `AZURE_AI_FOUNDRY_API_KEY` | Key Vault ref | Azure AI Foundry API key |
| `AZURE_AI_FOUNDRY_DEPLOYMENT_GPT` | App Config | GPT-5.2 deployment name |
| `AZURE_AI_FOUNDRY_DEPLOYMENT_MINI` | App Config | GPT-5-mini deployment name |
| `AZURE_AI_FOUNDRY_DEPLOYMENT_EMBEDDING` | App Config | Embedding model deployment name |
| `AZURE_COMMUNICATION_CONNECTION_STRING` | Key Vault ref | Communication Services connection string |
| `AZURE_COMMUNICATION_SENDER_EMAIL` | App Config | Sender email address |
| `AZURE_KEY_VAULT_URL` | Environment | Key Vault URL for secret retrieval |
| `AZURE_APP_CONFIG_ENDPOINT` | Environment | App Configuration endpoint |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | Environment | Application Insights connection string |
| `ENTRA_TENANT_ID` | Environment | Entra ID tenant ID |
| `ENTRA_CLIENT_ID` | Environment | Backend app registration client ID |
| `ENTRA_AUDIENCE` | Environment | Expected JWT audience |
| `CORS_ORIGINS` | App Config | Allowed CORS origins (not needed for WPF) |
| `LOG_LEVEL` | App Config | Logging level (INFO, DEBUG, WARNING) |
| `DEDUP_SIMILARITY_THRESHOLD` | App Config | Cosine similarity threshold (default: 0.85) |
| `SCAN_LOOKBACK_DAYS` | App Config | Days to look back for dedup comparison (default: 90) |

### Daily Scan Job (`ci-mas-daily-scan`)

Same environment variables as the backend, plus:

| Variable | Source | Description |
|---|---|---|
| `JOB_TYPE` | Environment | Set to `daily-scan` |
| `SCAN_COMPETITORS` | App Config | Comma-separated competitor slugs (or "all") |
| `SCAN_REGIONS` | App Config | Comma-separated regions (or "all") |

### Weekly Report Job (`ci-mas-weekly-report`)

Same environment variables as the backend, plus:

| Variable | Source | Description |
|---|---|---|
| `JOB_TYPE` | Environment | Set to `weekly-report` |
| `REPORT_LOOKBACK_DAYS` | App Config | Days to include in report (default: 7) |

---

## Key Vault Secrets

| Secret Name | Description |
|---|---|
| `database-url` | PostgreSQL connection string (`postgresql+asyncpg://...`) |
| `storage-connection-string` | Azure Blob Storage connection string |
| `brave-search-api-key` | Brave Search API key |
| `ai-foundry-api-key` | Azure AI Foundry API key |
| `communication-connection-string` | Azure Communication Services connection string |
| `desktop-client-secret` | Desktop app client secret (if using confidential client) |

Access policy: Only the Container Apps managed identity and the dev team have access.

---

## Database Setup

### PostgreSQL Configuration

| Setting | Value |
|---|---|
| SKU | Burstable B2ms (2 vCores, 8 GiB RAM) |
| PostgreSQL version | 16 |
| Storage | 64 GiB (auto-grow enabled) |
| Backup retention | 7 days (geo-redundant) |
| High availability | Zone-redundant (prod), disabled (dev) |
| Firewall | Private endpoint only (no public access) |

### Required Extensions

```sql
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";
```

### Initial Migration

Run Alembic migrations to create all tables:

```bash
make migrate
```

This creates the following tables:
- `signals` (with pgvector embedding column)
- `competitors`
- `audit_log`
- `scan_runs`
- `weekly_reports`
- `settings`

### Seed Data

After migration, seed competitor data:

```bash
make seed
```

This populates the `competitors` table with the 8 monitored competitors and the `settings` table with default configuration.

---

## Deployment Steps

### Prerequisites

1. Azure CLI installed and authenticated (`az login`)
2. Bicep CLI installed (`az bicep install`)
3. Docker installed for building container images
4. Access to the Azure subscription with Contributor role
5. Entra ID App Registrations created (backend + desktop)

### Step 1: Deploy Infrastructure

```bash
# Set environment
export ENV=dev  # dev | staging | prod

# Deploy all Azure resources via Bicep
az deployment sub create \
  --location westeurope \
  --template-file src/infra/main.bicep \
  --parameters src/infra/parameters/${ENV}.bicepparam \
  --name ci-mas-${ENV}-$(date +%Y%m%d%H%M)
```

### Step 2: Configure Key Vault Secrets

```bash
# Set secrets (replace values with actual credentials)
az keyvault secret set --vault-name ci-mas-kv-${ENV} --name database-url --value "postgresql+asyncpg://..."
az keyvault secret set --vault-name ci-mas-kv-${ENV} --name storage-connection-string --value "DefaultEndpointsProtocol=..."
az keyvault secret set --vault-name ci-mas-kv-${ENV} --name brave-search-api-key --value "BSA..."
az keyvault secret set --vault-name ci-mas-kv-${ENV} --name ai-foundry-api-key --value "..."
az keyvault secret set --vault-name ci-mas-kv-${ENV} --name communication-connection-string --value "..."
```

### Step 3: Build and Push Docker Image

```bash
# Build backend image
make build-backend

# Tag and push to ACR
az acr login --name cimasacr
docker tag ci-mas-backend:latest cimasacr.azurecr.io/ci-mas-backend:${VERSION}
docker push cimasacr.azurecr.io/ci-mas-backend:${VERSION}
```

### Step 4: Run Database Migrations

```bash
# Connect to the Container App console or run as a one-time job
az containerapp exec \
  --name ci-mas-backend \
  --resource-group ci-mas-rg-${ENV} \
  --command "alembic upgrade head"
```

### Step 5: Seed Data

```bash
az containerapp exec \
  --name ci-mas-backend \
  --resource-group ci-mas-rg-${ENV} \
  --command "python -m src.backend.scripts.seed"
```

### Step 6: Deploy Container Apps

```bash
# Update backend container app with new image
az containerapp update \
  --name ci-mas-backend \
  --resource-group ci-mas-rg-${ENV} \
  --image cimasacr.azurecr.io/ci-mas-backend:${VERSION}

# Update job images
az containerapp job update \
  --name ci-mas-daily-scan \
  --resource-group ci-mas-rg-${ENV} \
  --image cimasacr.azurecr.io/ci-mas-backend:${VERSION}

az containerapp job update \
  --name ci-mas-weekly-report \
  --resource-group ci-mas-rg-${ENV} \
  --image cimasacr.azurecr.io/ci-mas-backend:${VERSION}
```

### Step 7: Configure API Management

```bash
# Import OpenAPI spec
az apim api import \
  --resource-group ci-mas-rg-${ENV} \
  --service-name ci-mas-apim-${ENV} \
  --api-id ci-mas-api \
  --path api \
  --specification-format OpenApiJson \
  --specification-url "https://ci-mas-backend.${ENV}.azurecontainerapps.io/openapi.json"
```

### Step 8: Build Desktop App (MSIX)

```bash
make build-desktop
```

The MSIX package is output to `src/desktop/bin/Release/ci-mas.msix`. Distribute via:
- Azure Blob Storage (download link)
- Microsoft Intune (managed deployment)
- Internal file share

---

## Bicep Module Structure

```
src/infra/
├── main.bicep                    # Main deployment template
├── parameters/
│   ├── dev.bicepparam            # Dev environment parameters
│   ├── staging.bicepparam        # Staging environment parameters
│   └── prod.bicepparam           # Production environment parameters
└── modules/
    ├── container-apps.bicep      # Container Apps environment + apps + jobs
    ├── postgresql.bicep          # PostgreSQL Flexible Server
    ├── storage.bicep             # Storage Account + containers
    ├── key-vault.bicep           # Key Vault + access policies
    ├── api-management.bicep      # API Management + policies
    ├── communication.bicep       # Communication Services
    ├── monitoring.bicep          # App Insights + Log Analytics + alerts
    ├── app-config.bicep          # App Configuration
    ├── container-registry.bicep  # Container Registry
    └── networking.bicep          # VNet + private endpoints
```

---

## Monitoring & Operations

### Health Check

```bash
# Check backend health
curl https://ci-mas-api.thyssenkrupp-automotive.com/api/health
```

### View Logs

```bash
# Backend logs
az containerapp logs show \
  --name ci-mas-backend \
  --resource-group ci-mas-rg-${ENV} \
  --follow

# Scan job logs
az containerapp job execution list \
  --name ci-mas-daily-scan \
  --resource-group ci-mas-rg-${ENV} \
  --output table
```

### Manual Job Trigger

```bash
# Trigger daily scan manually
az containerapp job start \
  --name ci-mas-daily-scan \
  --resource-group ci-mas-rg-${ENV}

# Trigger weekly report manually
az containerapp job start \
  --name ci-mas-weekly-report \
  --resource-group ci-mas-rg-${ENV}
```

### Scaling

The backend Container App uses auto-scaling:

| Trigger | Min | Max | Rule |
|---|---|---|---|
| HTTP concurrent requests | 1 | 5 | Scale up when > 50 concurrent requests |
| CPU | 1 | 5 | Scale up when CPU > 70% |

Jobs do not scale (single execution per trigger).

---

## Cost Estimate (Monthly, Production)

| Resource | Estimated Cost |
|---|---|
| Container Apps (backend) | ~EUR 50-80 |
| Container Apps Jobs (scan + report) | ~EUR 10-20 |
| PostgreSQL Flexible Server (B2ms) | ~EUR 60-80 |
| Blob Storage (Standard LRS) | ~EUR 5-10 |
| API Management (Developer) | ~EUR 45 |
| Key Vault | ~EUR 1-5 |
| App Configuration | Free tier |
| Communication Services (email) | ~EUR 5-15 |
| Application Insights | ~EUR 10-30 |
| Container Registry (Basic) | ~EUR 5 |
| Azure AI Foundry (LLM tokens) | ~EUR 100-300 (usage dependent) |
| Brave Search API | ~EUR 30-50 |
| **Total** | **~EUR 320-595/month** |

---

## Security Checklist

- [ ] All secrets in Key Vault (no secrets in environment variables or code)
- [ ] PostgreSQL accessible only via private endpoint
- [ ] Blob Storage accessible only via private endpoint
- [ ] API Management enforces JWT validation on all endpoints
- [ ] TLS 1.2+ enforced on all endpoints
- [ ] Entra ID App Registration configured with proper redirect URIs
- [ ] RBAC groups (CI-MAS-Admins, CI-MAS-Viewers) created and populated
- [ ] Container Apps managed identity has Key Vault access
- [ ] Network Security Group rules reviewed
- [ ] Diagnostic settings enabled on all resources
- [ ] Alerts configured for scan failures and high error rates
- [ ] EU data residency confirmed (West Europe region)
