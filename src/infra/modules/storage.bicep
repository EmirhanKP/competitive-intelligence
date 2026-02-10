// CI-MAS Storage Account Module
// Blob storage for reports, weekly mail artifacts, and MSIX desktop updates

// ============================================================================
// Parameters
// ============================================================================

@description('Azure region')
param location string

@description('Resource name suffix')
param resourceSuffix string

@description('Resource tags')
param tags object

// ============================================================================
// Variables
// ============================================================================

// Storage account names: 3-24 chars, lowercase alphanumeric only
var storageAccountName = replace('st${resourceSuffix}', '-', '')

// ============================================================================
// Storage Account
// ============================================================================

resource storageAccount 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: length(storageAccountName) > 24 ? substring(storageAccountName, 0, 24) : storageAccountName
  location: location
  tags: tags
  kind: 'StorageV2'
  sku: {
    name: 'Standard_LRS'
  }
  properties: {
    accessTier: 'Hot'
    supportsHttpsTrafficOnly: true
    minimumTlsVersion: 'TLS1_2'
    allowBlobPublicAccess: false
    allowSharedKeyAccess: true
    networkAcls: {
      defaultAction: 'Allow'
      bypass: 'AzureServices'
    }
  }
}

// ============================================================================
// Blob Service
// ============================================================================

resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  parent: storageAccount
  name: 'default'
  properties: {
    deleteRetentionPolicy: {
      enabled: true
      days: 30
    }
    containerDeleteRetentionPolicy: {
      enabled: true
      days: 7
    }
  }
}

// ============================================================================
// Blob Containers
// ============================================================================

resource reportsContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  parent: blobService
  name: 'reports'
  properties: {
    publicAccess: 'None'
    metadata: {
      description: 'Weekly and ad-hoc intelligence reports'
    }
  }
}

resource updatesContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  parent: blobService
  name: 'updates'
  properties: {
    publicAccess: 'None'
    metadata: {
      description: 'MSIX desktop app update packages'
    }
  }
}

resource artifactsContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  parent: blobService
  name: 'artifacts'
  properties: {
    publicAccess: 'None'
    metadata: {
      description: 'Agent pipeline artifacts and intermediate results'
    }
  }
}

resource emailTemplatesContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  parent: blobService
  name: 'email-templates'
  properties: {
    publicAccess: 'None'
    metadata: {
      description: 'HTML email templates for alerts and weekly summaries'
    }
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('Storage account name')
output storageAccountName string = storageAccount.name

@description('Storage account primary blob endpoint')
output primaryBlobEndpoint string = storageAccount.properties.primaryEndpoints.blob

@description('Storage account resource ID')
output storageAccountId string = storageAccount.id
