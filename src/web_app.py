"""
web_app.py
----------
Local Web Application for Electronics Specs Lookup:
Upload Image -> Normalize/Convert -> PaddleOCR -> GLiNER -> Google Custom Search API.

Run:
    .venv\Scripts\python.exe -m uvicorn src.web_app:app --host 127.0.0.1 --port 8000
Then open: http://127.0.0.1:8000
"""

import os

os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")

import json
import re
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
import pillow_heif
import requests
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from gliner import GLiNER
from paddleocr import PaddleOCR
from PIL import Image, ImageOps

pillow_heif.register_heif_opener()

# ─────────────────────────── CONFIG ───────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

WEB_DIR = PROJECT_ROOT / "web"
RUNS_DIR = PROJECT_ROOT / "outputs" / "web_runs"
RUNS_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".bmp", ".tiff", ".tif"}
GLINER_MODEL_NAME = "urchade/gliner_multi-v2.1"
GLINER_LABELS = ["brand", "product model", "product type"]
GLINER_THRESHOLD = 0.25

# Fallback regex to catch alphanumeric model codes if OCR splits 2-column labels
MODEL_REGEX = re.compile(r"\b(?=[A-Z0-9\-/()]*[A-Z])(?=[A-Z0-9\-/()]*\d)[A-Z0-9\-/()]{4,}\b")
NOISE_TOKENS = {"VNEEP", "ISO9001", "220V", "240V", "50HZ", "60HZ", "50-60HZ", "220-240V", "220VAC"}

# Global model instances (loaded once at startup)
MODELS = {"ocr": None, "gliner": None}
# ──────────────────────────────────────────────────────────────


def detect_paddle_device() -> str:
    try:
        import paddle
        if paddle.device.is_compiled_with_cuda() and paddle.device.cuda.device_count() > 0:
            return "gpu"
    except Exception:
        pass
    return "cpu"


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("[STARTUP] Loading PaddleOCR (lang='vi') ...")
    device = detect_paddle_device()
    MODELS["ocr"] = PaddleOCR(lang="vi", device=device, enable_mkldnn=False)
    print(f"[STARTUP] PaddleOCR ready on {device.upper()}.")

    print(f"[STARTUP] Loading GLiNER ({GLINER_MODEL_NAME}) ...")
    MODELS["gliner"] = GLiNER.from_pretrained(GLINER_MODEL_NAME)
    print("[STARTUP] GLiNER ready. Web server is listening!")
    yield
    MODELS.clear()


app = FastAPI(title="Tra Cứu Sản Phẩm Điện Tử (PaddleOCR + GLiNER)", lifespan=lifespan)
app.mount("/runs", StaticFiles(directory=str(RUNS_DIR)), name="runs")


def draw_ocr_boxes(image_bgr, polys, texts, scores):
    annotated = image_bgr.copy()
    for poly, text, conf in zip(polys, texts, scores):
        pts = [(int(p[0]), int(p[1])) for p in poly]
        for i in range(4):
            cv2.line(annotated, pts[i], pts[(i + 1) % 4], (0, 200, 0), 2)
        label = f"{str(text)[:28]} ({float(conf):.2f})"
        pos = (pts[0][0], max(pts[0][1] - 6, 12))
        cv2.putText(annotated, label, pos, cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 0), 1, cv2.LINE_AA)
    return annotated


def fallback_extract_entities(plain_text: str, existing: list[dict]) -> list[dict]:
    """Supplement GLiNER when 2-column OCR splits label/value across lines."""
    has_model = any(e["label"] == "product model" for e in existing)
    if has_model:
        return existing

    seen = {e["text"].lower() for e in existing}
    extra = list(existing)
    for line in plain_text.splitlines():
        up = line.strip().upper()
        if any(skip in up for skip in ("TCVN", "QCVN", "TCCS", "KWH", "BTU", "HOTLINE", "IMEI")):
            continue
        for m in MODEL_REGEX.findall(up):
            if m in NOISE_TOKENS or m.endswith(("W", "L", "KG", "HZ", "MM", "CM", "MAH")):
                continue
            if m.lower() not in seen:
                seen.add(m.lower())
                extra.append({"text": m, "label": "product model", "score": 0.5})
    return extra


def build_search_query(entities: list[dict]) -> str:
    """Build a clean Google search query prioritizing Brand + Model + Product Type."""
    brands, models, ptypes = [], [], []
    seen = set()

    for ent in sorted(entities, key=lambda x: x.get("score", 0.0), reverse=True):
        txt = ent.get("text", "").strip()
        lbl = ent.get("label", "").lower()
        key = txt.lower()
        if not txt or key in seen:
            continue
        seen.add(key)
        if lbl == "brand":
            brands.append(txt)
        elif lbl == "product model":
            models.append(txt)
        elif lbl == "product type":
            ptypes.append(txt)

    parts = brands[:1] + models[:2] + ptypes[:1]
    return " ".join(parts).strip()


