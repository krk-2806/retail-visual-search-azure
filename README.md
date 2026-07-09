# Retail Visual Search and Automated Product Tagging

Azure-native retail image ingestion, automated tagging, vector indexing, and visual search.

## What This Builds
- Azure Blob Storage container `raw-catalog` for product image uploads.
- Python 3.11 Azure Function triggered by new blobs.
- Azure AI Vision Image Analysis 4.0 captions/tags and multimodal embeddings.
- Azure Custom Vision classifier training and prediction workflow.
- Azure AI Search vector index with cosine HNSW search.
- Local Streamlit dark-theme admin UI for catalog upload, keyword search, and reverse-image search.

## Quick Start
Use [DEPLOYMENT.md](DEPLOYMENT.md) for the tested end-to-end setup commands.
Use [docs/SUBMISSION_GUIDE.md](docs/SUBMISSION_GUIDE.md) for the final screenshots, metrics, and Responsible AI checklist.

## Live Demo
Frontend: https://rvsproj31921-ui.azurewebsites.net

## Useful Commands
```powershell
python search/create_index.py
.\scripts\download_products10k.ps1
python training/prepare_products10k_dataset.py --classes 5 --limit 20
python training/train_custom_vision.py
.\scripts\upload_catalog_sample.ps1 -ResourceGroup $rg -LimitPerCategory 10
cd frontend
streamlit run app.py
```

## Cleanup
```powershell
az group delete --name rg-retail-visual-search-dev --yes --no-wait
```

## Notes
Both Custom Vision and Azure AI Vision Image Analysis 4.0 APIs used here have a retirement date of September 25, 2028. Future migration paths are Azure ML AutoML or Azure AI Foundry.
