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

IrisLock requires Python 3.10 or newer. From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev,cli,vision]"
python -m pytest
```

The editable install makes changes to the checkout available immediately.
The `dev` extra installs test and build tools; `cli` and `vision` install the
planned terminal and computer-vision dependencies. The current Phase 1 package
uses only the Python standard library.

## Current package foundation

- PyPA `pyproject.toml` packaging metadata and optional dependency groups.
- Per-user configuration and data directory resolution following XDG Base
  Directory conventions. Resolving a path does not create it.
- Pytest coverage for XDG path handling.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the development workflow and
[SECURITY.md](SECURITY.md) for the current security boundary.

## License

IrisLock is distributed under the MIT License; see [LICENSE](LICENSE).
