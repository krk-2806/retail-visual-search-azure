param location string
@minLength(3)
param namePrefix string
param searchSku string
param aiSku string
param functionRuntime string
param functionVersion string
param kvRoleId string

var storageName = take(replace('${namePrefix}st', '-', ''), 24)
var keyVaultName = take('${namePrefix}-kv', 24)
var appName = '${namePrefix}-fn'
var searchName = '${namePrefix}-srch'
var aiName = '${namePrefix}-ai'
var cvTrainName = '${namePrefix}-cvtrain'
var cvPredName = '${namePrefix}-cvpred'

resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: storageName
  location: location
  sku: { name: 'Standard_LRS' }
  kind: 'StorageV2'
  properties: { allowBlobPublicAccess: true, minimumTlsVersion: 'TLS1_2' }
}

resource blob 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  name: 'default'
  parent: storage
}

resource raw 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  name: 'raw-catalog'
  parent: blob
  properties: { publicAccess: 'Blob' }
}

resource kv 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: keyVaultName
  location: location
  properties: {
    tenantId: tenant().tenantId
    sku: { family: 'A', name: 'standard' }
    enableRbacAuthorization: true
    enableSoftDelete: true
  }
}

resource ai 'Microsoft.CognitiveServices/accounts@2024-10-01' = {
  name: aiName
  location: location
  kind: 'CognitiveServices'
  sku: { name: aiSku }
  properties: { publicNetworkAccess: 'Enabled' }
}

resource cvTrain 'Microsoft.CognitiveServices/accounts@2024-10-01' = {
  name: cvTrainName
  location: location
  kind: 'CustomVision.Training'
  sku: { name: aiSku }
  properties: { publicNetworkAccess: 'Enabled' }
}

resource cvPred 'Microsoft.CognitiveServices/accounts@2024-10-01' = {
  name: cvPredName
  location: location
  kind: 'CustomVision.Prediction'
  sku: { name: aiSku }
  properties: { publicNetworkAccess: 'Enabled' }
}

resource search 'Microsoft.Search/searchServices@2024-06-01-preview' = {
  name: searchName
  location: location
  sku: { name: searchSku }
  properties: { replicaCount: 1, partitionCount: 1, hostingMode: 'default', publicNetworkAccess: 'enabled' }
}

resource plan 'Microsoft.Web/serverfarms@2023-12-01' = {
  name: '${namePrefix}-plan'
  location: location
  sku: { name: 'Y1', tier: 'Dynamic' }
  properties: { reserved: true }
}

resource insights 'Microsoft.Insights/components@2020-02-02' = {
  name: '${namePrefix}-appi'
  location: location
  kind: 'web'
  properties: { Application_Type: 'web' }
}

resource fn 'Microsoft.Web/sites@2023-12-01' = {
  name: appName
  location: location
  kind: 'functionapp,linux'
  identity: { type: 'SystemAssigned' }
  properties: {
    serverFarmId: plan.id
    siteConfig: {
      linuxFxVersion: '${toUpper(functionRuntime)}|${functionVersion}'
      appSettings: [
        { name: 'AzureWebJobsStorage', value: 'DefaultEndpointsProtocol=https;AccountName=${storage.name};AccountKey=${storage.listKeys().keys[0].value};EndpointSuffix=${environment().suffixes.storage}' }
        { name: 'FUNCTIONS_EXTENSION_VERSION', value: '~4' }
        { name: 'FUNCTIONS_WORKER_RUNTIME', value: functionRuntime }
        { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: insights.properties.ConnectionString }
        { name: 'KEY_VAULT_URL', value: kv.properties.vaultUri }
        { name: 'VISION_ENDPOINT', value: ai.properties.endpoint }
        { name: 'CUSTOM_VISION_ENDPOINT', value: cvPred.properties.endpoint }
        { name: 'SEARCH_ENDPOINT', value: 'https://${search.name}.search.windows.net' }
        { name: 'SEARCH_INDEX', value: 'retail-products' }
        { name: 'CUSTOM_VISION_PUBLISHED_NAME', value: 'retail-classifier-v1' }
      ]
    }
    httpsOnly: true
  }
}

resource kvRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(kv.id, fn.name, kvRoleId)
  scope: kv
  properties: { roleDefinitionId: kvRoleId, principalId: fn.identity.principalId, principalType: 'ServicePrincipal' }
}

resource visionKey 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  name: 'vision-key'
  parent: kv
  properties: { value: ai.listKeys().key1 }
}

resource cvTrainKey 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  name: 'custom-vision-training-key'
  parent: kv
  properties: { value: cvTrain.listKeys().key1 }
}

resource cvPredKey 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  name: 'custom-vision-prediction-key'
  parent: kv
  properties: { value: cvPred.listKeys().key1 }
}

resource searchKey 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  name: 'search-admin-key'
  parent: kv
  properties: { value: search.listAdminKeys().primaryKey }
}

resource storageConn 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  name: 'AzureWebJobsStorage'
  parent: kv
  properties: { value: 'DefaultEndpointsProtocol=https;AccountName=${storage.name};AccountKey=${storage.listKeys().keys[0].value};EndpointSuffix=${environment().suffixes.storage}' }
}

output keyVaultUrl string = kv.properties.vaultUri
output visionEndpoint string = ai.properties.endpoint
output customVisionEndpoint string = cvPred.properties.endpoint
output customVisionTrainingEndpoint string = cvTrain.properties.endpoint
output customVisionPredictionResourceId string = cvPred.id
output searchEndpoint string = 'https://${search.name}.search.windows.net'
output functionAppName string = fn.name
