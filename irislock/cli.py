"""IrisLock's standalone command-line interface."""

from __future__ import annotations

from typing import TYPE_CHECKING, NoReturn

import typer
from rich.console import Console
from rich.table import Table

from . import __version__
from .errors import IrisLockError

if TYPE_CHECKING:
    from .camera import CameraInfo

app = typer.Typer(
    add_completion=False,
    help="Standalone webcam face recognition for Linux.",
    invoke_without_command=True,
)
console = Console()
error_console = Console(stderr=True)


def _fail(error: IrisLockError) -> NoReturn:
    error_console.print(f"[bold red]Error:[/bold red] {error}")
    raise typer.Exit(1)


def _require_vision() -> None:
    try:
        import cv2
    except ModuleNotFoundError as exc:
        if exc.name in {"cv2", "numpy"}:
            raise IrisLockError(
                "Camera and recognition commands need the vision dependencies. "
                "Install them with: python -m pip install 'irislock[vision]'"
            ) from exc
        raise


def _print_camera(info: CameraInfo) -> None:
    console.print(
        f"[cyan]{info.device}[/cyan]: "
        f"{info.width}x{info.height}, {info.fps:.1f} FPS"
    )


@app.callback()
def main_command(
    ctx: typer.Context,
    version: bool = typer.Option(
        False,
        "--version",
        help="Show the installed IrisLock version.",
    ),
) -> None:
    if version:
        console.print(f"IrisLock {__version__}")
        raise typer.Exit()
    if ctx.invoked_subcommand is None:
        console.print("[bold cyan]IrisLock[/bold cyan] — standalone webcam face recognition")
        console.print(
            "Use [cyan]irislock --help[/cyan] to list commands. This build is "
            "experimental and does not authenticate Linux logins."
        )


@app.command("setup")
def setup_command(
    device: str | None = typer.Option(
        None,
        "--device",
        "-d",
        help="Camera index or device path; defaults to the first working camera.",
    ),
) -> None:
    """Find a working camera and save its per-user setting."""
    from dataclasses import replace

    try:
        _require_vision()
        from .camera import probe_camera, scan_cameras
        from .config import get_settings_file, load_config, save_config

        if device is not None:
            info = probe_camera(device)
        else:
            probes = scan_cameras()
            info = next((probe.info for probe in probes if probe.info), None)
            if info is None:
                reasons = "; ".join(
                    f"{probe.device}: {probe.error}" for probe in probes
                )
                message = reasons or "No /dev/video* devices were found."
                raise IrisLockError(f"No working camera detected. {message}")
        settings = replace(load_config(), camera_device=info.device)
        settings_file = save_config(settings)
    except IrisLockError as exc:
        _fail(exc)
    _print_camera(info)
    console.print(f"Camera setting saved to [cyan]{settings_file}[/cyan].")


@app.command("camera")
def camera_command(
    device: str | None = typer.Option(
        None,
        "--device",
        "-d",
        help="Test one camera index or device path instead of scanning all devices.",
    ),
) -> None:
    """List cameras and verify that each can return a frame."""
    try:
        _require_vision()
        from .camera import probe_camera, scan_cameras
        from .config import load_config

        if device is not None:
            _print_camera(probe_camera(device))
            console.print("Camera returned a frame; no image was saved.")
            return
        settings = load_config()
        probes = scan_cameras()
    except IrisLockError as exc:
        _fail(exc)

    if not probes:
        _fail(IrisLockError("No /dev/video* camera devices were found."))
    table = Table("Device", "Status / information")
    usable = 0
    for probe in probes:
        if probe.info is None:
            table.add_row(probe.device, f"[red]{probe.error}[/red]")
        else:
            usable += 1
            table.add_row(
                probe.device,
                f"{probe.info.width}x{probe.info.height}, {probe.info.fps:.1f} FPS",
            )
    console.print(table)
    if usable == 0:
        _fail(IrisLockError("No camera returned a usable frame."))
    console.print(f"Configured camera: [cyan]{settings.camera_device}[/cyan].")
    console.print("Frames were tested in memory and not saved.")


