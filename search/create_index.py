import os
from azure.core.credentials import AzureKeyCredential
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import *

def secret(name):
    k = name.upper().replace("-", "_")
    return os.getenv(k) or SecretClient(os.environ["KEY_VAULT_URL"], DefaultAzureCredential()).get_secret(name).value

fields = [
    SimpleField(name="productId", type=SearchFieldDataType.String, key=True, filterable=True),
    SearchableField(name="imageURL", type=SearchFieldDataType.String, retrievable=True),
    SearchableField(name="description", type=SearchFieldDataType.String, retrievable=True),
    SearchField(name="genericTags", type=SearchFieldDataType.Collection(SearchFieldDataType.String), searchable=True, filterable=True, facetable=True),
    SearchableField(name="customCategory", type=SearchFieldDataType.String, filterable=True, facetable=True, retrievable=True),
    SimpleField(name="confidenceScore", type=SearchFieldDataType.Double, filterable=True, sortable=True),
    SimpleField(name="needsReview", type=SearchFieldDataType.Boolean, filterable=True, facetable=True),
    SearchField(name="imageVector", type=SearchFieldDataType.Collection(SearchFieldDataType.Single), searchable=True, retrievable=False, vector_search_dimensions=1024, vector_search_profile_name="image-vector-profile"),
]

index = SearchIndex(
    name=os.getenv("SEARCH_INDEX", "retail-products"),
    fields=fields,
    vector_search=VectorSearch(
        algorithms=[HnswAlgorithmConfiguration(name="image-hnsw", parameters=HnswParameters(metric=VectorSearchAlgorithmMetric.COSINE))],
        profiles=[VectorSearchProfile(name="image-vector-profile", algorithm_configuration_name="image-hnsw")],
    ),
)

SearchIndexClient(os.environ["SEARCH_ENDPOINT"].rstrip("/"), AzureKeyCredential(secret("search-admin-key"))).create_or_update_index(index)
print(index.name)
