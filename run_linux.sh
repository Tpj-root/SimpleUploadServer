#!/usr/bin/env bash
# KMS Simple Upload Server - Linux/macOS launcher
# Usage: ./run.sh   (or: bash run.sh)

set -u
cd "$(dirname "$0")" || exit 1

echo "===================================="
echo " KMS Simple Upload Server"
echo "===================================="
echo

# ---- Show LAN IP(s) so you know what to open on the phone ----
echo "Your LAN IP address(es):"
if command -v hostname >/dev/null 2>&1 && hostname -I >/dev/null 2>&1; then
    # Linux
    for ip in $(hostname -I); do
        echo "   http://$ip:8000"
    done
elif command -v ip >/dev/null 2>&1; then
    # Linux fallback
    ip -4 addr show | awk '/inet / && $2 != "127.0.0.1" { print "   http://"$2 }'
elif command -v ifconfig >/dev/null 2>&1; then
    # macOS / old systems
    ifconfig | awk '/inet / && $2 != "127.0.0.1" { print "   http://"$2 }'
else
    echo "   (could not detect IP - run 'ip addr' manually)"
fi
echo
echo "Open the URL above on your phone's browser."
echo "Make sure your phone is on the SAME Wi-Fi as this computer."
echo
echo "Press Ctrl+C in this window to stop the server."
echo "===================================="
echo

# ---- Pick a Python interpreter ----
if command -v python3 >/dev/null 2>&1; then
    PY=python3
elif command -v python >/dev/null 2>&1; then
    PY=python
else
    echo "[ERROR] Python was not found."
    echo "On Debian/Ubuntu:  sudo apt install python3"
    echo "On Fedora:         sudo dnf install python3"
    echo "On Arch:           sudo pacman -S python"
    echo
    exit 1
fi

# ---- Make sure the script is executable (first-run convenience) ----
if [ ! -x "server_KMS.py" ]; then
    chmod +x server_KMS.py 2>/dev/null || true
fi

# ---- Run server ----
"$PY" server_KMS.py

echo
echo "Server stopped."