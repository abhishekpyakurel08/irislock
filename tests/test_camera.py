import pytest

cv2 = pytest.importorskip("cv2")

from irislock import camera
from irislock.errors import CameraError


class FakeCapture:
    def __init__(self, opened: bool = True, readable: bool = True) -> None:
        self.opened = opened
        self.readable = readable
        self.released = False

    def isOpened(self) -> bool:
        return self.opened

    def read(self):
        import numpy as np

        return self.readable, np.zeros((480, 640, 3), dtype=np.uint8)

    def get(self, property_id: int) -> float:
        if property_id == cv2.CAP_PROP_FRAME_WIDTH:
            return 640.0
        if property_id == cv2.CAP_PROP_FRAME_HEIGHT:
            return 480.0
        return 30.0

    def release(self) -> None:
        self.released = True


def test_camera_probe_reads_a_frame_and_releases_device(monkeypatch) -> None:
    capture = FakeCapture()
    monkeypatch.setattr(camera.cv2, "VideoCapture", lambda *_: capture)

    info = camera.probe_camera("/dev/video2")

    assert info.device == "/dev/video2"
    assert (info.width, info.height) == (640, 480)
    assert capture.released


def test_unavailable_camera_reports_a_useful_error(monkeypatch) -> None:
    capture = FakeCapture(opened=False)
    monkeypatch.setattr(camera.cv2, "VideoCapture", lambda *_: capture)
    monkeypatch.setattr(camera.os.path, "exists", lambda _: True)
    monkeypatch.setattr(camera.os, "access", lambda *_: False)

    with pytest.raises(CameraError, match="video.*group"):
        camera.Camera("/dev/video9")

    assert capture.released


def test_device_discovery_sorts_numeric_device_names(monkeypatch) -> None:
    monkeypatch.setattr(
        camera.glob,
        "glob",
        lambda _: ["/dev/video10", "/dev/video2", "/dev/video-not-numeric"],
    )

    assert camera.discover_camera_devices() == ["/dev/video2", "/dev/video10"]
