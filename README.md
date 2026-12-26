# IrisLock

**Open-Source Biometric Authentication for Linux**

IrisLock is an early-stage Linux application project for webcam-based face
recognition. Eye-landmark tracking and actual iris recognition are not
implemented in this prototype. Face recognition and iris recognition are
distinct capabilities; ordinary webcams do **not** provide the specialized
imaging needed for actual iris recognition.

> **Development status:** Experimental standalone face-recognition prototype.
> It is not a Linux login method: there is no liveness detection, security
> audit, or PAM integration. Do not rely on it to authenticate users.

## Development setup

IrisLock requires Python 3.10 or newer. On Kali Linux, Debian, or Ubuntu, the
system installer uses `apt` for operating-system dependencies and a dedicated
virtual environment for Python packages:

```bash
git clone https://github.com/abhishekpyakurel08/irislock.git
cd irislock
chmod +x install.sh uninstall.sh
sudo ./install.sh
```

`chmod +x` makes the scripts executable. `sudo ./install.sh` installs the
application into `/opt/irislock/venv`, creates the system command
`/usr/local/bin/irislock`, and prepares `/etc/irislock` and
`/var/lib/irislock`. Application data is private (mode `0700`) and owned by
the user who invoked `sudo`. The optional system desktop entry can be skipped
with `sudo ./install.sh --no-desktop`. `apt` installs operating-system
libraries; Python dependencies are installed with the virtual environment's
`pip`, not into the system-managed Python.

To remove the application:

```bash
sudo ./uninstall.sh
```

The uninstaller removes application files and the IrisLock launcher, then asks
separately before deleting `/var/lib/irislock` and `/etc/irislock`. If there is
no interactive terminal, both are preserved. Shared operating-system packages
are not removed. Neither script modifies PAM or Linux password authentication.

After installation, run these commands as your normal desktop user (not with
`sudo`):

```bash
irislock setup
irislock camera
irislock enroll alice
irislock test --timeout 15
irislock users
irislock config --threshold 75
irislock remove-user alice
```

`setup` probes the camera and saves a per-user setting. `camera` tests camera
devices and reads frames without saving them. `enroll` requires explicit
consent, captures 3-30 face samples in memory, and stores an LBPH template.
Re-enrolling a username asks before replacing its template. `test` checks a
live face against enrolled templates for up to 15 seconds by default; faces
above the configured distance threshold are reported as unknown. `users` lists
enrollment metadata, `config` shows or updates local settings, and
`remove-user` asks before deleting a template.

Use `irislock setup --device /dev/video0` or
`irislock camera --device /dev/video0` to select/test a specific camera. If
camera access is denied, add your account to the Linux `video` group and log
out and back in.

The prototype uses OpenCV's Haar frontal-face detector and LBPH recognizer.
It is sensitive to camera quality, lighting, pose, and threshold selection.
Templates are unencrypted LBPH model data in SQLite, protected by owner-only
directory/file permissions; this is not protection against compromise of the
owning account. Webcam frames are held in memory and not retained as recordings.
There is no presentation-attack/liveness detection, and the recognition test
does not grant OS access or replace password authentication.

For package development rather than system installation:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev,vision]"
python -m pytest
```

The editable install makes changes to the checkout available immediately.
The `dev` extra installs test and build tools, and `vision` installs the
computer-vision dependencies.

If you already installed an earlier IrisLock build under `/opt`, remove that
application first with `sudo ./uninstall.sh` (answer **no** to preserve
configuration and data), then run the installer again. For an existing
`/var/lib/irislock`, the installer requires it to be owned by the invoking user
and have no group/other permissions.

## Implemented functionality

- PyPA packaging, Typer CLI, per-user XDG configuration, and camera selection.
- OpenCV webcam probing, Haar face detection, and LBPH face-template enrollment
  and matching.
- Private SQLite template storage and explicit unknown-user rejection.
- Pytest coverage for camera errors, enrollment, storage permissions, and
  recognition failures.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the development workflow and
[SECURITY.md](SECURITY.md) for the current security boundary.

## License

IrisLock is distributed under the MIT License; see [LICENSE](LICENSE).
