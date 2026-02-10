// CI-MAS Key Vault Module
// Stores all secrets — accessed by Container Apps via managed identity

// ============================================================================
// Parameters
// ============================================================================

@description('Azure region')
param location string

@description('Resource name suffix')
param resourceSuffix string

@description('Resource tags')
param tags object

@description('PostgreSQL connection string')
@secure()
param postgresConnectionString string

@description('Brave Search API key')
@secure()
param braveSearchApiKey string

@description('Azure AI Foundry endpoint')
param aiFoundryEndpoint string

@description('Azure AI Foundry API key')
@secure()
param aiFoundryApiKey string

@description('Principal ID of the Container App managed identity')
param containerAppPrincipalId string

// ============================================================================
// Variables
// ============================================================================

// Key Vault names must be 3-24 chars, alphanumeric and hyphens only
var keyVaultName = 'kv-${resourceSuffix}'

// ============================================================================
// Key Vault
// ============================================================================

resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: keyVaultName
  location: location
  tags: tags
  properties: {
    sku: {
      family: 'A'
      name: 'standard'
    }
    tenantId: subscription().tenantId
    enabledForDeployment: false
    enabledForDiskEncryption: false
    enabledForTemplateDeployment: true
    enableSoftDelete: true
    softDeleteRetentionInDays: 90
    enablePurgeProtection: true
    enableRbacAuthorization: true
    publicNetworkAccess: 'Enabled'
    networkAcls: {
      defaultAction: 'Allow'
      bypass: 'AzureServices'
    }
  }
}

// ============================================================================
// RBAC — Key Vault Secrets User role for Container App managed identity
// ============================================================================

// Key Vault Secrets User built-in role: 4633458b-17de-408a-b874-0445c86b69e6
var keyVaultSecretsUserRoleId = subscriptionResourceId(
  'Microsoft.Authorization/roleDefinitions',
  '4633458b-17de-408a-b874-0445c86b69e6'
)

resource keyVaultRoleAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(keyVault.id, containerAppPrincipalId, keyVaultSecretsUserRoleId)
  scope: keyVault
  properties: {
    roleDefinitionId: keyVaultSecretsUserRoleId
    principalId: containerAppPrincipalId
    principalType: 'ServicePrincipal'
  }
}

// ============================================================================
// Secrets
// ============================================================================

resource secretPostgresConnectionString 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'postgres-connection-string'
  properties: {
    value: postgresConnectionString
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

resource secretBraveSearchApiKey 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'brave-search-api-key'
  properties: {
    value: braveSearchApiKey
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

resource secretAiFoundryEndpoint 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'ai-foundry-endpoint'
  properties: {
    value: aiFoundryEndpoint
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

resource secretAiFoundryApiKey 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'ai-foundry-api-key'
  properties: {
    value: aiFoundryApiKey
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

// Placeholder secrets — to be populated after deployment or via pipeline
resource secretEntraClientId 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'entra-client-id'
  properties: {
    value: 'PLACEHOLDER_UPDATE_AFTER_DEPLOY'
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

resource secretEntraTenantId 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'entra-tenant-id'
  properties: {
    value: 'PLACEHOLDER_UPDATE_AFTER_DEPLOY'
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

resource secretCommunicationServicesConnectionString 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'communication-services-connection-string'
  properties: {
    value: 'PLACEHOLDER_UPDATE_AFTER_DEPLOY'
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

resource secretStorageConnectionString 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'storage-connection-string'
  properties: {
    value: 'PLACEHOLDER_UPDATE_AFTER_DEPLOY'
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('Key Vault name')
output keyVaultName string = keyVault.name

@description('Key Vault URI')
output keyVaultUri string = keyVault.properties.vaultUri

@description('Key Vault resource ID')
output keyVaultId string = keyVault.id
