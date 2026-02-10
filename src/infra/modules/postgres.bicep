// CI-MAS PostgreSQL Flexible Server Module
// Deploys Azure PostgreSQL with pgvector extension for signal embeddings

// ============================================================================
// Parameters
// ============================================================================

@description('Azure region')
param location string

@description('Resource name suffix')
param resourceSuffix string

@description('Resource tags')
param tags object

@description('Deployment environment')
param environment string

@description('PostgreSQL administrator login')
@secure()
param administratorLogin string

@description('PostgreSQL administrator password')
@secure()
param administratorPassword string

// ============================================================================
// Variables
// ============================================================================

var serverName = 'psql-${resourceSuffix}'
var databaseName = 'cimas_${environment}'

// SKU configuration per environment
var skuName = environment == 'prod' ? 'Standard_D4ds_v5' : 'Standard_B2ms'
var skuTier = environment == 'prod' ? 'GeneralPurpose' : 'Burstable'
var storageSizeGB = environment == 'prod' ? 128 : 32
var backupRetentionDays = environment == 'prod' ? 35 : 7
var highAvailabilityMode = environment == 'prod' ? 'ZoneRedundant' : 'Disabled'

// ============================================================================
// PostgreSQL Flexible Server
// ============================================================================

resource postgresServer 'Microsoft.DBforPostgreSQL/flexibleServers@2023-12-01-preview' = {
  name: serverName
  location: location
  tags: tags
  sku: {
    name: skuName
    tier: skuTier
  }
  properties: {
    version: '16'
    administratorLogin: administratorLogin
    administratorLoginPassword: administratorPassword
    storage: {
      storageSizeGB: storageSizeGB
      autoGrow: 'Enabled'
    }
    backup: {
      backupRetentionDays: backupRetentionDays
      geoRedundantBackup: environment == 'prod' ? 'Enabled' : 'Disabled'
    }
    highAvailability: {
      mode: highAvailabilityMode
    }
    maintenanceWindow: {
      customWindow: 'Enabled'
      dayOfWeek: 0
      startHour: 2
      startMinute: 0
    }
  }
}

// ============================================================================
// Database
// ============================================================================

resource database 'Microsoft.DBforPostgreSQL/flexibleServers/databases@2023-12-01-preview' = {
  parent: postgresServer
  name: databaseName
  properties: {
    charset: 'UTF8'
    collation: 'en_US.utf8'
  }
}

// ============================================================================
// Firewall Rule — Allow Azure Services
// ============================================================================

resource firewallAllowAzure 'Microsoft.DBforPostgreSQL/flexibleServers/firewallRules@2023-12-01-preview' = {
  parent: postgresServer
  name: 'AllowAzureServices'
  properties: {
    startIpAddress: '0.0.0.0'
    endIpAddress: '0.0.0.0'
  }
}

// ============================================================================
// Server Configuration — Enable pgvector Extension
// ============================================================================

resource pgvectorExtension 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2023-12-01-preview' = {
  parent: postgresServer
  name: 'azure.extensions'
  properties: {
    value: 'VECTOR,UUID-OSSP'
    source: 'user-override'
  }
}

// ============================================================================
// Server Configuration — Performance Tuning
// ============================================================================

resource sharedPreloadLibraries 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2023-12-01-preview' = {
  parent: postgresServer
  name: 'shared_preload_libraries'
  properties: {
    value: 'pg_stat_statements'
    source: 'user-override'
  }
}

resource logMinDurationStatement 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2023-12-01-preview' = {
  parent: postgresServer
  name: 'log_min_duration_statement'
  properties: {
    value: environment == 'prod' ? '1000' : '500'
    source: 'user-override'
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('PostgreSQL server FQDN')
output fqdn string = postgresServer.properties.fullyQualifiedDomainName

@description('PostgreSQL server name')
output serverName string = postgresServer.name

@description('Database name')
output databaseName string = database.name

@description('PostgreSQL server resource ID')
output serverId string = postgresServer.id
