import importlib.util
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

spec = importlib.util.spec_from_file_location("image_lookup_app", SRC / "image_lookup_app.py")
image_lookup_app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(image_lookup_app)


def test_build_web_query_uses_label():
    assert image_lookup_app.build_web_query("dog") == "what is dog"


def test_format_search_results_adds_headers():
    results = [
        {"title": "Dog", "href": "https://example.com/dog", "body": "A domesticated animal."}
    ]
    formatted = image_lookup_app.format_search_results(results)
    assert "Dog" in formatted
    assert "https://example.com/dog" in formatted


def test_classify_image_returns_friendly_error_on_dns_failure(monkeypatch):
    def raise_dns_error(*args, **kwargs):
        raise requests.exceptions.ConnectionError("NameResolutionError")

    monkeypatch.setattr(image_lookup_app.requests, "post", raise_dns_error)

    result = image_lookup_app.classify_image(b"fake-image-bytes")

    assert result["label"] == "unknown"
    assert "không thể kết nối" in result["error"].lower()
