import os, time
from pathlib import Path
from azure.cognitiveservices.vision.customvision.training import CustomVisionTrainingClient
from azure.cognitiveservices.vision.customvision.training.models import ImageFileCreateBatch, ImageFileCreateEntry
from azure.cognitiveservices.vision.customvision.training.models._models_py3 import CustomVisionErrorException
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient
from msrest.authentication import ApiKeyCredentials

DATA = Path(os.getenv("CUSTOM_VISION_DATA", "data/custom-vision"))
PUBLISHED = os.getenv("CUSTOM_VISION_PUBLISHED_NAME", "retail-classifier-v1")

def secret(name):
    k = name.upper().replace("-", "_")
    return os.getenv(k) or SecretClient(os.environ["KEY_VAULT_URL"], DefaultAzureCredential()).get_secret(name).value

client = CustomVisionTrainingClient(os.environ["CUSTOM_VISION_TRAINING_ENDPOINT"].rstrip("/"), ApiKeyCredentials(in_headers={"Training-key": secret("custom-vision-training-key")}))
domain = next(d for d in client.get_domains() if d.type == "Classification" and d.name == "General")
project = next((p for p in client.get_projects() if p.name == os.getenv("CUSTOM_VISION_PROJECT_NAME", "retail-products")), None) or client.create_project(os.getenv("CUSTOM_VISION_PROJECT_NAME", "retail-products"), domain_id=domain.id)
tags = {t.name: t for t in client.get_tags(project.id)}
uploaded = {}

def existing_count(tag):
    try:
        return len(client.get_tagged_images(project.id, tag_ids=[tag.id], take=256))
    except Exception:
        return 0

for folder in [p for p in DATA.iterdir() if p.is_dir()]:
    imgs = [p for p in folder.iterdir() if p.suffix.lower() in [".jpg", ".jpeg", ".png", ".bmp"]]
    if len(imgs) < 5: raise ValueError(f"{folder.name} needs at least 5 images")
    tag = tags.get(folder.name) or client.create_tag(project.id, folder.name)
    uploaded[folder.name] = existing_count(tag)
    for i in range(0, len(imgs), 64):
        batch = [ImageFileCreateEntry(name=p.name, contents=p.read_bytes(), tag_ids=[tag.id]) for p in imgs[i:i+64]]
        r = client.create_images_from_files(project.id, ImageFileCreateBatch(images=batch))
        bad = [f"{x.source_url}:{x.status}" for x in r.images if not str(x.status).startswith("OK")]
        uploaded[folder.name] += len(r.images) - len(bad)
        if bad: print(f"skipped {folder.name}: {bad}")
    uploaded[folder.name] = max(uploaded[folder.name], existing_count(tag))
    if uploaded[folder.name] < 5: raise RuntimeError(f"{folder.name} has only {uploaded[folder.name]} valid images")

try:
    iteration = client.train_project(project.id)
except CustomVisionErrorException as e:
    iterations = client.get_iterations(project.id)
    completed = [x for x in iterations if x.status == "Completed"]
    training = [x for x in iterations if x.status == "Training"]
    print(f"project={project.name} images={uploaded} iterations={[(x.name, x.status) for x in iterations]}")
    if training:
        iteration = training[0]
    elif completed:
        iteration = completed[0]
    else:
        raise
while iteration.status != "Completed":
    time.sleep(10)
    iteration = client.get_iteration(project.id, iteration.id)
client.publish_iteration(project.id, iteration.id, PUBLISHED, os.environ["CUSTOM_VISION_PREDICTION_RESOURCE_ID"])
print(f"{uploaded}\nCUSTOM_VISION_PROJECT_ID={project.id}\nCUSTOM_VISION_PUBLISHED_NAME={PUBLISHED}")
