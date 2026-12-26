#!/usr/bin/env bash
set -Eeuo pipefail

APP_DIR="/opt/irislock"
CONFIG_DIR="/etc/irislock"
DATA_DIR="/var/lib/irislock"
LAUNCHER="/usr/local/bin/irislock"
DESKTOP_FILE="/usr/local/share/applications/irislock.desktop"
INSTALL_MARKER="${APP_DIR}/.irislock-managed-install"

info() { printf '\033[1;34m[INFO]\033[0m %s\n' "$*"; }
success() { printf '\033[1;32m[OK]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[WARN]\033[0m %s\n' "$*" >&2; }
error() { printf '\033[1;31m[ERROR]\033[0m %s\n' "$*" >&2; }

if [[ "${EUID}" -ne 0 ]]; then
    error "Run this uninstaller as root, for example: sudo ./uninstall.sh"
    exit 1
fi

if [[ -L "$APP_DIR" || ! -d "$APP_DIR" || -L "$INSTALL_MARKER" \
    || ! -f "$INSTALL_MARKER" ]]; then
    error "No verified IrisLock-managed installation was found at ${APP_DIR}."
    error "No files were removed."
    exit 1
fi
MARKER_CONTENT=""
if ! IFS= read -r MARKER_CONTENT < "$INSTALL_MARKER"; then
    error "Could not read the IrisLock installation marker."
    error "No files were removed."
    exit 1
fi
if [[ "$MARKER_CONTENT" != "irislock-managed-install-v1" ]]; then
    error "The installation marker is invalid."
    error "No files were removed."
    exit 1
fi

if [[ -e "$LAUNCHER" || -L "$LAUNCHER" ]]; then
    if [[ ! -L "$LAUNCHER" || "$(readlink -- "$LAUNCHER")" != "${APP_DIR}/venv/bin/irislock" ]]; then
        error "$LAUNCHER is not the IrisLock-managed launcher; refusing to remove it."
        error "No files were removed."
        exit 1
    fi
fi

confirm_delete() {
    local description="$1"
    local answer=""
    if [[ ! -e "$2" && ! -L "$2" ]]; then
        return 1
    fi
    if [[ -L "$2" ]]; then
        warn "$2 is a symbolic link; preserving it."
        return 1
    fi
    if [[ -e /dev/tty && -r /dev/tty ]]; then
        printf 'Delete %s at %s? [y/N] ' "$description" "$2" >/dev/tty
        if ! read -r answer </dev/tty; then
            answer=""
        fi
    else
        warn "No interactive terminal; preserving ${description} at ${2}."
        return 1
    fi
    case "$answer" in
        y|Y|yes|YES|Yes) return 0 ;;
        *) info "Preserving ${description} at ${2}."; return 1 ;;
    esac
}

if [[ -e "$DESKTOP_FILE" || -L "$DESKTOP_FILE" ]]; then
    if [[ -f "$DESKTOP_FILE" && ! -L "$DESKTOP_FILE" ]] \
        && grep -Fqx '# Managed by IrisLock installer' "$DESKTOP_FILE"; then
        rm -- "$DESKTOP_FILE"
        success "Removed IrisLock desktop launcher."
        rmdir -- "$(dirname "$DESKTOP_FILE")" 2>/dev/null || true
    else
        warn "Unrecognized desktop entry at ${DESKTOP_FILE}; preserving it."
    fi
fi

if [[ -L "$LAUNCHER" ]]; then
    rm -- "$LAUNCHER"
    success "Removed system-wide irislock launcher."
fi

rm -rf -- "$APP_DIR"
success "Removed IrisLock application files from ${APP_DIR}."

if confirm_delete "biometric/application data" "$DATA_DIR"; then
    rm -rf -- "$DATA_DIR"
    success "Deleted IrisLock data."
fi
if confirm_delete "IrisLock configuration" "$CONFIG_DIR"; then
    rm -rf -- "$CONFIG_DIR"
    success "Deleted IrisLock configuration."
fi

info "Shared operating-system packages were left installed."
info "Linux password authentication and PAM configuration were not modified."
