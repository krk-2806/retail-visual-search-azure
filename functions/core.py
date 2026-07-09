import base64, os

def product_id(name):
    return base64.urlsafe_b64encode(name.encode()).decode().rstrip("=")

def parse_analysis(r):
    caption = r.get("captionResult") or r.get("caption") or {}
    return caption.get("text", ""), [t.get("name", "") for t in r.get("tagsResult", {}).get("values", []) if t.get("name")]

def parse_prediction(r):
    p = max(r.get("predictions", []), key=lambda x: x.get("probability", 0), default={})
    return p.get("tagName", "unknown"), float(p.get("probability", 0))

def make_doc(name, url, analysis, prediction, vector):
    cat, score = parse_prediction(prediction)
    desc, tags = parse_analysis(analysis)
    return {
        "productId": product_id(name),
        "imageURL": url,
        "description": desc,
        "genericTags": tags,
        "customCategory": cat,
        "confidenceScore": score,
        "needsReview": score < float(os.getenv("REVIEW_THRESHOLD", "0.85")),
        "imageVector": vector,
    }
