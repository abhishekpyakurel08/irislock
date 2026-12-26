# Security policy

## Current status

IrisLock currently provides experimental standalone face detection and LBPH
face matching. It does not authenticate Linux users or integrate with PAM. It
has not been security audited and must not be treated as an authentication
factor.

The current recognizer has no liveness or presentation-attack detection and
can be fooled by photographs or displays. False accepts and false rejects are
possible. The stored LBPH templates are not encrypted; they rely on restrictive
local filesystem permissions. Camera frames are processed in memory and are
not stored as recordings. This is not adequate protection from an attacker
who can access the enrolled user's account.

IrisLock must never store Linux account passwords or silently alter system
authentication configuration. PAM is not modified or enabled by the installer.

## Reporting a vulnerability

Until a private reporting channel is configured, do not include secrets or
biometric data in public reports. Report only reproducible technical details
needed to understand the issue.
