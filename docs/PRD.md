# PRD: Retail Visual Search and Automated Product Tagging

## Objective
Build a lightweight Azure demo where retail admins upload product images, automatically enrich them with AI metadata, and search the catalog by text or visual similarity.

## Users
- Catalog admin: uploads product images and verifies low-confidence tags.
- Merchandising user: searches visually similar products or keyword descriptions.

## Workflows
- Upload an image to Blob Storage container `raw-catalog`.
- Azure Function extracts caption, tags, image vector, and Custom Vision category.
- Azure AI Search stores the searchable product document.
- Streamlit UI supports keyword and uploaded-image visual search.
- Custom Vision training script reads `data/custom-vision/<category>/*.jpg`, trains, and publishes `retail-classifier-v1`.

## Success Criteria
- New image uploads produce indexed documents containing `productId`, `imageURL`, `description`, `genericTags`, `customCategory`, `confidenceScore`, `needsReview`, and `imageVector`.
- Confidence below `0.85` sets `needsReview` to `true`.
- Visual search returns nearest catalog images using cosine vector search.
- No keys are committed; cloud runtime retrieves secrets from Key Vault using managed identity.

## Constraints
- Region: `Southeast Asia`.
- Vector model: Azure AI Vision multimodal embeddings `2023-04-15`, 1024 dimensions.
- UI: local/admin Streamlit app with dark theme.
- Code: shortest practical executable Python/Bicep, avoiding unnecessary comments and boilerplate.
