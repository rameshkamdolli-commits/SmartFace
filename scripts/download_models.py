"""
Download pretrained OpenCV Zoo ONNX models for SmartFace:
- YuNet (face_detection_yunet_2023mar.onnx)  ~230 KB
- SFace (face_recognition_sface_2021dec.onnx) ~38 MB

Usage:
    python scripts/download_models.py
"""
from pathlib import Path
import urllib.request
import sys

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models_ai"
MODELS_DIR.mkdir(parents=True, exist_ok=True)

MODELS = {
    "face_detection_yunet_2023mar.onnx": (
        "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"
    ),
    "face_recognition_sface_2021dec.onnx": (
        "https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx"
    ),
}


def download_file(url: str, dest: Path) -> None:
    print(f"Downloading {dest.name} ...")
    req = urllib.request.Request(url, headers={"User-Agent": "SmartFace-Downloader/1.0"})
    with urllib.request.urlopen(req, timeout=120) as resp, open(dest, "wb") as out:
        total = int(resp.headers.get("Content-Length") or 0)
        downloaded = 0
        chunk_size = 64 * 1024
        while True:
            chunk = resp.read(chunk_size)
            if not chunk:
                break
            out.write(chunk)
            downloaded += len(chunk)
            if total:
                pct = (downloaded / total) * 100
                print(f"\r  {downloaded / (1024*1024):.1f} MB / {total / (1024*1024):.1f} MB ({pct:.0f}%)", end="", flush=True)
    print(f"\n  Saved -> {dest}")


def main():
    for filename, url in MODELS.items():
        dest = MODELS_DIR / filename
        if dest.exists() and dest.stat().st_size > 100_000:
            print(f"[SKIP] {filename} already exists ({dest.stat().st_size / (1024*1024):.2f} MB).")
            continue
        try:
            download_file(url, dest)
        except Exception as exc:
            print(f"\n[ERROR] Failed to download {filename}: {exc}", file=sys.stderr)
            print("You can manually download it from https://github.com/opencv/opencv_zoo and place it in models_ai/", file=sys.stderr)
            sys.exit(1)
    print("\nAll SmartFace AI models are ready!")


if __name__ == "__main__":
    main()