def serper_google_search(query: str, api_key: str, num: int = 5) -> tuple[list[dict], str | None]:
    """Call Serper.dev Google Search API and return (results, error_message)."""
    if not api_key or api_key == "your_serper_api_key_here":
        return [], "Chưa cấu hình SERPER_API_KEY (hãy lấy key miễn phí tại https://serper.dev rồi điền vào .env hoặc ô Cấu hình trên web)."

    url = "https://google.serper.dev/search"
    headers = {"X-API-KEY": api_key, "Content-Type": "application/json"}
    payload = {"q": query, "gl": "vn", "hl": "vi", "num": num}

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=12)
        data = resp.json()
        if resp.status_code != 200:
            err_msg = data.get("message", f"HTTP {resp.status_code}")
            return [], f"Lỗi từ Serper Google Search API ({resp.status_code}): {err_msg}"

        organic = data.get("organic", [])
        if not organic:
            return [], f"Google không tìm thấy kết quả nào khớp với từ khóa: '{query}'."

        results = [
            {
                "title": item.get("title", ""),
                "link": item.get("link", ""),
                "displayLink": item.get("link", "").split("/")[2] if "://" in item.get("link", "") else "",
                "snippet": item.get("snippet", ""),
            }
            for item in organic[:num]
        ]
        return results, None
    except requests.Timeout:
        return [], "Kết nối tới Serper Google Search API bị quá thời gian (Timeout)."
    except Exception as e:
        return [], f"Lỗi kết nối Serper Google Search API: {e}"


def google_custom_search(query: str, api_key: str, cse_id: str, num: int = 5) -> tuple[list[dict], str | None]:
    """Call Google Custom Search JSON API and return (results, error_message)."""
    if not api_key or api_key == "your_google_api_key_here":
        return [], "Chưa cấu hình GOOGLE_API_KEY (hãy điền trong file .env hoặc ô Cấu hình Google API trên web)."
    if not cse_id or cse_id == "your_custom_search_engine_id_here":
        return [], "Chưa cấu hình GOOGLE_CSE_ID (Search Engine ID) trong .env hoặc ô Cấu hình Google API."

    url = "https://www.googleapis.com/customsearch/v1"
    params = {"key": api_key, "cx": cse_id, "q": query, "num": num}

    try:
        resp = requests.get(url, params=params, timeout=12)
        data = resp.json()
        if resp.status_code != 200:
            err_msg = data.get("error", {}).get("message", f"HTTP {resp.status_code}")
            return [], f"Lỗi từ Google Search API ({resp.status_code}): {err_msg}"

        items = data.get("items", [])
        if not items:
            return [], f"Google không tìm thấy kết quả nào khớp với từ khóa: '{query}'."

        results = [
            {
                "title": item.get("title", ""),
                "link": item.get("link", ""),
                "displayLink": item.get("displayLink", ""),
                "snippet": item.get("snippet", ""),
            }
            for item in items
        ]
        return results, None
    except requests.Timeout:
        return [], "Kết nối tới Google Search API bị quá thời gian (Timeout)."
    except Exception as e:
        return [], f"Lỗi kết nối Google Search API: {e}"


@app.get("/", response_class=HTMLResponse)
async def home():
    html_path = WEB_DIR / "index.html"
    return HTMLResponse(content=html_path.read_text(encoding="utf-8"))


