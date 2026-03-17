# Connecting to a WiFi Network (Client/STA Mode)
By default, the UZ801 acts as a WiFi **hotspot** (Access Point). This guide shows how to switch it to **client/station mode** so it connects to an existing WiFi network instead.

## Automated Script
For a fully automated experience (scan, select, connect), run:
```sh
python wifi_switch.py
```
Requires: Python 3, ADB in PATH, device connected via USB.  
The script handles both switching to **Client mode** and reverting to **Hotspot mode**.

## Prerequisites
- A root shell on the device (via [ADB](Web_Server_ADB_exploration.md) or [UART](README.md#-uart))

## Overview
The device runs an app called **MifiService** (`com.mifiservice.hello`) that automatically starts a WiFi hotspot on boot.  
To use WiFi in client mode, we need to:
1. Disable MifiService so it stops managing WiFi
2. Shut down the Access Point through the Android framework
3. Enable WiFi client (STA) mode
4. Configure and connect to the target network via `wpa_cli`

## Step-by-Step Commands

### 1. Disable MifiService
This prevents the hotspot manager from restarting the AP:
```sh
pm disable com.mifiservice.hello
```
Expected output: `Package com.mifiservice.hello new state: disabled`

### 2. Disable the WiFi Access Point via the Framework
The Android WifiService exposes `setWifiApEnabled` at transaction code **29** on this firmware.  
Calling it with `i32 0 i32 0` means `setWifiApEnabled(null, false)`:
```sh
service call wifi 29 i32 0 i32 0
```
Expected output: `Result: Parcel(00000000    '....')`

### 3. Enable WiFi Client Mode
The AP disable alone doesn't start client mode — you need to explicitly enable it:
```sh
svc wifi enable
```

Wait a few seconds, then verify that `Wi-Fi is enabled` appears:
```sh
dumpsys wifi | grep "Wi-Fi"
```
Expected output: `Wi-Fi is enabled`

### 4. Add and Connect to a WiFi Network
All `wpa_cli` commands use the control socket at `/data/misc/wifi/sockets`.

**Add a new network:**
```sh
wpa_cli -iwlan0 -p/data/misc/wifi/sockets add_network
```
Expected output: `0` (the network ID)

**Set the SSID** (use hex-encoded SSID to avoid shell quoting issues):

To convert your SSID to hex, encode each ASCII character. For example:
| SSID | Hex |
|------|-----|
| `abcdabcd` | `6162636461626364` |
| `MyNetwork` | `4d794e6574776f726b` |

```sh
wpa_cli -iwlan0 -p/data/misc/wifi/sockets set_network 0 ssid 6162636461626364
```
Expected output: `OK`

**Set key management** (for an open/no-password network):
```sh
wpa_cli -iwlan0 -p/data/misc/wifi/sockets set_network 0 key_mgmt NONE
```
Expected output: `OK`

> **For WPA2/PSK networks**, use these instead:
> ```sh
> wpa_cli -iwlan0 -p/data/misc/wifi/sockets set_network 0 key_mgmt WPA-PSK
> wpa_cli -iwlan0 -p/data/misc/wifi/sockets set_network 0 psk YOUR_HEX_PSK
> ```
> Generate the hex PSK with: `wpa_passphrase YourSSID YourPassword`

**Select (enable + connect to) the network:**
```sh
wpa_cli -iwlan0 -p/data/misc/wifi/sockets select_network 0
```
Expected output: `OK`

### 5. Verify Connection
Wait ~5 seconds, then check:
```sh
wpa_cli -iwlan0 -p/data/misc/wifi/sockets status
```
You should see:
```
ssid=abcdabcd
wpa_state=COMPLETED
ip_address=<some IP>
```

Test internet connectivity:
```sh
ping -c 3 8.8.8.8
```

### 6. Save the Configuration
So `wpa_supplicant` remembers the network:
```sh
wpa_cli -iwlan0 -p/data/misc/wifi/sockets save_config
```

## Useful Diagnostic Commands

**Scan for nearby networks:**
```sh
wpa_cli -iwlan0 -p/data/misc/wifi/sockets scan
wpa_cli -iwlan0 -p/data/misc/wifi/sockets scan_results
```

**Check WiFi framework state:**
```sh
dumpsys wifi | grep "Wi-Fi\|curState"
```

**Check what WiFi processes are running:**
```sh
ps | grep "hostapd\|wpa_supplicant"
```
- `hostapd` = AP/hotspot mode (bad — means AP is still active)
- `wpa_supplicant` = client/STA mode (good)

## Reverting Back to Hotspot Mode
To restore the original hotspot behavior:
```sh
pm enable com.mifiservice.hello
reboot
```

## ⚠️ Important Notes
- **This DOES survive reboots.** The `pm disable` command and the saved `wpa_supplicant.conf` both persist across power cycles. After a reboot, the device will automatically connect to the saved WiFi network in client mode (since the disabled MifiService can't start the hotspot).
- **`service call wifi 29` is firmware-specific.** The transaction code 29 for `setWifiApEnabled` applies to this device's Android 4.4.4 build. Other firmware versions may differ.
