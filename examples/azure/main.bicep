// Storage foundation only. Network paths and Unity Catalog grants are separate.
targetScope = 'resourceGroup'

@description('A supported Azure region shared by the storage account and access connector.')
param location string = resourceGroup().location

var suffix = uniqueString(resourceGroup().id, 'policy-reporting')
var reader = '2a2b9908-6ea1-4ae2-8e65-a410df84e7d1'
var contributor = 'ba92f5b4-2d11-453d-a403-e96b0029c9fe'
var delegator = 'db58b8e5-c6ad-4a2a-8342-4190687cbf4a'
var zones = [
  {
    name: 'landing'
    role: reader
  }
  {
    name: 'curated'
    role: contributor
  }
  {
    name: 'quarantine'
    role: contributor
  }
]

resource lake 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: 'policy${suffix}'
  location: location
  kind: 'StorageV2'
  sku: { name: 'Standard_LRS' }
  properties: {
    isHnsEnabled: true
    supportsHttpsTrafficOnly: true
    minimumTlsVersion: 'TLS1_2'
    allowBlobPublicAccess: false
    allowSharedKeyAccess: false
    publicNetworkAccess: 'Disabled'
    networkAcls: {
      defaultAction: 'Deny'
      bypass: 'None'
    }
  }
}

resource blobs 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  parent: lake
  name: 'default'
  properties: {}
}

resource containers 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = [for zone in zones: {
  parent: blobs
  name: zone.name
  properties: { publicAccess: 'None' }
}]

resource connector 'Microsoft.Databricks/accessConnectors@2024-05-01' = {
  name: 'reporting-${suffix}'
  location: location
  identity: { type: 'SystemAssigned' }
  properties: {}
}

// Unity Catalog needs account-level delegation when data grants are container-scoped.
resource delegation 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: lake
  name: guid(lake.id, connector.id, delegator)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', delegator)
    principalId: connector.identity.principalId
    principalType: 'ServicePrincipal'
  }
}

resource dataGrants 'Microsoft.Authorization/roleAssignments@2022-04-01' = [for (zone, i) in zones: {
  scope: containers[i]
  name: guid(containers[i].id, connector.id, zone.role)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', zone.role)
    principalId: connector.identity.principalId
    principalType: 'ServicePrincipal'
  }
}]

output accessConnectorId string = connector.id
output storageAccountName string = lake.name
