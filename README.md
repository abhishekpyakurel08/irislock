# IrisLock

**Open-Source Biometric Authentication for Linux**

IrisLock is an early-stage Linux application project for webcam-based face
recognition, with separate eye-landmark tracking. Face recognition and eye
tracking are distinct features; ordinary webcams do **not** provide the
specialized imaging needed for actual iris recognition.

> **Development status:** Phase 1 (package foundation). No biometric
> recognition or Linux authentication integration is implemented yet. Do not
> use this version to authenticate users or to modify system login settings.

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

Once the biometric features are implemented, the intended commands are:

```bash
irislock
irislock setup
irislock camera
irislock enroll
irislock test
```

**In the current Phase 1 build, only `irislock` and `irislock --version` are
available.** Setup, camera, enrollment, and recognition commands are not
implemented yet.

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

## Current package foundation

- PyPA `pyproject.toml` packaging metadata and optional dependency groups.
- Per-user configuration and data directory resolution following XDG Base
  Directory conventions. Resolving a path does not create it.
- Pytest coverage for XDG path handling.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the development workflow and
[SECURITY.md](SECURITY.md) for the current security boundary.

## License

IrisLock is distributed under the MIT License; see [LICENSE](LICENSE).
