#!/usr/bin/env bash
# KMS File Download Server - Linux/macOS launcher
# Usage: ./run_linux.sh

set -u
cd "$(dirname "$0")" || exit 1

echo "===================================="
echo " KMS File Download Server"
echo "===================================="
echo

echo "Your LAN IP address(es):"
if command -v hostname >/dev/null 2>&1 && hostname -I >/dev/null 2>&1; then
    for ip in $(hostname -I); do
        echo "   http://$ip:8001"
    done
elif command -v ip >/dev/null 2>&1; then
    ip -4 addr show | awk '/inet / && $2 != "127.0.0.1" { print "   http://"$2 }'
elif command -v ifconfig >/dev/null 2>&1; then
    ifconfig | awk '/inet / && $2 != "127.0.0.1" { print "   http://"$2 }'
else
    echo "   (could not detect IP - run 'ip addr' manually)"
fi
echo
echo "Open the URL above on your phone's browser."
echo "Make sure phone is on SAME Wi-Fi as this computer."
echo
echo "Press Ctrl+C in this window to stop the server."
echo "===================================="
echo

if command -v python3 >/dev/null 2>&1; then
    PY=python3
elif command -v python >/dev/null 2>&1; then
    PY=python
else
    echo "[ERROR] Python not found."
    echo "On Debian/Ubuntu:  sudo apt install python3"
    exit 1
fi

"$PY" Http_server.py

echo
echo "Server stopped."