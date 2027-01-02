"""
SmartFace AI Engine
-------------------
Uses OpenCV DNN pretrained deep-learning models from the official OpenCV Zoo:
1. YuNet (face_detection_yunet_2023mar.onnx) - accurate face detection + 5 facial landmarks
2. SFace (face_recognition_sface_2021dec.onnx) - 128-D L2-normalized face embeddings

Why YuNet + SFace?
- Much more accurate than Haar Cascades (which only detect boxes, not identity).
- Runs natively via OpenCV cp37-abi3 wheels on Python 3.14 Windows with no C++ build tools.
- Fast CPU inference suitable for live college classroom webcam demos.

Security & Privacy Notice:
- Embeddings are numerical 128-D float32 vectors (NOT encrypted images).
- When SMARTFACE_BIOMETRIC_ENCRYPTION_KEY is set, vectors are additionally encrypted
  at rest using Fernet (AES-128-CBC + HMAC-SHA256) before saving to MySQL.
- No webcam video recordings are saved.
- Passive anti-spoofing / liveness detection is NOT guaranteed by single-frame RGB
  models alone; teacher supervision and manual override are enforced.
"""
from __future__ import annotations

import base64
import logging
import os
import threading
from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np
from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings

logger = logging.getLogger(__name__)

_ENGINE_LOCK = threading.Lock()
_CACHED_RECOGNIZER = None


class FaceEngineError(Exception):
    """Raised when an AI model is missing or cannot initialize."""


class FaceValidationError(Exception):
    """Raised when a captured frame fails quality/face validation."""

    def __init__(self, message: str, code: str = "INVALID_FRAME"):
        super().__init__(message)
        self.code = code


@dataclass
class DetectedFace:
    bbox: tuple[int, int, int, int]  # (x, y, w, h)
    detection_score: float
    quality_score: float
    embedding: np.ndarray  # shape (128,), dtype float32, L2-normalized


# ----------------------------------------------------------------------
# Serialization & Optional Encryption-at-Rest Helpers
# ----------------------------------------------------------------------


def _get_fernet() -> Optional[Fernet]:
    key = getattr(settings, "SMARTFACE_BIOMETRIC_ENCRYPTION_KEY", "") or ""
    key = key.strip()
    if not key:
        return None
    try:
        return Fernet(key.encode("utf-8"))
    except Exception as exc:
        logger.error("Invalid SMARTFACE_BIOMETRIC_ENCRYPTION_KEY: %s", exc)
        raise FaceEngineError("Invalid biometric encryption key configured in environment.") from exc


def serialize_embedding(vec: np.ndarray) -> tuple[bytes, bool]:
    """Convert float32 128-D numpy vector to bytes (optionally Fernet-encrypted)."""
    arr = np.asarray(vec, dtype=np.float32).reshape(-1)
    raw = arr.tobytes()
    fernet = _get_fernet()
    if fernet is not None:
        return fernet.encrypt(raw), True
    return raw, False


def deserialize_embedding(blob: bytes, is_encrypted: bool = False) -> np.ndarray:
    """Restore bytes back into an L2-normalized float32 numpy vector."""
    data = bytes(blob)
    if is_encrypted:
        fernet = _get_fernet()
        if fernet is None:
            raise FaceEngineError(
                "Encrypted face embedding found, but SMARTFACE_BIOMETRIC_ENCRYPTION_KEY is not set."
            )
        try:
            data = fernet.decrypt(data)
        except InvalidToken as exc:
            raise FaceEngineError("Failed to decrypt stored embedding (wrong key or corrupted data).") from exc
    vec = np.frombuffer(data, dtype=np.float32).copy()
    norm = np.linalg.norm(vec)
    if norm > 0:
        vec = vec / norm
    return vec


# ----------------------------------------------------------------------
# Pure Math Matching Functions (testable without ONNX model files!)
# ----------------------------------------------------------------------


