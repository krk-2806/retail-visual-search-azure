# TRD: Azure Retail Visual Search Platform

## Architecture
Blob uploads in `raw-catalog` trigger a Python Azure Function. The Function calls Azure AI Vision for caption, tags, and embeddings, calls Custom Vision Prediction for retail category, applies the review gate, and uploads a document to Azure AI Search. Streamlit performs text and image-vector queries against the same index.

## Infrastructure
- `infra/main.bicep` creates the resource group, Storage, Key Vault, Azure AI multi-service account, Custom Vision Training and Prediction accounts, Azure AI Search, Application Insights, Linux Consumption plan, and Function App.
- `raw-catalog` is public-read for demo image-grid rendering; production should replace this with SAS, private CDN, or authenticated image proxying.
- Function App uses a system-assigned managed identity.
- Key Vault RBAC grants the Function identity `Key Vault Secrets User` (`4633458b-17de-408a-b874-0445c86b69e6`).
- Bicep stores generated service keys as Key Vault secrets for runtime lookup.

## Search Index
Index `retail-products` uses `productId` as the key and includes image URL, generated text, tags, category, confidence, review flag, and `imageVector`. Vectors use `Collection(Edm.Single)`, 1024 dimensions, HNSW, and cosine similarity.

## Code Standards
All Python scripts (Azure Functions, frontend, training) and Bicep templates must be written as the shortest possible executable code, omitting unnecessary inline comments and boilerplate.

## API Notes
- Analyze: `POST /computervision/imageanalysis:analyze?api-version=2024-02-01&features=caption,tags`
- Vectorize image: `POST /computervision/retrieval:vectorizeImage?api-version=2024-02-01&model-version=2023-04-15`
- Custom Vision prediction: `POST /customvision/v3.0/Prediction/{projectId}/classify/iterations/{publishedName}/image`
- Search vector query: `vectorQueries` against `imageVector`.

## Assumptions
- Target region is `Southeast Asia`, which supports Image Analysis 4.0 captions and multimodal embeddings.
- Both Custom Vision and the Azure AI Vision Image Analysis 4.0 API (used for vectorizeImage and captions) share a retirement date of September 25, 2028. Future migration paths will utilize Azure ML AutoML or Azure AI Foundry.
- Product categories come from training dataset folder names.
