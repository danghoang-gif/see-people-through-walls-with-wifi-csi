from __future__ import annotations

import io
import os
from typing import Dict, List, Optional
from urllib.parse import quote_plus

try:
    import numpy as np
except ImportError:  # pragma: no cover - optional dependency
    np = None

try:
    import requests
except ImportError:  # pragma: no cover - optional dependency
    requests = None

try:
    from bs4 import BeautifulSoup
except ImportError:  # pragma: no cover - optional dependency
    BeautifulSoup = None

try:
    from PIL import Image
except ImportError:  # pragma: no cover - optional dependency
    Image = None

try:
    import streamlit as st
except ImportError:  # pragma: no cover - optional dependency
    st = None


HF_IMAGE_MODEL_URL = os.getenv(
    "HF_IMAGE_MODEL_URL",
    "https://api-inference.huggingface.co/models/google/vit-base-patch16-224",
)
HF_API_TOKEN = os.getenv("HF_API_TOKEN", "").strip()


def build_web_query(label: str) -> str:
    """Create a simple search query for the detected object."""
    return f"what is {label}".strip()


def format_search_results(results: List[Dict[str, str]]) -> str:
    """Render search results as a human-readable text block."""
    if not results:
        return "Không có kết quả tra cứu nào được tìm thấy."

    lines: List[str] = []
    for index, result in enumerate(results, start=1):
        title = result.get("title", "Không có tiêu đề")
        href = result.get("href", "")
        body = result.get("body", "")
        lines.append(f"{index}. {title}\n   {href}\n   {body}")
    return "\n\n".join(lines)


def search_web(query: str, max_results: int = 5) -> List[Dict[str, str]]:
    """Search the web for a query using DuckDuckGo HTML search."""
    if requests is None or BeautifulSoup is None:
        return [
            {
                "title": "Search unavailable",
                "href": f"https://duckduckgo.com/?q={quote_plus(query)}",
                "body": "Install requests and beautifulsoup4 to fetch live results.",
            }
        ]

    try:
        response = requests.get(
            "https://duckduckgo.com/html/",
            params={"q": query, "kl": "vi-vn"},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=10,
        )
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

        results: List[Dict[str, str]] = []
        for item in soup.select(".result__body")[:max_results]:
            title_tag = item.select_one(".result__a")
            snippet_tag = item.select_one(".result__snippet")
            title = title_tag.get_text(" ", strip=True) if title_tag else ""
            href = title_tag.get("href", "") if title_tag else ""
            body = snippet_tag.get_text(" ", strip=True) if snippet_tag else ""
            if title:
                results.append({"title": title, "href": href, "body": body})

        if results:
            return results
    except Exception:
        pass

    return [
        {
            "title": "Search fallback",
            "href": f"https://duckduckgo.com/?q={quote_plus(query)}",
            "body": "Không thể lấy kết quả trực tiếp lúc này, bạn có thể mở liên kết tìm kiếm thủ công.",
        }
    ]


