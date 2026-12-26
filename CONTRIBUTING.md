# Contributing to IrisLock

IrisLock is under active development. Contributions should be focused, tested,
and explicit about security limitations.

## Development

1. Use Python 3.10 or newer and create a virtual environment.
2. Install the project with `python -m pip install -e ".[dev,vision]"`.
3. Run the relevant tests with `python -m pytest`.
4. Keep biometric processing, authentication, and any future PAM integration
   separated. Never introduce code that stores Linux account passwords or
   removes password authentication.

IrisLock's current face matcher is experimental and has no liveness detection.
Do not describe it as secure authentication. Include failure-case tests and
document limitations when changing biometric behavior.
