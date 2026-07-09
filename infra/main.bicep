targetScope = 'subscription'

param env string = 'dev'
param location string = 'southeastasia'
@minLength(3)
param namePrefix string = 'rvs${uniqueString(subscription().id, env)}'
param searchSku string = 'basic'
param aiSku string = 'S0'
param functionRuntime string = 'python'
param functionVersion string = '3.11'

var rgName = 'rg-retail-visual-search-${env}'
var kvRoleId = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '4633458b-17de-408a-b874-0445c86b69e6')

resource rg 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: rgName
  location: location
}

module app './modules/app.bicep' = {
  name: 'retail-visual-search'
  scope: rg
  params: {
    location: location
    namePrefix: namePrefix
    searchSku: searchSku
    aiSku: aiSku
    functionRuntime: functionRuntime
    functionVersion: functionVersion
    kvRoleId: kvRoleId
  }
}

output resourceGroup string = rg.name
output keyVaultUrl string = app.outputs.keyVaultUrl
output visionEndpoint string = app.outputs.visionEndpoint
output customVisionEndpoint string = app.outputs.customVisionEndpoint
output customVisionTrainingEndpoint string = app.outputs.customVisionTrainingEndpoint
output customVisionPredictionResourceId string = app.outputs.customVisionPredictionResourceId
output searchEndpoint string = app.outputs.searchEndpoint
output functionAppName string = app.outputs.functionAppName