@app.post("/api/lookup")
async def lookup_product(
    file: UploadFile = File(...),
    serper_api_key: str = Form(""),
    google_api_key: str = Form(""),
    google_cse_id: str = Form(""),
):
    # 1. Validate extension
    orig_name = file.filename or "upload.jpg"
    ext = Path(orig_name).suffix.lower()
    if ext not in ALLOWED_EXTS:
        return JSONResponse(
            status_code=400,
            content={
                "ok": False,
                "stage": "upload",
                "error": f"Định dạng '{ext}' không được hỗ trợ. Vui lòng chọn ảnh: {', '.join(sorted(ALLOWED_EXTS))}.",
            },
        )

    # Create run folder: outputs/web_runs/<timestamp>_<shortid>
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
    run_dir = RUNS_DIR / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    raw_path = run_dir / f"raw{ext}"
    processed_path = run_dir / "processed.jpg"
    annotated_path = run_dir / "annotated.jpg"
    ocr_txt_path = run_dir / "ocr_text.txt"
    kw_json_path = run_dir / "keywords.json"
    search_json_path = run_dir / "search_results.json"

    # Save raw uploaded bytes
    raw_bytes = await file.read()
    if not raw_bytes:
        return JSONResponse(
            status_code=400,
            content={"ok": False, "stage": "upload", "error": "File ảnh tải lên bị rỗng."},
        )
    raw_path.write_bytes(raw_bytes)

    # 2. Convert & normalize to standard RGB JPEG (preserving EXIF orientation)
    try:
        with Image.open(raw_path) as img:
            img = ImageOps.exif_transpose(img)
            if img.mode != "RGB":
                img = img.convert("RGB")
            img.save(processed_path, "JPEG", quality=95)
    except Exception as e:
        return JSONResponse(
            status_code=400,
            content={"ok": False, "stage": "convert", "error": f"Không thể đọc/chuyển đổi file ảnh (file có thể bị hỏng): {e}"},
        )

    # 3. Run PaddleOCR
    t_ocr0 = time.perf_counter()
    img_bytes = np.fromfile(str(processed_path), dtype=np.uint8)
    img_bgr = cv2.imdecode(img_bytes, cv2.IMREAD_COLOR)
    ocr_results = list(MODELS["ocr"].predict(img_bgr))
    ocr_ms = round((time.perf_counter() - t_ocr0) * 1000.0, 1)

    res0 = ocr_results[0] if ocr_results else {}
    texts = res0.get("rec_texts", []) if hasattr(res0, "get") else []
    scores = res0.get("rec_scores", []) if hasattr(res0, "get") else []
    polys = res0.get("rec_polys", []) if hasattr(res0, "get") else []

    plain_text = "\n".join(str(t).strip() for t in texts if str(t).strip())
    ocr_txt_path.write_text(plain_text, encoding="utf-8")

    # Save annotated image
    doc_pre = res0.get("doc_preprocessor_res", {}) if hasattr(res0, "get") else {}
    base_img = doc_pre.get("output_img") if isinstance(doc_pre, dict) and doc_pre.get("output_img") is not None else img_bgr
    annotated = draw_ocr_boxes(base_img, polys, texts, scores)
    ok_enc, buf = cv2.imencode(".jpg", annotated)
    if ok_enc:
        buf.tofile(str(annotated_path))

    if len(plain_text.strip()) < 3:
        return JSONResponse(
            status_code=200,
            content={
                "ok": False,
                "stage": "paddleocr",
                "run_id": run_id,
                "processed_url": f"/runs/{run_id}/processed.jpg",
                "annotated_url": f"/runs/{run_id}/annotated.jpg",
                "ocr_txt_path": str(ocr_txt_path),
                "plain_text": plain_text,
                "ocr_ms": ocr_ms,
                "error": "Ảnh quá mờ, lóa sáng hoặc không phát hiện được văn bản trên tem thông số.",
            },
        )

    # 4. Run GLiNER Keyword Extraction
    t_kw0 = time.perf_counter()
    raw_entities = MODELS["gliner"].predict_entities(plain_text, GLINER_LABELS, threshold=GLINER_THRESHOLD)
    kw_ms = round((time.perf_counter() - t_kw0) * 1000.0, 1)

    entities = [
        {
            "text": e.get("text", "").strip(),
            "label": e.get("label", ""),
            "score": round(float(e.get("score", 0.0)), 4),
        }
        for e in sorted(raw_entities, key=lambda x: x.get("score", 0.0), reverse=True)
        if e.get("text", "").strip()
    ]
    entities = fallback_extract_entities(plain_text, entities)
    search_query = build_search_query(entities)

    kw_payload = {"entities": entities, "search_query": search_query, "latency_ms": kw_ms}
    kw_json_path.write_text(json.dumps(kw_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    if not search_query:
        return JSONResponse(
            status_code=200,
            content={
                "ok": False,
                "stage": "gliner",
                "run_id": run_id,
                "processed_url": f"/runs/{run_id}/processed.jpg",
                "annotated_url": f"/runs/{run_id}/annotated.jpg",
                "ocr_txt_path": str(ocr_txt_path),
                "plain_text": plain_text,
                "ocr_ms": ocr_ms,
                "entities": entities,
                "search_query": "",
                "kw_ms": kw_ms,
                "error": "Đã đọc được chữ từ ảnh nhưng GLiNER không trích xuất được Tên hãng hoặc Mã sản phẩm rõ ràng.",
            },
        )

    # 5. Call Google Search API (prefer Serper.dev; fallback to Google CSE if provided)
    s_key = serper_api_key.strip() or os.getenv("SERPER_API_KEY", "").strip()
    if s_key and s_key != "your_serper_api_key_here":
        search_results, search_err = serper_google_search(search_query, s_key)
    else:
        api_key = google_api_key.strip() or os.getenv("GOOGLE_API_KEY", "").strip()
        cse_id = google_cse_id.strip() or os.getenv("GOOGLE_CSE_ID", "").strip()
        if api_key and api_key != "your_google_api_key_here" and cse_id and cse_id != "your_custom_search_engine_id_here":
            search_results, search_err = google_custom_search(search_query, api_key, cse_id)
        else:
            search_results, search_err = serper_google_search(search_query, "")

    search_payload = {"query": search_query, "results": search_results, "error": search_err}
    search_json_path.write_text(json.dumps(search_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    return JSONResponse(
        status_code=200,
        content={
            "ok": search_err is None,
            "stage": "google_search" if search_err else "done",
            "run_id": run_id,
            "processed_url": f"/runs/{run_id}/processed.jpg",
            "annotated_url": f"/runs/{run_id}/annotated.jpg",
            "ocr_txt_path": str(ocr_txt_path),
            "kw_json_path": str(kw_json_path),
            "plain_text": plain_text,
            "ocr_ms": ocr_ms,
            "entities": entities,
            "search_query": search_query,
            "kw_ms": kw_ms,
            "search_results": search_results,
            "error": search_err,
        },
    )
