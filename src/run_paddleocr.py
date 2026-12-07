"""
run_paddleocr.py
----------------
Run PaddleOCR on all images in data/raw_images/, draw bounding boxes,
measure latency, and export results to CSV (compatible with src/evaluate.py).

Usage:
    python src/run_paddleocr.py
    python src/run_paddleocr.py --image_dir path/to/images --lang vi
"""

import os

os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")

import re
import time
import argparse
import csv
from pathlib import Path

import cv2
import numpy as np
from paddleocr import PaddleOCR

# ─────────────────────────── CONFIG ───────────────────────────
PROJECT_ROOT   = Path(__file__).resolve().parent.parent
IMAGE_DIR      = PROJECT_ROOT / "data" / "raw_images"
ANNOTATED_DIR  = PROJECT_ROOT / "outputs" / "annotated_images_paddle"
REPORT_CSV     = PROJECT_ROOT / "outputs" / "reports" / "paddleocr_predictions.csv"

SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".jfif", ".bmp", ".tiff", ".tif", ".gif"}
DEFAULT_LANG   = "vi"

# Bounding box style (BGR color)
BOX_COLOR      = (0, 200, 0)   # Green
BOX_THICKNESS  = 2
FONT           = cv2.FONT_HERSHEY_SIMPLEX
FONT_SCALE     = 0.55
FONT_COLOR     = (0, 200, 0)
FONT_THICKNESS = 1
# ──────────────────────────────────────────────────────────────


def natural_sort_key(path: Path):
    """Sort filenames naturally (Ảnh 1, Ảnh 2, ..., Ảnh 10)."""
    parts = re.split(r"(\d+)", path.name)
    return [int(p) if p.isdigit() else p.lower() for p in parts]


def detect_device() -> str:
    """Detect CUDA GPU for PaddlePaddle. Returns 'gpu' or 'cpu'."""
    try:
        import paddle
        if paddle.device.is_compiled_with_cuda() and paddle.device.cuda.device_count() > 0:
            print("[GPU] Paddle CUDA GPU detected.")
            return "gpu"
    except Exception:
        pass
    print("[CPU] No CUDA GPU detected - using CPU (mkldnn disabled for stability).")
    return "cpu"


def draw_results(image, polys, texts, scores):
    """Draw bounding boxes and confidence labels onto the image."""
    for poly, text, conf in zip(polys, texts, scores):
        pts = [(int(p[0]), int(p[1])) for p in poly]
        for i in range(4):
            cv2.line(image, pts[i], pts[(i + 1) % 4], BOX_COLOR, BOX_THICKNESS)
        label = f"{str(text)[:30]} ({float(conf):.2f})"
        label_pos = (pts[0][0], max(pts[0][1] - 6, 10))
        cv2.putText(
            image, label, label_pos,
            FONT, FONT_SCALE, FONT_COLOR, FONT_THICKNESS, cv2.LINE_AA
        )
    return image


def run_ocr(image_dir: Path, lang: str) -> None:
    """Run PaddleOCR on all images, save annotated images and CSV results."""
    ANNOTATED_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_CSV.parent.mkdir(parents=True, exist_ok=True)

    device = detect_device()
    print(f"\n[INIT] Starting PaddleOCR | Language: {lang} | Device: {device}")
    ocr = PaddleOCR(lang=lang, device=device, enable_mkldnn=False)
    print("[INIT] PaddleOCR is ready.\n")

    image_files = sorted(
        [
            f for f in image_dir.iterdir()
            if f.is_file() and f.suffix.lower() in SUPPORTED_EXTS
        ],
        key=natural_sort_key,
    )

    if not image_files:
        print(f"[WARN] No images found in: {image_dir}")
        return

    print(f"[INFO] Total images: {len(image_files)}\n")
    sep = "-" * 95
    print(f"{'#':>4} | {'Image name':<35} | {'Latency (s)':>11} | {'Regions':>7} | Extracted text (preview)")
    print(sep)

    rows = []
    total_latency = 0.0

    for idx, img_path in enumerate(image_files, 1):
        img_bytes = np.fromfile(str(img_path), dtype=np.uint8)
        img_bgr = cv2.imdecode(img_bytes, cv2.IMREAD_COLOR)
        if img_bgr is None:
            print(f"[WARN] Cannot read image: {img_path.name} - skipping.")
            continue

        # ── MEASURE LATENCY ──
        t_start = time.perf_counter()
        results = list(ocr.predict(img_bgr))
        t_end = time.perf_counter()
        latency = round(t_end - t_start, 4)
        total_latency += latency

        res = results[0] if results else {}
        texts = res.get("rec_texts", []) if hasattr(res, "get") else []
        scores = res.get("rec_scores", []) if hasattr(res, "get") else []
        polys = res.get("rec_polys", []) if hasattr(res, "get") else []

        full_text = " ".join([str(t) for t in texts])
        num_regions = len(texts)
        summary = full_text[:45].replace("\n", " ")

        print(f"{idx:>4} | {img_path.name:<35} | {latency:>11.4f} | {num_regions:>7} | {summary}")

        # Use preprocessed image if orientation/dewarp changed dimensions, else original
        doc_pre = res.get("doc_preprocessor_res", {}) if hasattr(res, "get") else {}
        base_img = doc_pre.get("output_img") if isinstance(doc_pre, dict) and doc_pre.get("output_img") is not None else img_bgr.copy()
        annotated = draw_results(base_img.copy(), polys, texts, scores)

        out_path = ANNOTATED_DIR / f"annotated_{img_path.name}"
        ext = out_path.suffix if out_path.suffix else ".jpg"
        ok, buf = cv2.imencode(ext, annotated)
        if ok:
            buf.tofile(str(out_path))

        for text, conf in zip(texts, scores):
            rows.append({
                "image_name": img_path.name,
                "region_text": str(text),
                "confidence": round(float(conf), 4),
                "latency_s": latency,
                "full_text": full_text,
            })

        if not texts:
            rows.append({
                "image_name": img_path.name,
                "region_text": "",
                "confidence": 0.0,
                "latency_s": latency,
                "full_text": "",
            })

    # ── WRITE CSV ──
    if rows:
        fieldnames = ["image_name", "region_text", "confidence", "latency_s", "full_text"]
        with open(REPORT_CSV, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    avg_latency = total_latency / len(image_files) if image_files else 0
    print(sep)
    print(f"\n[DONE] Average latency : {avg_latency:.4f} s/image")
    print(f"[DONE] Annotated images: {ANNOTATED_DIR}")
    print(f"[DONE] Results CSV     : {REPORT_CSV}")
    print("\nNext step: python src/evaluate.py --pred outputs/reports/paddleocr_predictions.csv --tool PaddleOCR")


def main():
    parser = argparse.ArgumentParser(
        description="Run PaddleOCR on all images in a folder."
    )
    parser.add_argument(
        "--image_dir", type=str, default=str(IMAGE_DIR),
        help=f"Input image folder (default: {IMAGE_DIR})",
    )
    parser.add_argument(
        "--lang", type=str, default=DEFAULT_LANG,
        help="PaddleOCR language code (default: vi)",
    )
    args = parser.parse_args()

    run_ocr(Path(args.image_dir), args.lang)


if __name__ == "__main__":
    main()
