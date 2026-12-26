"""LBPH face-template creation and thresholded matching."""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from .database import UserTemplate
from .errors import RecognitionError


@dataclass(frozen=True)
class RecognitionResult:
    username: str | None
    distance: float | None


def _recognizer() -> cv2.face_LBPHFaceRecognizer:
    if not hasattr(cv2, "face") or not hasattr(cv2.face, "LBPHFaceRecognizer_create"):
        raise RecognitionError(
            "OpenCV's LBPH recognizer is unavailable. Install the vision extra "
            "with opencv-contrib-python."
        )
    return cv2.face.LBPHFaceRecognizer_create(
        radius=1,
        neighbors=8,
        grid_x=8,
        grid_y=8,
    )


def create_template(faces: list[np.ndarray], directory: Path) -> bytes:
    """Train and serialize an LBPH model without retaining source face crops."""
    if len(faces) < 3:
        raise RecognitionError("At least three face samples are required.")
    if any(face.shape != (128, 128) or face.dtype != np.uint8 for face in faces):
        raise RecognitionError("Face samples have an invalid size or pixel format.")
    model = _recognizer()
    labels = np.zeros(len(faces), dtype=np.int32)
    try:
        model.train(faces, labels)
        descriptor, filename = tempfile.mkstemp(
            prefix=".irislock-template-",
            suffix=".yml",
            dir=directory,
        )
        os.close(descriptor)
        try:
            model.write(filename)
            return Path(filename).read_bytes()
        finally:
            Path(filename).unlink(missing_ok=True)
    except (cv2.error, OSError) as exc:
        raise RecognitionError(f"Could not create a face template: {exc}") from exc


def load_template(template: UserTemplate, directory: Path) -> cv2.face_LBPHFaceRecognizer:
    """Load an OpenCV model from a private temporary file."""
    filename: str | None = None
    try:
        descriptor, filename = tempfile.mkstemp(
            prefix=".irislock-template-",
            suffix=".yml",
            dir=directory,
        )
        with os.fdopen(descriptor, "wb") as temporary:
            temporary.write(template.model)
        model = _recognizer()
        model.read(filename)
        if model.empty():
            raise RecognitionError(
                f"The stored template for '{template.username}' is empty."
            )
        return model
    except (cv2.error, OSError) as exc:
        raise RecognitionError(
            f"Could not load the stored template for '{template.username}': {exc}"
        ) from exc
    finally:
        if filename is not None:
            Path(filename).unlink(missing_ok=True)


def recognize_face(
    face: np.ndarray,
    models: dict[str, cv2.face_LBPHFaceRecognizer],
    threshold: float,
) -> RecognitionResult:
    """Return the closest enrolled identity only when within the distance limit."""
    if not np.isfinite(threshold) or threshold <= 0:
        raise RecognitionError("Recognition threshold must be a positive number.")
    if not models:
        return RecognitionResult(None, None)
    best_username: str | None = None
    best_distance = float("inf")
    try:
        for username, model in models.items():
            _, distance = model.predict(face)
            if float(distance) < best_distance:
                best_username = username
                best_distance = float(distance)
    except cv2.error as exc:
        raise RecognitionError("OpenCV could not compare the face template.") from exc
    if best_distance > threshold:
        return RecognitionResult(None, best_distance)
    return RecognitionResult(best_username, best_distance)
