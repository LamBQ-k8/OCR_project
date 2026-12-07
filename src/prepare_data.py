"""
prepare_data.py
---------------
Scan all images in data/raw_images/, sort by filename,
and auto-generate a template data/ground_truth.csv.

Usage:
    python src/prepare_data.py
    python src/prepare_data.py --image_dir path/to/images
"""

import os
import csv
import argparse
from pathlib import Path

# ─────────────────────────── CONFIG ───────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent
IMAGE_DIR    = PROJECT_ROOT / "data" / "raw_images"
OUTPUT_CSV   = PROJECT_ROOT / "data" / "ground_truth.csv"

SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".jfif", ".bmp", ".tiff", ".tif", ".gif", ".JPG", ".JPEG", ".PNG", ".WEBP", ".BMP"}
# ──────────────────────────────────────────────────────────────


def scan_images(image_dir: Path) -> list:
    """Scan and return sorted list of image filenames."""
    files = [
        f.name
        for f in sorted(image_dir.iterdir())
        if f.is_file() and f.suffix.lower() in {ext.lower() for ext in SUPPORTED_EXTS}
    ]
    return files


def generate_ground_truth_csv(image_dir: Path, output_csv: Path) -> None:
    """Generate a template ground_truth.csv from the image list."""
    image_files = scan_images(image_dir)

    if not image_files:
        print(f"[WARN] No images found in: {image_dir}")
        print("       Please copy images into that folder and run this script again.")
        return

    # Backup existing file (overwrite old backup if it exists)
    if output_csv.exists():
        backup = output_csv.with_suffix(".backup.csv")
        if backup.exists():
            backup.unlink()   # remove old backup first
        output_csv.rename(backup)
        print(f"[INFO] Old file backed up to: {backup}")

    with open(output_csv, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["image_name", "category", "ground_truth_text"])
        for name in image_files:
            writer.writerow([name, "", ""])

    print(f"[OK] Created file: {output_csv}")
    print(f"     Total images added: {len(image_files)}")
    print()
    print("Next steps:")
    print("  1. Open data/ground_truth.csv in Excel or any text editor.")
    print("  2. Fill in the 'category' column (e.g. CPU, GPU, RAM, SSD, Monitor...).")
    print("  3. Fill in 'ground_truth_text' with the exact text visible in each image.")
    print("  4. Save the file, then run: python src/run_easyocr.py")


def main():
    parser = argparse.ArgumentParser(
        description="Generate a template ground_truth.csv from an image folder."
    )
    parser.add_argument(
        "--image_dir",
        type=str,
        default=str(IMAGE_DIR),
        help=f"Path to image folder (default: {IMAGE_DIR})",
    )
    args = parser.parse_args()

    image_dir = Path(args.image_dir)
    if not image_dir.exists():
        print(f"[ERR] Directory does not exist: {image_dir}")
        return

    generate_ground_truth_csv(image_dir, OUTPUT_CSV)


if __name__ == "__main__":
    main()
