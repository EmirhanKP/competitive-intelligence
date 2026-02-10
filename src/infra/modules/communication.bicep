// CI-MAS Communication Services Module
// Azure Communication Services for email alerts (red signals + weekly digest)

// ============================================================================
// Parameters
// ============================================================================

@description('Resource name suffix')
param resourceSuffix string

@description('Resource tags')
param tags object

// ============================================================================
// Variables
// ============================================================================

var communicationServiceName = 'acs-${resourceSuffix}'

// ============================================================================
// Azure Communication Services
// Communication Services is a global resource — location must be 'global'
// ============================================================================

resource communicationService 'Microsoft.Communication/communicationServices@2023-06-01-preview' = {
  name: communicationServiceName
  location: 'global'
  tags: tags
  properties: {
    dataLocation: 'Europe'
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('Communication Services endpoint')
output endpoint string = 'https://${communicationService.properties.hostName}'

@description('Communication Services resource ID')
output communicationServiceId string = communicationService.id

@description('Communication Services name')
output communicationServiceName string = communicationService.name
