using '../main.bicep'

// ============================================================================
// CI-MAS Development Environment Parameters
// ============================================================================

param environment = 'dev'

param location = 'westeurope'

param projectName = 'cimas'

param backendImageTag = 'latest'

param acrLoginServer = 'cimasacrdev.azurecr.io'

// Secure parameters — provided via pipeline secrets or az deployment command
// Do NOT hardcode actual values here
param postgresAdminLogin = readEnvironmentVariable('POSTGRES_ADMIN_LOGIN', '')

param postgresAdminPassword = readEnvironmentVariable('POSTGRES_ADMIN_PASSWORD', '')

param braveSearchApiKey = readEnvironmentVariable('BRAVE_SEARCH_API_KEY', '')

param aiFoundryEndpoint = readEnvironmentVariable('AI_FOUNDRY_ENDPOINT', '')

param aiFoundryApiKey = readEnvironmentVariable('AI_FOUNDRY_API_KEY', '')
