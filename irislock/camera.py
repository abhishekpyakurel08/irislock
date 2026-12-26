"""Linux webcam discovery and frame capture."""

import glob
import os
import re
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from .errors import CameraError


@dataclass(frozen=True)
class CameraInfo:
    device: str
    width: int
    height: int
    fps: float


@dataclass(frozen=True)
class CameraProbe:
    device: str
    info: CameraInfo | None
    error: str | None


def _device_argument(device: str | int) -> str | int:
    if isinstance(device, int):
        return device
    if re.fullmatch(r"\d+", device):
        return int(device)
    return device


def _unavailable_reason(device: str | int) -> str:
    if isinstance(device, str) and device.startswith("/dev/"):
        path = Path(device)
        if not path.exists():
            return f"Camera device {device} does not exist."
        if not os.access(path, os.R_OK | os.W_OK):
            return (
                f"Permission denied for {device}. Add your account to the "
                "'video' group, then log out and back in."
            )
    return f"Could not open camera {device}; it may be busy or unavailable."


class Camera:
    """Open a configured camera and provide validated frames."""

    def __init__(self, device: str | int) -> None:
        self.device = str(device)
        source = _device_argument(device)
        backend = cv2.CAP_V4L2 if isinstance(source, str) else cv2.CAP_ANY
        try:
            self._capture = cv2.VideoCapture(source, backend)
        except cv2.error as exc:
            raise CameraError(f"Could not initialize camera {device}: {exc}") from exc
        if not self._capture.isOpened():
            self._capture.release()
            raise CameraError(_unavailable_reason(device))

    def read(self) -> np.ndarray:
        success, frame = self._capture.read()
        if not success or frame is None or frame.size == 0:
            raise CameraError(f"Camera {self.device} opened but returned no frame.")
        return frame

    def info(self) -> CameraInfo:
        return CameraInfo(
            device=self.device,
            width=int(self._capture.get(cv2.CAP_PROP_FRAME_WIDTH)),
            height=int(self._capture.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            fps=float(self._capture.get(cv2.CAP_PROP_FPS)),
        )

    def close(self) -> None:
        self._capture.release()

    def __enter__(self) -> "Camera":
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.close()


def discover_camera_devices() -> list[str]:
    """Return Linux video-device paths in numeric order."""
    devices = [
        device
        for device in glob.glob("/dev/video[0-9]*")
        if re.fullmatch(r"/dev/video\d+", device)
    ]
    return sorted(
        devices,
        key=lambda device: int(re.search(r"(\d+)$", device).group(1)),
    )


def probe_camera(device: str | int) -> CameraInfo:
    """Open a camera, verify one frame can be read, and release it."""
    with Camera(device) as camera:
        camera.read()
        return camera.info()


def scan_cameras() -> list[CameraProbe]:
    """Probe discovered devices and retain an explicit result for each."""
    probes: list[CameraProbe] = []
    for device in discover_camera_devices():
        try:
            probes.append(CameraProbe(device, probe_camera(device), None))
        except CameraError as exc:
            probes.append(CameraProbe(device, None, str(exc)))
    return probes
