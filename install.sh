#!/usr/bin/env bash
set -Eeuo pipefail
umask 022

APP_DIR="/opt/irislock"
VENV_DIR="${APP_DIR}/venv"
CONFIG_DIR="/etc/irislock"
DATA_DIR="/var/lib/irislock"
LAUNCHER="/usr/local/bin/irislock"
DESKTOP_FILE="/usr/local/share/applications/irislock.desktop"
INSTALL_MARKER=".irislock-managed-install"

INSTALL_DESKTOP=true
CREATED_APP_DIR=false
CREATED_CONFIG_DIR=false
CREATED_DATA_DIR=false
CREATED_LAUNCHER=false
CREATED_DESKTOP_DIR=false
CREATED_DESKTOP_FILE=false

info() { printf '\033[1;34m[INFO]\033[0m %s\n' "$*"; }
success() { printf '\033[1;32m[OK]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[WARN]\033[0m %s\n' "$*" >&2; }
error() { printf '\033[1;31m[ERROR]\033[0m %s\n' "$*" >&2; }

usage() {
    cat <<'EOF'
Usage: sudo ./install.sh [--no-desktop]

Install IrisLock in /opt/irislock using an isolated virtual environment.
--no-desktop  Skip the optional system desktop launcher.
EOF
}

for argument in "$@"; do
    case "$argument" in
        --no-desktop) INSTALL_DESKTOP=false ;;
        --help|-h) usage; exit 0 ;;
        *) error "Unknown option: $argument"; usage >&2; exit 2 ;;
    esac
done

rollback() {
    local exit_code="${1:-1}"
    if [[ "$exit_code" -eq 0 ]]; then
        return
    fi
    trap - EXIT
    set +e
    error "Installation failed; rolling back IrisLock files created by this run."
    if [[ "$CREATED_LAUNCHER" == true ]]; then
        rm -f -- "$LAUNCHER"
    fi
    if [[ "$CREATED_DESKTOP_FILE" == true ]]; then
        rm -f -- "$DESKTOP_FILE"
    fi
    if [[ "$CREATED_APP_DIR" == true ]]; then
        rm -rf -- "$APP_DIR"
    fi
    if [[ "$CREATED_CONFIG_DIR" == true ]]; then
        rmdir -- "$CONFIG_DIR" 2>/dev/null
    fi
    if [[ "$CREATED_DATA_DIR" == true ]]; then
        rmdir -- "$DATA_DIR" 2>/dev/null
    fi
    if [[ "$CREATED_DESKTOP_DIR" == true ]]; then
        rmdir -- "$(dirname "$DESKTOP_FILE")" 2>/dev/null
    fi
    error "Shared system packages already installed by apt were left in place."
    exit "$exit_code"
}

if [[ "${EUID}" -ne 0 ]]; then
    error "Run this installer as root, for example: sudo ./install.sh"
    exit 1
fi

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
if [[ ! -f "${SCRIPT_DIR}/pyproject.toml" || ! -d "${SCRIPT_DIR}/irislock" ]]; then
    error "Run install.sh from an IrisLock source checkout."
    exit 1
fi

if [[ ! -r /etc/os-release ]]; then
    error "Cannot identify this Linux distribution (/etc/os-release is missing)."
    exit 1
fi
# shellcheck disable=SC1091
source /etc/os-release
DISTRO_ID="${ID:-}"
DISTRO_LIKE="${ID_LIKE:-}"
if [[ "$DISTRO_ID" != "kali" && "$DISTRO_ID" != "debian" \
    && "$DISTRO_ID" != "ubuntu" && " $DISTRO_LIKE " != *" debian "* ]]; then
    error "Unsupported distribution: ${PRETTY_NAME:-${DISTRO_ID:-unknown}}."
    error "Supported systems are Kali Linux, Debian, and Ubuntu."
    exit 1
fi
if ! command -v apt-get >/dev/null 2>&1; then
    error "This Debian-family system does not provide apt-get."
    exit 1
fi

UNAME_ARCH="$(uname -m)"
if ! command -v dpkg >/dev/null 2>&1; then
    error "dpkg is required to determine the package architecture."
    exit 1
fi
PACKAGE_ARCH="$(dpkg --print-architecture)"
case "$PACKAGE_ARCH" in
    amd64|arm64) ;;
    *)
        error "Unsupported package architecture: ${PACKAGE_ARCH} (${UNAME_ARCH})."
        error "IrisLock installation currently supports amd64 and arm64."
        exit 1
        ;;
esac
info "Detected ${PRETTY_NAME:-$DISTRO_ID} (${PACKAGE_ARCH}; ${UNAME_ARCH})."

for path in "$APP_DIR" "$LAUNCHER"; do
    if [[ -e "$path" || -L "$path" ]]; then
        error "$path already exists; refusing to overwrite it."
        error "Uninstall the existing IrisLock application first, preserving data if needed."
        exit 1
    fi
done
for path in "$CONFIG_DIR" "$DATA_DIR"; do
    if [[ -L "$path" ]]; then
        error "$path is a symbolic link; refusing to modify it."
        exit 1
    fi
    if [[ -e "$path" && ! -d "$path" ]]; then
        error "$path exists but is not a directory."
        exit 1
    fi
