#!/bin/bash
# Stop at the first error
set -e

# Stop if not running as root
if [ "$EUID" -ne 0 ]; then
    echo "Error: run this script with sudo."
    exit 1
fi

# The repo folder, one level above this script
REPO="$(cd "$(dirname "$0")/.." && pwd)"

# Copy the script and your settings
mkdir -p /opt/pcboot
cp "$REPO/pcboot.py" "$REPO/pcboot.json" /opt/pcboot/

# Install the MQTT library in its own environment
python3 -m venv /opt/pcboot/venv
/opt/pcboot/venv/bin/pip install paho-mqtt

# Install the service, start it now and at every boot
cp "$REPO/linux/pcboot.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable pcboot
systemctl restart pcboot