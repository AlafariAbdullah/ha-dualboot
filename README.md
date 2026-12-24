# Remote Dual-Boot Switching

Remote dual-boot switching using UEFI BootNext with Home Assistant, MQTT and Wake-on-LAN.

Switch a PC between Windows and Linux from your Home Assistant dashboard, even when it's off.


🎬 Demo video: coming soon
<!-- TODO: replace the line above with the video -->


## How it works

1. You press **Boot Windows** or **Boot Linux**. The choice is stored on the MQTT broker.
2. If the PC is off, an automation sends Wake-on-LAN, and it boots its default OS.
3. The script on the running OS reads the choice and clears it.
4. If it's the other OS, the script sets UEFI BootNext and restarts.

BootNext applies to one boot only, so your default boot order stays the same.


## Requirements

- A UEFI PC that dual-boots Windows and Linux
- Wired network and [Wake-on-LAN](https://technotim.com/posts/wake-on-lan/) enabled
- An [MQTT broker](https://medium.com/@potekh.anastasia/a-beginners-guide-to-mqtt-understanding-mqtt-mosquitto-broker-and-paho-python-mqtt-client-990822274923) that allows anonymous connections, such as Mosquitto
- Home Assistant with MQTT and a Wake-on-LAN button. I use the [Wake on LAN integration](https://www.home-assistant.io/integrations/wake_on_lan/), but any button works
- Python 3 on both systems
- `systemd` and `efibootmgr` on Linux


## Setup

### 1. Get the files

On both systems, clone the repo or download it as a ZIP:

```
git clone https://github.com/AlafariAbdullah/ha-dualboot.git
```

### 2. Fill in your settings

On both systems, copy `pcboot.example.json` to `pcboot.json` and set:

| Setting | Value |
|---|---|
| `broker` | Your MQTT broker's IP |
| `port` | Usually `1883` |
| `linux_entry` | Your Linux boot entry's name |

To find the entry name, run `efibootmgr` on Linux. In `Boot0003* Fedora`, the name is `Fedora`.

### 3. Install on Linux

```
sudo bash linux/install.sh
```

The script copies the files to `/opt/pcboot`, creates a Python environment with `paho-mqtt`, and starts a service that also runs at every boot.

To check it, run `systemctl status pcboot`. It should say **active (running)**.


### 4. Install on Windows

Run `where python`, set `PY` at the top of `windows\install.cmd` to that path, then right-click the file and choose **Run as administrator**.

The script installs `paho-mqtt`, copies the files to `C:\pcboot`, and creates a startup task that runs at every boot.

To check it, run `schtasks /query /tn pcboot` in an administrator terminal. It should say **Running**.

### 5. Set up Home Assistant

The **PC Boot** device appears by itself once the script connects.

To find it, open **Settings**, then **Devices & services**, then **MQTT**, and select **PC Boot**. It has:

- **Running OS**: what the PC is running, or Off
- **Boot Windows** and **Boot Linux**: the switch buttons

To put them on your dashboard, choose **Add to dashboard** on that device page, or assign the device to an area to see it on the Overview page.

To make the buttons wake the PC when it's off, create a new automation, choose **Edit in YAML**, and paste `homeassistant/wake-if-off.yaml`. Replace `button.your_pc_wol` with your Wake-on-LAN button.

### 6. Check it works

**Running OS** should show the system you're on. Press the button for the other one, and the PC should restart into it.

## Limits and possible fixes

| Limit | Possible fix |
|---|---|
| Anyone on the network can reboot the PC | Add a broker username and password, read from `pcboot.json` |
| A switch doesn't wait for you to save | Add a confirmation to the dashboard button |
| One PC per broker | Put a PC name in the settings and use it in the topics |
| Waking into the non-default OS takes two boots | None yet: the script has to be running to set the next boot |
| A laptop on battery won't start the Windows task | Add `-AllowStartIfOnBatteries -DontStopIfGoingOnBatteries` in `install.cmd` (not tested)|

## Built with

- [Eclipse Paho](https://github.com/eclipse-paho/paho.mqtt.python), the `paho-mqtt` Python client
- [Eclipse Mosquitto](https://mosquitto.org/), the MQTT broker
- [Home Assistant](https://www.home-assistant.io/), the dashboard and automation