@app.command("enroll")
def enroll_command(
    username: str = typer.Argument(..., help="Local IrisLock username."),
    device: str | None = typer.Option(None, "--device", "-d", help="Camera device."),
    sample_count: int | None = typer.Option(
        None,
        "--samples",
        min=3,
        max=30,
        help="Number of face samples (3-30).",
    ),
) -> None:
    """Capture face samples and store a local LBPH template."""
    try:
        _require_vision()
        from .camera import Camera
        from .config import get_runtime_data_dir, load_config
        from .database import BiometricStore
        from .enrollment import enroll_user, validate_username

        validate_username(username)
        settings = load_config()
        if not typer.confirm(
            "I consent to capture face samples for local IrisLock enrollment. "
            "Camera frames will not be retained.",
            default=False,
        ):
            console.print("Enrollment cancelled.")
            raise typer.Exit()
        store = BiometricStore(get_runtime_data_dir())
        existing = any(user.username == username for user in store.list_users())
        if existing and not typer.confirm(
            f"Replace the existing enrollment for '{username}'?",
            default=False,
        ):
            console.print("Existing enrollment was preserved.")
            raise typer.Exit()
        selected_device = device or settings.camera_device
        selected_samples = sample_count or settings.sample_count
        console.print(
            f"Capturing {selected_samples} samples from {selected_device}. "
            "Keep one face centered in the camera."
        )
        with Camera(selected_device) as camera:
            enroll_user(
                username,
                camera,
                store,
                selected_samples,
                progress=lambda current, total: console.print(
                    f"Captured sample {current}/{total}."
                ),
            )
    except IrisLockError as exc:
        _fail(exc)
    except KeyboardInterrupt:
        console.print("Enrollment interrupted; the previous template was preserved.")
        raise typer.Exit(130) from None
    console.print(
        f"Enrollment saved for [cyan]{username}[/cyan] in the private local store."
    )
    console.print(
        "This experimental template is not a secure login credential and has no "
        "presentation-attack detection."
    )


@app.command("test")
def recognition_test_command(
    device: str | None = typer.Option(None, "--device", "-d", help="Camera device."),
    timeout: int = typer.Option(15, min=1, max=300, help="Stop after this many seconds."),
) -> None:
    """Run a live, non-authenticating recognition test."""
    import time

    try:
        _require_vision()
        from .camera import Camera
        from .config import get_runtime_data_dir, load_config
        from .database import BiometricStore
        from .face_detection import FaceDetector, normalize_face
        from .face_recognition import load_template, recognize_face

        settings = load_config()
        store = BiometricStore(get_runtime_data_dir())
        templates = store.load_templates()
        if not templates:
            raise IrisLockError("No users are enrolled. Run 'irislock enroll USERNAME' first.")
        models = {
            template.username: load_template(template, store.directory)
            for template in templates
        }
        detector = FaceDetector()
        selected_device = device or settings.camera_device
        deadline = time.monotonic() + timeout
        previous_match: str | None = None
        consecutive_frames = 0
        with Camera(selected_device) as camera:
            while time.monotonic() < deadline:
                frame = camera.read()
                faces = detector.detect(frame)
                if len(faces) != 1:
                    previous_match = None
                    consecutive_frames = 0
                    continue
                face = normalize_face(frame, faces[0])
                result = recognize_face(face, models, settings.match_threshold)
                if result.username is None:
                    previous_match = None
                    consecutive_frames = 0
                    continue
                if result.username == previous_match:
                    consecutive_frames += 1
                else:
                    previous_match = result.username
                    consecutive_frames = 1
                if consecutive_frames >= 5 and result.distance is not None:
                    console.print(
                        f"Recognized [cyan]{result.username}[/cyan] "
                        f"(LBPH distance {result.distance:.1f})."
                    )
                    console.print(
                        "Recognition test only: this is not Linux authentication "
                        "and does not include liveness/spoof detection."
                    )
                    return
    except IrisLockError as exc:
        _fail(exc)
    except KeyboardInterrupt:
        console.print("Recognition test interrupted.")
        raise typer.Exit(130) from None
    console.print("No enrolled user was consistently recognized; access is rejected.")
    raise typer.Exit(1)