def normalize_vector(vec: np.ndarray) -> np.ndarray:
    arr = np.asarray(vec, dtype=np.float32).reshape(-1)
    norm = float(np.linalg.norm(arr))
    if norm == 0.0:
        return arr
    return arr / norm


def cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    """Compute cosine similarity between two face embedding vectors (-1.0 to 1.0)."""
    a = normalize_vector(vec_a)
    b = normalize_vector(vec_b)
    if a.shape != b.shape or a.size == 0:
        return -1.0
    return float(np.dot(a, b))


def find_best_match(
    query_embedding: np.ndarray,
    candidates: list[tuple[int, np.ndarray]],
    threshold: float,
) -> tuple[Optional[int], float]:
    """
    Compare a query embedding against registered (student_id, embedding) pairs.
    When a student has multiple embeddings, their highest similarity score is used.
    Returns (best_student_id_or_None, best_score).
    """
    best_student_id: Optional[int] = None
    best_score: float = -1.0

    for student_id, emb in candidates:
        score = cosine_similarity(query_embedding, emb)
        if score > best_score:
            best_score = score
            best_student_id = student_id

    if best_student_id is not None and best_score >= threshold:
        return best_student_id, round(best_score, 4)
    return None, round(max(best_score, 0.0), 4)


# ----------------------------------------------------------------------
# Image Decoding & Quality Assessment
# ----------------------------------------------------------------------


def decode_image_data_url(data_url: str) -> np.ndarray:
    """Decode a base64 image data URL (e.g., from HTML5 canvas) into a BGR OpenCV image."""
    if not data_url or not isinstance(data_url, str):
        raise FaceValidationError("No image frame provided.", code="EMPTY_FRAME")

    if "," in data_url:
        _, encoded = data_url.split(",", 1)
    else:
        encoded = data_url

    try:
        raw_bytes = base64.b64decode(encoded)
    except Exception as exc:
        raise FaceValidationError("Invalid base64 image data.", code="INVALID_BASE64") from exc

    np_arr = np.frombuffer(raw_bytes, dtype=np.uint8)
    frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    if frame is None or frame.size == 0:
        raise FaceValidationError("Could not decode image frame.", code="DECODE_FAILED")
    return frame


def assess_face_quality(frame: np.ndarray, bbox: tuple[int, int, int, int]) -> float:
    """
    Compute a simple image sharpness/lighting quality score (0.0 to 1.0)
    using Laplacian variance (blur check) and mean brightness check.
    """
    h, w = frame.shape[:2]
    x, y, bw, bh = bbox
    x1, y1 = max(0, x), max(0, y)
    x2, y2 = min(w, x + bw), min(h, y + bh)
    crop = frame[y1:y2, x1:x2]
    if crop.size == 0:
        return 0.0
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(np.mean(gray))

    sharpness_score = min(1.0, blur_var / 120.0)
    # Ideal average brightness roughly 70..200
    if 65 <= brightness <= 205:
        light_score = 1.0
    else:
        dist = min(abs(brightness - 65), abs(brightness - 205))
        light_score = max(0.2, 1.0 - dist / 120.0)

    return round(0.65 * sharpness_score + 0.35 * light_score, 3)


# ----------------------------------------------------------------------
# OpenCV YuNet + SFace Model Wrapper
# ----------------------------------------------------------------------


def models_available() -> dict:
    """Return availability status of YuNet and SFace ONNX model files."""
    yunet_path = settings.SMARTFACE_YUNET_MODEL_PATH
    sface_path = settings.SMARTFACE_SFACE_MODEL_PATH
    return {
        "yunet_exists": os.path.isfile(yunet_path),
        "sface_exists": os.path.isfile(sface_path),
        "yunet_path": yunet_path,
        "sface_path": sface_path,
        "ready": os.path.isfile(yunet_path) and os.path.isfile(sface_path),
    }


