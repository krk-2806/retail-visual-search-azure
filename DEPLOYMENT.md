# Deployment Runbook

Run commands from the project root:

```powershell
cd "<project-root>"
.\.venv\Scripts\Activate.ps1
```

## 1. Tool Check
```powershell
py -3.11 --version
az version
az bicep version
func --version
```

## 2. Deploy Azure Infrastructure
```powershell
az login
az deployment sub validate --location southeastasia --template-file infra/main.bicep --parameters infra/main.parameters.example.json
$deploy = az deployment sub create --location southeastasia --template-file infra/main.bicep --parameters infra/main.parameters.example.json | ConvertFrom-Json
$deploy.properties.outputs
```

## 3. Set Local Environment
```powershell
$rg = $deploy.properties.outputs.resourceGroup.value
$functionApp = $deploy.properties.outputs.functionAppName.value
$env:KEY_VAULT_URL = $deploy.properties.outputs.keyVaultUrl.value
$env:VISION_ENDPOINT = $deploy.properties.outputs.visionEndpoint.value
$env:CUSTOM_VISION_ENDPOINT = $deploy.properties.outputs.customVisionEndpoint.value
$env:CUSTOM_VISION_TRAINING_ENDPOINT = $deploy.properties.outputs.customVisionTrainingEndpoint.value
$env:CUSTOM_VISION_PREDICTION_RESOURCE_ID = $deploy.properties.outputs.customVisionPredictionResourceId.value
$env:SEARCH_ENDPOINT = $deploy.properties.outputs.searchEndpoint.value
$env:SEARCH_INDEX = "retail-products"
$env:CUSTOM_VISION_PUBLISHED_NAME = "retail-classifier-v1"
$env:AZURE_STORAGE_CONNECTION_STRING = az functionapp config appsettings list -g $rg -n $functionApp --query "[?name=='AzureWebJobsStorage'].value | [0]" -o tsv
```

## 4. Key Vault Access
```powershell
$kvName = ([uri]$env:KEY_VAULT_URL).Host.Split(".")[0]
$userId = az ad signed-in-user show --query id -o tsv
$kvId = az keyvault show -g $rg -n $kvName --query id -o tsv
az role assignment create --assignee $userId --role "Key Vault Secrets User" --scope $kvId
```

Wait 2-5 minutes for RBAC propagation.

## 5. Search Index
```powershell
python -m pip install -r search/requirements.txt
python search/create_index.py
```

Expected output:

```text
retail-products
```

## 6. Kaggle Dataset Prep
Products-10K option:

```powershell
.\scripts\download_products10k.ps1
python training/prepare_products10k_dataset.py --classes 5 --limit 20
Get-ChildItem data/custom-vision -Directory | ForEach-Object { "$($_.Name): $((Get-ChildItem $_.FullName -File).Count) images" }
```

If Kaggle asks for authentication, run `kaggle auth login` or configure your Kaggle token, then retry. You may also need to open [Products-10K on Kaggle](https://www.kaggle.com/c/products-10k) and accept the competition/data rules.

Older Fashion Product Images Small option:

```powershell
python -m pip install kaggle
New-Item -ItemType Directory -Force data/kaggle
kaggle datasets download -d paramaggarwal/fashion-product-images-small -p data/kaggle --unzip
python training/prepare_kaggle_dataset.py --limit 30 --classes shoes,bags,shirts
Get-ChildItem data/custom-vision -Directory | ForEach-Object { "$($_.Name): $((Get-ChildItem $_.FullName -File).Count) images" }
```

## 7. Custom Vision Training
```powershell
python -m pip install -r training/requirements.txt
$env:CUSTOM_VISION_PROJECT_NAME = "retail-products-v2"
python training/train_custom_vision.py
```

Copy the printed project ID:

```powershell
$env:CUSTOM_VISION_PROJECT_ID = "<printed-project-id>"
az functionapp config appsettings set -g $rg -n $functionApp --settings CUSTOM_VISION_PROJECT_ID=$env:CUSTOM_VISION_PROJECT_ID AzureWebJobsFeatureFlags=EnableWorkerIndexing
```

## 8. Deploy Function
```powershell
cd functions
python -m pip install -r requirements.txt
func azure functionapp publish $functionApp --python
cd ..
az functionapp function list -g $rg -n $functionApp -o table
```

Confirm `catalog_ingest` is listed and enabled.

## 9. Catalog Upload
Bulk upload sample catalog images:

```powershell
.\scripts\upload_catalog_sample.ps1 -ResourceGroup $rg -LimitPerCategory 10
```

Or use the Streamlit UI after step 10. Uploaded images trigger the Function and usually appear in Search after 30-90 seconds.

## 10. Run Streamlit
```powershell
cd frontend
python -m pip install -r requirements.txt
streamlit run app.py
```

Open `http://localhost:8501`, then:
- Use **Catalog upload** for new product images.
- Search `shoes`, `shirts`, or `bags`.
- Use visual search by uploading another image.

## 11. Verify Indexing
```powershell
python search/query_index.py
```

If there are no new records, wait another minute and rerun.

## 12. Troubleshooting
`az functionapp log tail` may not be available for this Linux Consumption Function App. Use Application Insights instead:

```powershell
$appi = az monitor app-insights component list -g $rg --query "[0].appId" -o tsv
az monitor app-insights query --app $appi --analytics-query "traces | where timestamp > ago(1h) | order by timestamp desc | project timestamp, message, severityLevel | take 50" -o table
```

If Streamlit upload fails, set:

```powershell
$env:AZURE_STORAGE_CONNECTION_STRING = az functionapp config appsettings list -g $rg -n $functionApp --query "[?name=='AzureWebJobsStorage'].value | [0]" -o tsv
```

If the UI images are blurry, use higher-resolution catalog images. The Kaggle small dataset includes many `60x80` thumbnails.

## 13. Cleanup
```powershell
az group delete --name rg-retail-visual-search-dev --yes --no-wait
```
