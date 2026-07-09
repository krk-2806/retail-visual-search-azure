# Submission Guide

## What To Submit
- GitHub repository URL containing this source code.
- Azure resource screenshots: resource group, Blob Storage container, Function App, Azure AI Search index, Key Vault, Azure AI Vision, and Custom Vision project.
- Demo screenshots: catalog upload, keyword search results, visual search results, and at least one indexed document in Azure AI Search.
- Short report or presentation using the sections below.
- Live frontend URL: https://rvsproj31921-ui.azurewebsites.net

## Demo Flow
1. Upload catalog images to the `raw-catalog` Blob Storage container.
2. Wait 30-90 seconds for the `catalog_ingest` Azure Function to run.
3. Confirm documents appear in the `retail-products` Azure AI Search index.
4. Open the Streamlit UI.
5. Search by keyword, for example `shoes`, `bags`, or `shirts`.
6. Upload a reference image in the Visual tab and show similar products.

## Custom Vision Metrics
Record the final Custom Vision performance here after training.

| Category | Precision | Recall | Notes |
| --- | ---: | ---: | --- |
| shoes | 1.0000 | 1.0000 | Strong result on the sample set; add more angles and colors for a stronger demo. |
| bags | 1.0000 | 0.8333 | Needs more varied backpacks/handbags because recall is lower than the other classes. |
| shirts | 1.0000 | 1.0000 | Strong result on the sample set; add more sleeve/style variety for production. |
| watches | 1.0000 | 1.0000 | Strong result on the sample set; add more lighting/background variety for production. |

Overall Custom Vision performance from Iteration 1: precision `1.0000`, recall `0.9583`.

## Responsible AI Note
This system may mis-tag products when images are blurry, poorly lit, partially visible, or underrepresented in the training set. To reduce harm from incorrect metadata, predictions below the confidence threshold are marked `needsReview=true` and should be checked by a human before tags go live. The training dataset should include diverse product colors, styles, camera angles, sizes, and category examples so the classifier does not perform well only on the most common product types. Categories with low recall need more training images before production use.

## Final Checklist
- [ ] No secrets, keys, connection strings, or `.env` files are committed.
- [ ] GitHub repo includes `README.md`, `DEPLOYMENT.md`, `docs/`, `frontend/`, `functions/`, `infra/`, `search/`, `training/`, and `scripts/`.
- [ ] Azure infrastructure deploys successfully from `infra/main.bicep`.
- [ ] Azure AI Search index `retail-products` exists.
- [ ] Custom Vision model is trained and published as `retail-classifier-v1`.
- [ ] Function App setting `CUSTOM_VISION_PROJECT_ID` is configured.
- [ ] Uploading an image triggers indexing.
- [ ] Keyword search and visual search both work in the Streamlit UI.
- [ ] Precision/recall table is filled with real Custom Vision results.
