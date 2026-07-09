import html
import os
import re
import time

import requests
import streamlit as st
from azure.core.credentials import AzureKeyCredential
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient
from azure.search.documents import SearchClient
from azure.search.documents.models import VectorizedQuery
from azure.storage.blob import BlobServiceClient, ContentSettings


st.set_page_config("Retail Visual Search", layout="wide", page_icon="R")

TYPES = ["jpg", "jpeg", "png", "gif", "bmp"]
MAX = 4 * 1024 * 1024

CSS = """
<style>
:root{
  --bg:#08090b;
  --panel:#101215;
  --panel-2:#15181c;
  --line:#262a30;
  --line-strong:#373d45;
  --text:#f2f4f7;
  --muted:#9aa3ad;
  --soft:#c8ced6;
  --accent:#77e3a1;
  --danger:#ff7b7b;
}
[data-testid="stAppViewContainer"]{
  background:var(--bg);
  color:var(--text);
}
[data-testid="stHeader"]{background:transparent}
[data-testid="stToolbar"]{right:1rem}
.block-container{
  max-width:1080px;
  padding:1.25rem 1.75rem 3rem;
}
[data-testid="stDeployButton"],
[data-testid="stDecoration"],
[data-testid="stStatusWidget"],
#MainMenu,
footer{
  display:none!important;
}
.title-row{
  display:flex;
  align-items:flex-end;
  justify-content:space-between;
  gap:1rem;
  margin-bottom:1.4rem;
}
.title-row h1{
  margin:0;
  color:var(--text);
  font-size:2rem;
  line-height:1.1;
  letter-spacing:0;
}
.title-row p{
  margin:.45rem 0 0;
  max-width:620px;
  color:var(--muted);
  font-size:.96rem;
}
.section-head{
  border:1px solid var(--line);
  border-radius:8px;
  background:var(--panel);
  padding:1rem;
  margin:.75rem 0 1rem;
}
.section-head span{
  display:block;
  color:var(--accent);
  font-size:.75rem;
  font-weight:700;
  text-transform:uppercase;
  letter-spacing:.08em;
}
.section-head h2{
  margin:.35rem 0 0;
  color:var(--text);
  font-size:1.25rem;
  line-height:1.25;
  letter-spacing:0;
}
.empty{
  border:1px dashed var(--line-strong);
  border-radius:8px;
  padding:1rem;
  color:var(--muted);
  background:#0c0e11;
}
.native-tag{
  display:inline-flex;
  max-width:100%;
  border:1px solid var(--line);
  border-radius:999px;
  padding:.3rem .55rem;
  margin:.65rem 0 .45rem;
  color:var(--soft);
  background:#0c0e11;
  font-size:.75rem;
  font-weight:650;
}
.result-count{
  display:inline-flex;
  margin:.35rem 0 .85rem;
  color:var(--muted);
  font-size:.86rem;
}
div[data-testid="stTabs"] [data-baseweb="tab-list"]{
  gap:.35rem;
  border-bottom:1px solid var(--line);
}
div[data-testid="stTabs"] [data-baseweb="tab"]{
  border-radius:8px 8px 0 0;
  color:var(--muted);
  padding:.65rem .9rem;
}
div[data-testid="stTabs"] [data-baseweb="tab"]:hover{
  background:var(--panel);
  color:var(--text);
}
div[data-testid="stTabs"] [aria-selected="true"]{
  background:var(--panel);
  color:var(--text);
  box-shadow:inset 0 -2px 0 var(--accent);
}
.stButton>button{
  min-height:2.6rem;
  border:1px solid var(--accent);
  border-radius:8px;
  background:var(--accent)!important;
  color:#07100b!important;
  font-weight:750;
}
.stButton>button:hover{
  border-color:#9cf0bb;
  background:#9cf0bb!important;
}
.stButton>button:disabled{
  border-color:var(--line)!important;
  background:var(--panel-2)!important;
  color:var(--muted)!important;
}
div[data-testid="stFileUploader"] section,
div[data-testid="stTextInput"] input{
  border-color:var(--line)!important;
  border-radius:8px!important;
  background:var(--panel)!important;
  color:var(--text)!important;
}
div[data-testid="stTextInput"] input:focus{
  border-color:var(--accent)!important;
  box-shadow:0 0 0 3px rgba(119,227,161,.12)!important;
}
[data-testid="stVerticalBlockBorderWrapper"]{
  border:1px solid var(--line)!important;
  border-radius:8px!important;
  background:var(--panel)!important;
  box-shadow:none!important;
}
[data-testid="stImage"] img{
  border-radius:8px;
  background:#0c0e11;
}
[data-testid="stMetric"]{
  border-top:1px solid var(--line);
  padding-top:.55rem;
}
[data-testid="stCaptionContainer"], .stCaption{
  color:var(--muted)!important;
}
@media(max-width:800px){
  .block-container{padding:1rem 1rem 2.5rem}
  .title-row{align-items:flex-start;flex-direction:column}
}
</style>
"""


def secret(name):
    key = name.upper().replace("-", "_")
    value = os.getenv(key)
    if value:
        return value
    vault_url = os.getenv("KEY_VAULT_URL")
    if not vault_url:
        raise RuntimeError(f"Set {key} or KEY_VAULT_URL.")
    return SecretClient(vault_url, DefaultAzureCredential()).get_secret(name).value


def storage_conn():
    return os.getenv("AZURE_STORAGE_CONNECTION_STRING") or secret("AzureWebJobsStorage")


def require_env(name):
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Set {name}.")
    return value


