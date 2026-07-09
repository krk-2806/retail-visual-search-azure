import os, sys
sys.path.append("functions")
from core import make_doc, parse_analysis, parse_prediction, product_id

def test_review_gate():
    d = make_doc("a.jpg", "u", {}, {"predictions": [{"tagName": "shoe", "probability": 0.84}]}, [0.1])
    assert d["needsReview"] is True
    d = make_doc("a.jpg", "u", {}, {"predictions": [{"tagName": "shoe", "probability": 0.85}]}, [0.1])
    assert d["needsReview"] is False

def test_parsing_defaults():
    assert parse_analysis({}) == ("", [])
    assert parse_prediction({}) == ("unknown", 0.0)
    assert parse_analysis({"captionResult": {"text": "red bag"}})[0] == "red bag"

def test_doc_shape():
    d = make_doc("x/y.png", "https://img", {"caption": {"text": "blue shirt"}, "tagsResult": {"values": [{"name": "shirt"}]}}, {"predictions": [{"tagName": "tops", "probability": 0.9}]}, [0.1, 0.2])
    assert set(["productId", "imageURL", "description", "genericTags", "customCategory", "confidenceScore", "needsReview", "imageVector"]) <= set(d)
    assert d["productId"] == product_id("x/y.png")
