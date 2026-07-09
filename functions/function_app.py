import logging, os, time, requests, azure.functions as func
from azure.core.credentials import AzureKeyCredential
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient
from azure.search.documents import SearchClient
from core import make_doc

app = func.FunctionApp()
_secrets = {}

def env(k): return os.environ[k]
def endpoint(k): return env(k).rstrip("/")

def secret(name):
    k = name.upper().replace("-", "_")
    if os.getenv(k): return os.getenv(k)
    if name not in _secrets:
        _secrets[name] = SecretClient(env("KEY_VAULT_URL"), DefaultAzureCredential()).get_secret(name).value
    return _secrets[name]

def post(url, key_name, data, header="Ocp-Apim-Subscription-Key"):
    for i in range(3):
        try:
            r = requests.post(url, headers={header: secret(key_name), "Content-Type": "application/octet-stream"}, data=data, timeout=45)
            r.raise_for_status()
            return r.json()
        except Exception:
            if i == 2: raise
            time.sleep(2 ** i)

def analyze(img):
    return post(f'{endpoint("VISION_ENDPOINT")}/computervision/imageanalysis:analyze?api-version=2024-02-01&features=caption,tags&language=en&gender-neutral-caption=true', "vision-key", img)

def vectorize(img):
    return post(f'{endpoint("VISION_ENDPOINT")}/computervision/retrieval:vectorizeImage?api-version=2024-02-01&model-version=2023-04-15', "vision-key", img)["vector"]

def classify(img):
    return post(f'{endpoint("CUSTOM_VISION_ENDPOINT")}/customvision/v3.0/Prediction/{env("CUSTOM_VISION_PROJECT_ID")}/classify/iterations/{env("CUSTOM_VISION_PUBLISHED_NAME")}/image', "custom-vision-prediction-key", img, "Prediction-Key")

def index(doc):
    SearchClient(endpoint("SEARCH_ENDPOINT"), env("SEARCH_INDEX"), AzureKeyCredential(secret("search-admin-key"))).merge_or_upload_documents([doc])

@app.blob_trigger(arg_name="blob", path="raw-catalog/{name}", connection="AzureWebJobsStorage")
def catalog_ingest(blob: func.InputStream):
    try:
        img, name = blob.read(), blob.name.split("raw-catalog/", 1)[-1]
        if not img or len(img) > 20 * 1024 * 1024: raise ValueError("image must be 1 byte to 20 MB")
        doc = make_doc(name, getattr(blob, "uri", ""), analyze(img), classify(img), vectorize(img))
        index(doc)
        logging.info("indexed %s review=%s", doc["productId"], doc["needsReview"])
    except Exception:
        logging.exception("catalog ingest failed")
        raise
