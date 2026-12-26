# Security policy

## Current status

IrisLock is currently at Phase 1. It does not capture or recognize biometrics,
authenticate Linux users, or integrate with PAM. It has not been security
audited and must not be treated as an authentication factor.

IrisLock must never store Linux account passwords or silently alter system
authentication configuration. Future biometric templates and camera data must
be handled as sensitive data, with minimal retention and restrictive local
permissions.

## Reporting a vulnerability

Until a private reporting channel is configured, do not include secrets or
biometric data in public reports. Report only reproducible technical details
needed to understand the issue.
