// CI-MAS Infrastructure Orchestrator
// Deploys all Azure resources for the CI Multi-Agent Aftermarket Intelligence System

targetScope = 'resourceGroup'

// ============================================================================
// Parameters
// ============================================================================

@allowed([
  'dev'
  'prod'
])
@description('Deployment environment')
param environment string

@description('Azure region for all resources')
param location string = resourceGroup().location

@description('Base name for all resources')
param projectName string = 'cimas'

@description('Container image tag for the backend')
param backendImageTag string = 'latest'

@description('ACR login server (e.g. cimasacr.azurecr.io)')
param acrLoginServer string

@description('PostgreSQL administrator login')
@secure()
param postgresAdminLogin string

@description('PostgreSQL administrator password')
@secure()
param postgresAdminPassword string

@description('Brave Search API key for agent pipeline')
@secure()
param braveSearchApiKey string

@description('Azure AI Foundry endpoint URL')
param aiFoundryEndpoint string = ''

@description('Azure AI Foundry API key')
@secure()
param aiFoundryApiKey string = ''

// ============================================================================
// Variables
// ============================================================================

var resourceSuffix = '${projectName}-${environment}'
var tags = {
  project: 'CI-MAS'
  environment: environment
  managedBy: 'bicep'
}

// ============================================================================
// Module: Monitoring (deploy first — other modules reference Log Analytics)
// ============================================================================

module monitoring 'modules/monitoring.bicep' = {
  name: 'monitoring-${resourceSuffix}'
  params: {
    location: location
    resourceSuffix: resourceSuffix
    tags: tags
  }
}

// ============================================================================
// Module: Key Vault
// ============================================================================

module keyVault 'modules/keyvault.bicep' = {
  name: 'keyvault-${resourceSuffix}'
  params: {
    location: location
    resourceSuffix: resourceSuffix
    tags: tags
    postgresConnectionString: 'Host=${postgres.outputs.fqdn};Database=cimas_${environment};Username=${postgresAdminLogin};Password=${postgresAdminPassword}'
    braveSearchApiKey: braveSearchApiKey
    aiFoundryEndpoint: aiFoundryEndpoint
    aiFoundryApiKey: aiFoundryApiKey
    containerAppPrincipalId: containerApp.outputs.managedIdentityPrincipalId
  }
}

// ============================================================================
// Module: PostgreSQL
// ============================================================================

module postgres 'modules/postgres.bicep' = {
  name: 'postgres-${resourceSuffix}'
  params: {
    location: location
    resourceSuffix: resourceSuffix
    tags: tags
    environment: environment
    administratorLogin: postgresAdminLogin
    administratorPassword: postgresAdminPassword
  }
}

// ============================================================================
// Module: Storage
// ============================================================================

module storage 'modules/storage.bicep' = {
  name: 'storage-${resourceSuffix}'
  params: {
    location: location
    resourceSuffix: resourceSuffix
    tags: tags
  }
}

// ============================================================================
// Module: Communication Services (Email)
// ============================================================================

module communication 'modules/communication.bicep' = {
  name: 'communication-${resourceSuffix}'
  params: {
    resourceSuffix: resourceSuffix
    tags: tags
  }
}

// ============================================================================
// Module: Container App (Backend + Jobs)
// ============================================================================

module containerApp 'modules/container-app.bicep' = {
  name: 'containerapp-${resourceSuffix}'
  params: {
    location: location
    resourceSuffix: resourceSuffix
    tags: tags
    environment: environment
    acrLoginServer: acrLoginServer
    backendImageTag: backendImageTag
    logAnalyticsWorkspaceId: monitoring.outputs.logAnalyticsWorkspaceId
    appInsightsConnectionString: monitoring.outputs.appInsightsConnectionString
    keyVaultName: keyVault.outputs.keyVaultName
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('FQDN of the Container App backend')
output containerAppUrl string = containerApp.outputs.containerAppFqdn

@description('FQDN of the PostgreSQL Flexible Server')
output postgresFqdn string = postgres.outputs.fqdn

@description('Name of the Key Vault')
output keyVaultName string = keyVault.outputs.keyVaultName

@description('Name of the Storage Account')
output storageAccountName string = storage.outputs.storageAccountName

@description('Application Insights instrumentation key')
output appInsightsInstrumentationKey string = monitoring.outputs.appInsightsInstrumentationKey

@description('Communication Services endpoint')
output communicationServicesEndpoint string = communication.outputs.endpoint
