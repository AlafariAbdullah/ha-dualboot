"""pcboot: switch the PC between Windows and Linux from Home Assistant.

Run as administrator (Windows) or root (Linux). Needs: paho-mqtt
"""
import json
import platform
import re
import subprocess
from pathlib import Path

import paho.mqtt.client as mqtt

SETTINGS = json.loads(
    Path(__file__).with_name("pcboot.json").read_text(encoding="utf-8-sig"))
BROKER = SETTINGS["broker"]
PORT = SETTINGS["port"]

ME = "Windows" if platform.system() == "Windows" else "Linux"
# Button name: boot entry name in the firmware
NAMES = {"Windows": "Windows Boot Manager", "Linux": SETTINGS["linux_entry"]}
STATUS = "pcboot/os"
REQUEST = "pcboot/request"


def run(*args):
    return subprocess.run(args, check=True, capture_output=True,
                          text=True, errors="replace").stdout


def set_next_boot(target):
    """Boot `target` on the next restart only."""
    name = NAMES[target]
    if ME == "Windows":
        if target == "Windows":
            ident = "{bootmgr}"
        else:
            ident = None
            for block in run("bcdedit", "/enum", "firmware").split("\n\n"):
                i = re.search(r"^identifier\s+(\{.+?\})", block, re.M)
                d = re.search(r"^description\s+(.+?)\s*$", block, re.M)
                if i and d and d.group(1) == name:
                    ident = i.group(1)
                    break
            if ident is None:
                raise RuntimeError(f"No boot entry named {name}")
        run("bcdedit", "/set", "{fwbootmgr}", "bootsequence", ident, "/addfirst")
    else:
        for line in run("efibootmgr").splitlines():
            # Filter written with GenAI help. Example efibootmgr line:
            #   Boot0003* Fedora    HD(1,GPT,...)/File(\EFI\FEDORA\SHIMX64.EFI)
            # It captures the 4-digit entry number (0003) and the name (Fedora)
            m = re.match(r"Boot([0-9A-Fa-f]{4})\*?\s+([^\t]+)", line)
            
            if m and (m.group(2).strip() == name
                      or m.group(2).startswith(name + " HD(")):
                run("efibootmgr", "-n", m.group(1))
                return
        raise RuntimeError(f"No boot entry named {name}")


def reboot():
    if ME == "Windows":
        run("shutdown", "/r", "/t", "5")
    else:
        run("systemctl", "reboot")


def announce(client):
    device = {"identifiers": ["pcboot"], "name": "PC Boot"}
    client.publish("homeassistant/sensor/pcboot/os/config", json.dumps({
        "name": "Running OS", "unique_id": "pcboot_os",
        "state_topic": STATUS, "device": device}), retain=True)
    for target in NAMES:
        key = target.lower()
        client.publish(f"homeassistant/button/pcboot/{key}/config", json.dumps({
            "name": f"Boot {target}", "unique_id": f"pcboot_{key}",
            "command_topic": REQUEST, "payload_press": target,
            "retain": True, "device": device}), retain=True)


def on_connect(client, userdata, flags, reason_code, properties):
    print("Connected:", reason_code, "as", ME)
    announce(client)
    client.publish(STATUS, ME, retain=True)
    client.subscribe(REQUEST, qos=1)


def on_message(client, userdata, msg):
    target = msg.payload.decode(errors="replace")
    if target not in NAMES:
        return
    try:
        # Clear the stored request BEFORE rebooting, so it can never loop.
        client.publish(REQUEST, b"", qos=1, retain=True)
        if target == ME:
            print("Already on", ME)
            return
        set_next_boot(target)
        print("Rebooting to", target)
        reboot()
    except Exception as e:
        print("Failed:", getattr(e, "stderr", None) or e)


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="pcboot")
client.will_set(STATUS, "Off", retain=True)
client.on_connect = on_connect
client.on_message = on_message
client.connect_async(BROKER, PORT, keepalive=30)
client.loop_forever(retry_first_connection=True)