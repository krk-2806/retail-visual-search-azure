import os
from azure.core.credentials import AzureKeyCredential
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient
from azure.search.documents import SearchClient

def secret(name):
    k = name.upper().replace("-", "_")
    return os.getenv(k) or SecretClient(os.environ["KEY_VAULT_URL"], DefaultAzureCredential()).get_secret(name).value

c = SearchClient(os.environ["SEARCH_ENDPOINT"].rstrip("/"), os.getenv("SEARCH_INDEX", "retail-products"), AzureKeyCredential(secret("search-admin-key")))
for r in c.search("*", top=10, select=["productId", "imageURL", "description", "customCategory", "confidenceScore", "needsReview"]):
    print({k: r.get(k) for k in ["productId", "description", "customCategory", "confidenceScore", "needsReview"]})