@app.command("users")
def users_command() -> None:
    """List enrolled IrisLock users without exposing their templates."""
    from .config import get_runtime_data_dir
    from .database import BiometricStore

    try:
        users = BiometricStore(get_runtime_data_dir()).list_users()
    except IrisLockError as exc:
        _fail(exc)
    if not users:
        console.print("No IrisLock users are enrolled.")
        return
    table = Table("Username", "Samples", "Enrolled (UTC)")
    for user in users:
        table.add_row(user.username, str(user.sample_count), user.enrolled_at)
    console.print(table)


@app.command("remove-user")
def remove_user_command(username: str = typer.Argument(...)) -> None:
    """Delete one user's biometric template after confirmation."""
    from .config import get_runtime_data_dir
    from .database import BiometricStore
    from .enrollment import validate_username

    try:
        validate_username(username)
        store = BiometricStore(get_runtime_data_dir())
        if not any(user.username == username for user in store.list_users()):
            raise IrisLockError(f"No enrollment exists for '{username}'.")
        if not typer.confirm(
            f"Permanently delete the face template for '{username}'?",
            default=False,
        ):
            console.print("Removal cancelled.")
            raise typer.Exit()
        if not store.remove_user(username):
            raise IrisLockError(f"Enrollment for '{username}' could not be removed.")
    except IrisLockError as exc:
        _fail(exc)
    console.print(f"Removed enrollment for [cyan]{username}[/cyan].")


@app.command("config")
def config_command(
    device: str | None = typer.Option(
        None,
        "--device",
        help="Set the camera device; run 'irislock setup' to discover one.",
    ),
    sample_count: int | None = typer.Option(
        None,
        "--samples",
        min=3,
        max=30,
        help="Set enrollment samples (3-30).",
    ),
    threshold: float | None = typer.Option(
        None,
        "--threshold",
        min=1,
        max=200,
        help="Set the experimental LBPH distance threshold (1-200).",
    ),
) -> None:
    """Show or update per-user camera and recognition settings."""
    from dataclasses import replace

    from .config import (
        get_runtime_data_dir,
        get_settings_file,
        load_config,
        save_config,
    )

    try:
        settings = load_config()
        if device is not None or sample_count is not None or threshold is not None:
            settings = replace(
                settings,
                camera_device=device if device is not None else settings.camera_device,
                sample_count=(
                    sample_count if sample_count is not None else settings.sample_count
                ),
                match_threshold=(
                    threshold if threshold is not None else settings.match_threshold
                ),
            )
            save_config(settings)
            console.print(f"Settings saved to [cyan]{get_settings_file()}[/cyan].")
    except IrisLockError as exc:
        _fail(exc)
    console.print(f"Camera device: [cyan]{settings.camera_device}[/cyan]")
    console.print(f"Enrollment samples: {settings.sample_count}")
    console.print(f"LBPH match threshold: {settings.match_threshold:g}")
    console.print(f"User settings: {get_settings_file()}")
    console.print(f"Biometric data: {get_runtime_data_dir()}")


@app.command("status")
def status_command() -> None:
    """Show application version and local enrollment status."""
    from .config import get_runtime_data_dir
    from .database import BiometricStore

    try:
        users = BiometricStore(get_runtime_data_dir()).list_users()
    except IrisLockError as exc:
        _fail(exc)
    console.print(f"IrisLock {__version__}")
    console.print(f"Enrolled users: {len(users)}")
    console.print(
        "Standalone recognition only; Linux password authentication and PAM "
        "are not integrated."
    )


def main() -> None:
    """Run the installed command-line application."""
    app()
