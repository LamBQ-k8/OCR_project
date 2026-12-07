"""
run_easyocr.py
--------------
Run EasyOCR on all images in data/raw_images/, draw bounding boxes,
measure latency, and export results to CSV.

Usage:
    python src/run_easyocr.py
    python src/run_easyocr.py --image_dir path/to/images --lang vi en
"""

import os
import time
import argparse
import csv
from pathlib import Path

import cv2
import numpy as np
import easyocr

# ─────────────────────────── CONFIG ───────────────────────────
PROJECT_ROOT    = Path(__file__).resolve().parent.parent
IMAGE_DIR       = PROJECT_ROOT / "data" / "raw_images"
ANNOTATED_DIR   = PROJECT_ROOT / "outputs" / "annotated_images"
REPORT_CSV      = PROJECT_ROOT / "outputs" / "reports" / "easyocr_predictions.csv"

SUPPORTED_EXTS  = {".jpg", ".jpeg", ".png", ".webp", ".jfif", ".bmp", ".tiff", ".tif", ".gif"}
DEFAULT_LANGS   = ["vi", "en"]

# Bounding box style (BGR color)
BOX_COLOR       = (0, 200, 0)   # Green
BOX_THICKNESS   = 2
FONT            = cv2.FONT_HERSHEY_SIMPLEX
FONT_SCALE      = 0.55
FONT_COLOR      = (0, 200, 0)
FONT_THICKNESS  = 1
# ──────────────────────────────────────────────────────────────


def detect_device() -> bool:
    """Detect CUDA GPU. Returns True if available."""
    try:
        import torch
        if torch.cuda.is_available():
            print(f"[GPU] CUDA available: {torch.cuda.get_device_name(0)}")
            return True
    except ImportError:
        pass
    print("[CPU] No CUDA GPU detected - using CPU.")
    return False


def draw_results(image, results):
    """Draw bounding boxes and confidence labels onto the image."""
    for bbox, text, confidence in results:
        pts = [(int(p[0]), int(p[1])) for p in bbox]
        for i in range(4):
            cv2.line(image, pts[i], pts[(i + 1) % 4], BOX_COLOR, BOX_THICKNESS)
        label = f"{text[:30]} ({confidence:.2f})"
        label_pos = (pts[0][0], max(pts[0][1] - 6, 10))
        cv2.putText(
            image, label, label_pos,
            FONT, FONT_SCALE, FONT_COLOR, FONT_THICKNESS, cv2.LINE_AA
        )
    return image


def run_ocr(image_dir: Path, langs: list) -> None:
    """Run EasyOCR on all images, save annotated images and CSV results."""
    ANNOTATED_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_CSV.parent.mkdir(parents=True, exist_ok=True)

    # Initialize reader
    use_gpu = detect_device()
    print(f"\n[INIT] Starting EasyOCR | Languages: {langs} | GPU={use_gpu}")
    reader = easyocr.Reader(langs, gpu=use_gpu)
    print("[INIT] EasyOCR is ready.\n")

    # Get image list
    image_files = sorted([
        f for f in image_dir.iterdir()
        if f.is_file() and f.suffix.lower() in {ext.lower() for ext in SUPPORTED_EXTS}
    ])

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

        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

        # ── MEASURE LATENCY ──
        t_start = time.perf_counter()
        results = reader.readtext(img_rgb)
        t_end   = time.perf_counter()
        latency = round(t_end - t_start, 4)
        total_latency += latency

        full_text   = " ".join([r[1] for r in results])
        num_regions = len(results)
        summary     = full_text[:45].replace("\n", " ")

        print(f"{idx:>4} | {img_path.name:<35} | {latency:>11.4f} | {num_regions:>7} | {summary}")

        # Draw bounding boxes and save annotated image (Unicode-safe)
        annotated = draw_results(img_bgr.copy(), results)
        out_path  = ANNOTATED_DIR / f"annotated_{img_path.name}"
        ext = out_path.suffix if out_path.suffix else ".jpg"
        ok, buf = cv2.imencode(ext, annotated)
        if ok:
            buf.tofile(str(out_path))

        # Store results per region
        for bbox, text, confidence in results:
            rows.append({
                "image_name" : img_path.name,
                "region_text": text,
                "confidence" : round(confidence, 4),
                "latency_s"  : latency,
                "full_text"  : full_text,
            })

        if not results:
            rows.append({
                "image_name" : img_path.name,
                "region_text": "",
                "confidence" : 0.0,
                "latency_s"  : latency,
                "full_text"  : "",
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
    print("\nNext step: python src/evaluate.py")


def main():
    parser = argparse.ArgumentParser(
        description="Run EasyOCR on all images in a folder."
    )
    parser.add_argument(
        "--image_dir", type=str, default=str(IMAGE_DIR),
        help=f"Input image folder (default: {IMAGE_DIR})",
    )
    parser.add_argument(
        "--lang", nargs="+", default=DEFAULT_LANGS,
        help="EasyOCR language list (default: vi en)",
    )
    args = parser.parse_args()

    run_ocr(Path(args.image_dir), args.lang)


if __name__ == "__main__":
    main()