@st.cache_resource(show_spinner=False)
def cached_search_client(endpoint, index_name, key):
    return SearchClient(endpoint.rstrip("/"), index_name, AzureKeyCredential(key))


def search_client():
    return cached_search_client(
        require_env("SEARCH_ENDPOINT"),
        os.getenv("SEARCH_INDEX", "retail-products"),
        secret("search-admin-key"),
    )


def clean(value):
    return re.sub(r"[^a-zA-Z0-9._-]+", "-", value.strip()).strip("-").lower() or "uncategorized"


def upload_catalog(file, category):
    if file.size > MAX:
        raise ValueError("Image must be under 4 MB.")
    blob = f"{clean(category)}/{int(time.time())}-{clean(file.name)}"
    client = BlobServiceClient.from_connection_string(storage_conn()).get_blob_client("raw-catalog", blob)
    client.upload_blob(
        file.getvalue(),
        overwrite=False,
        content_settings=ContentSettings(content_type=file.type or "application/octet-stream"),
    )
    return blob


def post(url, img):
    response = requests.post(
        url,
        headers={
            "Ocp-Apim-Subscription-Key": secret("vision-key"),
            "Content-Type": "application/octet-stream",
        },
        data=img,
        timeout=45,
    )
    response.raise_for_status()
    return response.json()


def vectorize(img):
    if len(img) > MAX:
        raise ValueError("Visual search image must be under 4 MB.")
    endpoint = require_env("VISION_ENDPOINT").rstrip("/")
    url = f"{endpoint}/computervision/retrieval:vectorizeImage?api-version=2024-02-01&model-version=2023-04-15"
    return post(url, img)["vector"]


def render_empty(message):
    st.markdown(f'<div class="empty">{html.escape(message)}</div>', unsafe_allow_html=True)


def render_results(rows):
    if not rows:
        render_empty("No matching products.")
        return

    st.markdown(f'<div class="result-count">{len(rows)} products matched</div>', unsafe_allow_html=True)
    cols = st.columns(4)
    for index, row in enumerate(rows):
        with cols[index % 4]:
            with st.container(border=True):
                if row.get("imageURL"):
                    st.image(row["imageURL"], use_container_width=True)
                category = html.escape(str(row.get("customCategory") or "unknown"))
                st.markdown(f'<div class="native-tag">{category}</div>', unsafe_allow_html=True)
                st.caption(row.get("description") or "No description.")
                match_col, confidence_col = st.columns(2)
                match_col.metric("Match", f'{float(row.get("@search.score", 0)):.3f}')
                confidence_col.metric("Confidence", f'{float(row.get("confidenceScore", 0)):.2f}')
                if row.get("needsReview"):
                    st.warning("Needs review")


st.markdown(CSS, unsafe_allow_html=True)
st.markdown(
    """
    <div class="title-row">
      <div>
        <h1>Catalog workspace</h1>
        <p>Upload, search, and review product image metadata from one focused admin surface.</p>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_upload, tab_text, tab_visual = st.tabs(["Upload", "Keyword", "Visual"])

with tab_upload:
    st.markdown(
        '<div class="section-head"><span>Upload</span><h2>Add product image</h2></div>',
        unsafe_allow_html=True,
    )
    image_col, category_col = st.columns([2, 1])
    catalog_img = image_col.file_uploader("Product image", type=TYPES, key="catalog-upload")
    category = category_col.text_input("Category prefix", value="products")
    st.caption("JPG, JPEG, PNG, GIF, or BMP. Maximum size: 4 MB.")
    if catalog_img:
        st.image(catalog_img, width=220)
    if st.button("Upload to catalog", disabled=not catalog_img):
        try:
            with st.spinner("Uploading..."):
                blob = upload_catalog(catalog_img, category)
            st.success(f"Uploaded raw-catalog/{blob}.")
        except Exception as exc:
            st.error(f"Upload failed: {exc}")

with tab_text:
    st.markdown(
        '<div class="section-head"><span>Keyword</span><h2>Search catalog text</h2></div>',
        unsafe_allow_html=True,
    )
    query = st.text_input("Keyword", placeholder="shoes, bags, shirts")
    if not query:
        render_empty("Enter a keyword to search.")
    else:
        try:
            with st.spinner("Searching..."):
                rows = list(
                    search_client().search(
                        query,
                        search_fields=["description", "genericTags", "customCategory"],
                        top=16,
                        select=[
                            "imageURL",
                            "description",
                            "customCategory",
                            "confidenceScore",
                            "needsReview",
                        ],
                    )
                )
            render_results(rows)
        except Exception as exc:
            st.error(f"Keyword search failed: {exc}")

with tab_visual:
    st.markdown(
        '<div class="section-head"><span>Visual</span><h2>Find similar products</h2></div>',
        unsafe_allow_html=True,
    )
    img = st.file_uploader("Reference image", type=TYPES, key="visual-search")
    if not img:
        render_empty("Upload a reference image to search.")
    else:
        st.image(img, width=220)
        try:
            with st.spinner("Vectorizing..."):
                rows = list(
                    search_client().search(
                        search_text=None,
                        vector_queries=[
                            VectorizedQuery(
                                vector=vectorize(img.getvalue()),
                                k_nearest_neighbors=16,
                                fields="imageVector",
                            )
                        ],
                        select=[
                            "imageURL",
                            "description",
                            "customCategory",
                            "confidenceScore",
                            "needsReview",
                        ],
                    )
                )
            render_results(rows)
        except Exception as exc:
            st.error(f"Visual search failed: {exc}")