done
if [[ "$INSTALL_DESKTOP" == true && ( -e "$DESKTOP_FILE" || -L "$DESKTOP_FILE" ) ]]; then
    error "$DESKTOP_FILE already exists; refusing to overwrite it."
    exit 1
fi

trap 'rollback $?' EXIT

info "Installing required operating-system packages with apt."
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
    ca-certificates \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    python3 \
    python3-venv

PYTHON_BIN=""
for candidate in python3.14 python3.13 python3.12 python3.11 python3.10 python3; do
    if command -v "$candidate" >/dev/null 2>&1 \
        && "$candidate" -c 'import sys; raise SystemExit(sys.version_info < (3, 10))' \
        >/dev/null 2>&1; then
        PYTHON_BIN="$(command -v "$candidate")"
        break
    fi
done
if [[ -z "$PYTHON_BIN" ]]; then
    error "Python 3.10 or newer is required; install a supported Python and retry."
    exit 1
fi
PYTHON_VERSION="$("$PYTHON_BIN" --version 2>&1)"
info "Using ${PYTHON_VERSION} (${PYTHON_BIN})."

INSTALL_USER="${SUDO_USER:-root}"
if ! id "$INSTALL_USER" >/dev/null 2>&1; then
    error "Cannot resolve the invoking user '${INSTALL_USER}'."
    exit 1
fi
INSTALL_UID="$(id -u "$INSTALL_USER")"

mkdir -m 0755 -- "$APP_DIR"
CREATED_APP_DIR=true
printf '%s\n' 'irislock-managed-install-v1' > "${APP_DIR}/${INSTALL_MARKER}"
chmod 0600 "${APP_DIR}/${INSTALL_MARKER}"
if [[ ! -e "$CONFIG_DIR" ]]; then
    mkdir -m 0755 -- "$CONFIG_DIR"
    CREATED_CONFIG_DIR=true
fi
if [[ ! -e "$DATA_DIR" ]]; then
    mkdir -m 0700 -- "$DATA_DIR"
    CREATED_DATA_DIR=true
    chmod 0700 "$DATA_DIR"
    chown "$INSTALL_UID:$(id -g "$INSTALL_USER")" "$DATA_DIR"
else
    DATA_MODE="$(stat -c '%a' "$DATA_DIR")"
    DATA_OWNER="$(stat -c '%u' "$DATA_DIR")"
    if (( (8#$DATA_MODE & 077) != 0 )); then
        error "$DATA_DIR has group or other permissions (mode ${DATA_MODE})."
        error "Secure the existing data directory to mode 0700 and retry."
        exit 1
    fi
    if [[ "$DATA_OWNER" != "$INSTALL_UID" ]]; then
        error "$DATA_DIR is owned by uid ${DATA_OWNER}, not ${INSTALL_USER} (${INSTALL_UID})."
        error "Refusing to change existing ownership."
        exit 1
    fi
fi

info "Creating isolated virtual environment at ${VENV_DIR}."
"$PYTHON_BIN" -m venv "$VENV_DIR"
"${VENV_DIR}/bin/python" -m pip install --upgrade pip
info "Installing IrisLock and its CLI/computer-vision dependencies."
"${VENV_DIR}/bin/python" -m pip install "${SCRIPT_DIR}[vision]"

if [[ ! -d "$(dirname "$LAUNCHER")" ]]; then
    error "The system launcher directory $(dirname "$LAUNCHER") does not exist."
    exit 1
fi
ln -s "${VENV_DIR}/bin/irislock" "$LAUNCHER"
CREATED_LAUNCHER=true

if [[ "$INSTALL_DESKTOP" == true ]]; then
    DESKTOP_DIR="$(dirname "$DESKTOP_FILE")"
    if [[ ! -d "$DESKTOP_DIR" ]]; then
        mkdir -p -m 0755 -- "$DESKTOP_DIR"
        CREATED_DESKTOP_DIR=true
    fi
    cat > "$DESKTOP_FILE" <<'EOF'
[Desktop Entry]
Type=Application
Name=IrisLock
Comment=Open-source biometric authentication for Linux
Exec=/usr/local/bin/irislock
Terminal=true
Categories=Utility;Security;
# Managed by IrisLock installer
EOF
    chmod 0644 "$DESKTOP_FILE"
    CREATED_DESKTOP_FILE=true
fi

if ! "$LAUNCHER" --version; then
    error "The installed IrisLock command did not pass its version check."
    exit 1
fi

trap - EXIT
success "IrisLock installed successfully."
info "Application: ${APP_DIR}"
info "Configuration: ${CONFIG_DIR}"
info "Private application data: ${DATA_DIR} (mode 0700)"
if [[ "$INSTALL_USER" == root ]]; then
    warn "Installed directly as root; application data is root-owned."
else
    info "Application data is owned by ${INSTALL_USER}."
fi
info "Available commands: irislock setup, camera, enroll, test, users, remove-user, config, status."
warn "Face matching is experimental, has no liveness detection, and is not Linux authentication."
info "Linux password authentication and PAM configuration were not modified."
