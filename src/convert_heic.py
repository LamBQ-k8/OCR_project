"""
convert_heic.py
---------------
Convert all .heic / .HEIC images in data/raw_images/ to .jpg,
preserving EXIF orientation, and move original HEIC files to data/heic_backup/.

Usage:
    python src/convert_heic.py
"""

import shutil
from pathlib import Path
from PIL import Image, ImageOps
import pillow_heif

pillow_heif.register_heif_opener()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
IMAGE_DIR    = PROJECT_ROOT / "data" / "raw_images"
BACKUP_DIR   = PROJECT_ROOT / "data" / "heic_backup"


def convert_heic_images(image_dir: Path, backup_dir: Path) -> None:
    heic_files = sorted([
        f for f in image_dir.iterdir()
        if f.is_file() and f.suffix.lower() in {".heic", ".heif"}
    ])

    if not heic_files:
        print("[INFO] No .HEIC/.HEIF files found to convert.")
        return

    backup_dir.mkdir(parents=True, exist_ok=True)
    converted = 0

    for heic_path in heic_files:
        jpg_path = heic_path.with_suffix(".jpg")
        try:
            with Image.open(heic_path) as img:
                img = ImageOps.exif_transpose(img)
                if img.mode != "RGB":
                    img = img.convert("RGB")
                img.save(jpg_path, "JPEG", quality=95)

            shutil.move(str(heic_path), str(backup_dir / heic_path.name))
            converted += 1
            print(f"[OK] {heic_path.name} -> {jpg_path.name}")
        except Exception as e:
            print(f"[ERR] Failed to convert {heic_path.name}: {e}")

    print(f"\n[DONE] Converted {converted}/{len(heic_files)} HEIC files to JPG.")
    print(f"[INFO] Original HEIC files moved to: {backup_dir}")


if __name__ == "__main__":
    convert_heic_images(IMAGE_DIR, BACKUP_DIR)
