#!/usr/bin/env bash
# Linux App Drawer - run script. Bootstraps the venv on first run.
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -x .venv/bin/python ]; then
    echo "Creating virtualenv…"
    python3 -m venv .venv
fi

if ! .venv/bin/python -c "import PySide6" >/dev/null 2>&1; then
    echo "Installing PySide6…"
    .venv/bin/pip install --quiet PySide6
fi

# We're on X11 (or fall back cleanly); stop Qt from whining about wayland.
export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-xcb}"

if [ "${1:-}" = "--install" ]; then
    apps_dir="$HOME/.local/share/applications"
    mkdir -p "$apps_dir"
    sed "s|@ROOT@|$(pwd)|" "$(dirname "$0")/linux-app-drawer.desktop" > "$apps_dir/linux-app-drawer.desktop"
    chmod +x "$apps_dir/linux-app-drawer.desktop"
    if command -v kbuildsycoca6 >/dev/null 2>&1; then
        kbuildsycoca6 >/dev/null 2>&1 || true
    elif command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "$apps_dir" >/dev/null 2>&1 || true
    fi
    echo "Installed. Look for 'App Drawer' in your app menu."
    exit 0
fi

exec .venv/bin/python -m app_drawer "$@"