def _get_recognizer():
    global _CACHED_RECOGNIZER
    if _CACHED_RECOGNIZER is not None:
        return _CACHED_RECOGNIZER

    status = models_available()
    if not status["sface_exists"]:
        raise FaceEngineError(
            "SFace recognition model not found. Run: python scripts/download_models.py"
        )
    _CACHED_RECOGNIZER = cv2.FaceRecognizerSF.create(status["sface_path"], "")
    return _CACHED_RECOGNIZER


def _detect_raw_faces(frame: np.ndarray, min_score: float) -> np.ndarray:
    status = models_available()
    if not status["yunet_exists"]:
        raise FaceEngineError(
            "YuNet face detection model not found. Run: python scripts/download_models.py"
        )
    h, w = frame.shape[:2]
    detector = cv2.FaceDetectorYN.create(
        status["yunet_path"],
        "",
        (w, h),
        score_threshold=min_score,
        nms_threshold=0.3,
        top_k=50,
    )
    _, faces = detector.detect(frame)
    return faces if faces is not None else np.empty((0, 15), dtype=np.float32)


def detect_and_extract_single(frame: np.ndarray) -> DetectedFace:
    """
    Strictly extract exactly ONE high-quality face embedding (used for registration).
    Rejects 0 faces, multiple faces, small faces, and overly blurry/dark captures.
    """
    min_score = getattr(settings, "SMARTFACE_MIN_DETECTION_SCORE", 0.80)
    min_size = getattr(settings, "SMARTFACE_MIN_FACE_SIZE", 70)

    with _ENGINE_LOCK:
        faces = _detect_raw_faces(frame, min_score=min_score)
        if len(faces) == 0:
            raise FaceValidationError(
                "No clear face detected. Ensure good lighting and look directly at the camera.",
                code="NO_FACE",
            )
        if len(faces) > 1:
            raise FaceValidationError(
                f"Detected {len(faces)} faces. Only one person should be visible during registration.",
                code="MULTIPLE_FACES",
            )

        face = faces[0]
        x, y, bw, bh = int(face[0]), int(face[1]), int(face[2]), int(face[3])
        det_score = float(face[14])

        if bw < min_size or bh < min_size:
            raise FaceValidationError(
                "Face is too far from the camera. Please move closer and try again.",
                code="FACE_TOO_SMALL",
            )

        quality = assess_face_quality(frame, (x, y, bw, bh))
        if quality < 0.25:
            raise FaceValidationError(
                "Image quality is too blurry or dark. Improve lighting and hold steady.",
                code="LOW_QUALITY",
            )

        recognizer = _get_recognizer()
        aligned = recognizer.alignCrop(frame, face)
        feature = recognizer.feature(aligned)
        embedding = normalize_vector(feature)

        return DetectedFace(
            bbox=(x, y, bw, bh),
            detection_score=round(det_score, 4),
            quality_score=quality,
            embedding=embedding,
        )


def detect_and_extract_all(frame: np.ndarray) -> list[DetectedFace]:
    """
    Extract embeddings for all clearly visible faces in a frame (used for live attendance).
    """
    min_score = getattr(settings, "SMARTFACE_MIN_DETECTION_SCORE", 0.80)
    min_size = max(50, getattr(settings, "SMARTFACE_MIN_FACE_SIZE", 70) - 20)

    results: list[DetectedFace] = []
    with _ENGINE_LOCK:
        faces = _detect_raw_faces(frame, min_score=min_score)
        if len(faces) == 0:
            return results
        recognizer = _get_recognizer()
        for face in faces:
            x, y, bw, bh = int(face[0]), int(face[1]), int(face[2]), int(face[3])
            if bw < min_size or bh < min_size:
                continue
            det_score = float(face[14])
            quality = assess_face_quality(frame, (x, y, bw, bh))
            aligned = recognizer.alignCrop(frame, face)
            feature = recognizer.feature(aligned)
            embedding = normalize_vector(feature)
            results.append(
                DetectedFace(
                    bbox=(x, y, bw, bh),
                    detection_score=round(det_score, 4),
                    quality_score=quality,
                    embedding=embedding,
                )
            )
    return results