def classify_image(image_bytes: bytes) -> Optional[Dict[str, object]]:
    """Classify an uploaded image with a hosted Hugging Face model."""
    if Image is None:
        return {"label": "unknown", "score": 0.0, "error": "Pillow is not installed."}
    if requests is None:
        return {"label": "unknown", "score": 0.0, "error": "requests is not installed."}

    try:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG")
        payload = buffer.getvalue()
    except Exception as exc:  # pragma: no cover - image decoding issue
        return {"label": "unknown", "score": 0.0, "error": f"Cannot read image: {exc}"}

    headers = {}
    if HF_API_TOKEN:
        headers["Authorization"] = f"Bearer {HF_API_TOKEN}"

    try:
        response = requests.post(HF_IMAGE_MODEL_URL, headers=headers, data=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        if isinstance(data, list) and data:
            top = data[0]
            if isinstance(top, dict):
                label = str(top.get("label", "unknown"))
                score = float(top.get("score", 0.0))
                return {"label": label, "score": round(score, 4)}
        if isinstance(data, dict) and data.get("error"):
            return {"label": "unknown", "score": 0.0, "error": data["error"]}
    except requests.exceptions.Timeout as exc:  # pragma: no cover - network/model issue
        return {"label": "unknown", "score": 0.0, "error": "Nhận diện thất bại do máy chủ phản hồi chậm. Vui lòng thử lại sau."}
    except requests.exceptions.ConnectionError as exc:  # pragma: no cover - network/model issue
        return {"label": "unknown", "score": 0.0, "error": "Nhận diện thất bại vì không thể kết nối tới dịch vụ trực tuyến. Vui lòng kiểm tra mạng hoặc thử lại sau."}
    except Exception as exc:  # pragma: no cover - network/model issue
        return {"label": "unknown", "score": 0.0, "error": f"Nhận diện thất bại: {exc}"}

    return {"label": "unknown", "score": 0.0, "error": "No classification result returned."}


def main() -> None:
    if st is None:
        raise SystemExit("streamlit is not installed. Run: pip install -r requirements.txt")

    st.set_page_config(page_title="Image Lookup", page_icon="🖼️")
    st.title("📷 Ứng dụng nhận diện đối tượng trong ảnh")
    st.write("Bạn có thể tải nhiều ảnh cùng lúc hoặc dùng camera để chụp ảnh trực tiếp rồi tra cứu thông tin trên web.")

    mode = st.radio("Chọn chế độ", ["Tải ảnh từ máy", "Chụp bằng camera"], horizontal=True)

    if mode == "Tải ảnh từ máy":
        uploaded_files = st.file_uploader(
            "Chọn một hoặc nhiều ảnh",
            type=["png", "jpg", "jpeg", "webp"],
            accept_multiple_files=True,
        )
        if not uploaded_files:
            st.info("Hãy chọn ít nhất một ảnh để bắt đầu.")
            return
        items = uploaded_files
    else:
        st.info("Camera chỉ hoạt động tốt nhất trên trình duyệt hỗ trợ. Nếu không có camera, hãy dùng chế độ tải ảnh từ máy.")
        picture = st.camera_input("Chụp ảnh")
        if picture is None:
            st.info("Hãy chụp một ảnh để bắt đầu.")
            return
        items = [picture]

    for uploaded_file in items:
        st.subheader(f"Ảnh: {getattr(uploaded_file, 'name', 'camera')}")
        image_bytes = uploaded_file.getvalue() if hasattr(uploaded_file, "getvalue") else uploaded_file.read()
        with st.spinner("Đang phân loại ảnh..."):
            prediction = classify_image(image_bytes)

        if not prediction:
            st.error("Không thể xử lý ảnh.")
            continue

        if isinstance(prediction, dict) and prediction.get("error"):
            st.warning(f"Nhận diện gặp lỗi: {prediction['error']}")
            manual_label = st.text_input(f"Nhập tên đối tượng cho {getattr(uploaded_file, 'name', 'camera')}", key=f"manual_{id(uploaded_file)}")
            if manual_label:
                label = manual_label.strip()
            else:
                continue
        else:
            label = str(prediction.get("label", "unknown"))
            score = float(prediction.get("score", 0.0))
            st.success(f"Kết quả nhận diện: {label} ({score * 100:.1f}%)")

        query = build_web_query(label)
        st.write(f"Câu truy vấn tra cứu: {query}")

        with st.spinner("Đang tra cứu thông tin trên web..."):
            results = search_web(query)

        st.subheader("Kết quả tra cứu")
        st.code(format_search_results(results), language="text")

        if results:
            st.markdown("### Liên kết gợi ý")
            for result in results:
                st.markdown(f"- [{result.get('title', 'Kết quả')}]({result.get('href', 'https://duckduckgo.com/')})")


if __name__ == "__main__":
    main()
