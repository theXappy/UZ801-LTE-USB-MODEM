#!/usr/bin/env python3
"""
UZ801 WiFi Mode Switcher
Switches the UZ801 LTE USB dongle between Hotspot (AP) and Client (STA) mode via ADB.
See WiFi_Client_Mode.md for the manual steps this script automates.
"""

import subprocess
import sys
import time
import os

WPA_CLI = "wpa_cli -iwlan0 -p/data/misc/wifi/sockets"


def adb(cmd, check=True):
    """Run an ADB shell command and return stripped stdout."""
    result = subprocess.run(
        ["adb", "shell", cmd],
        capture_output=True, text=True, timeout=30
    )
    if check and result.returncode != 0:
        print(f"  [!] Command failed: {cmd}")
        print(f"      stderr: {result.stderr.strip()}")
    return result.stdout.strip()


def ssid_to_hex(ssid):
    """Convert an SSID string to hex for wpa_cli (avoids quoting issues)."""
    return ssid.encode().hex()


def wait_for_wifi_enabled(timeout=30):
    """Poll until Wi-Fi client mode is enabled or timeout."""
    print("  Waiting for Wi-Fi client mode to start...", end="", flush=True)
    for _ in range(timeout):
        out = adb("dumpsys wifi | grep 'Wi-Fi'", check=False)
        if "Wi-Fi is enabled" in out:
            print(" OK")
            return True
        print(".", end="", flush=True)
        time.sleep(1)
    print(" TIMEOUT")
    return False


def get_scan_results():
    """Trigger a scan and return parsed list of networks."""
    adb(f"{WPA_CLI} scan", check=False)
    time.sleep(3)
    raw = adb(f"{WPA_CLI} scan_results", check=False)
    networks = []
    for line in raw.splitlines()[1:]:  # skip header
        parts = line.split("\t")
        if len(parts) >= 5:
            bssid, freq, signal, flags, ssid = parts[0], parts[1], parts[2], parts[3], parts[4]
            encrypted = "WPA" in flags or "WEP" in flags
            networks.append({
                "bssid": bssid,
                "freq": freq,
                "signal": int(signal),
                "flags": flags,
                "ssid": ssid,
                "encrypted": encrypted,
            })
    # Sort by signal strength (strongest first)
    networks.sort(key=lambda n: n["signal"], reverse=True)
    return networks


def display_networks(networks):
    """Print a formatted table of scan results."""
    print(f"\n{'#':<4} {'SSID':<30} {'Signal':>8} {'Security':<20} {'BSSID':<20}")
    print("-" * 85)
    for i, net in enumerate(networks, 1):
        sec = "Open" if not net["encrypted"] else net["flags"]
        # Truncate long flags for display
        if len(sec) > 18:
            sec = sec[:17] + "…"
        print(f"{i:<4} {net['ssid']:<30} {net['signal']:>5} dBm {sec:<20} {net['bssid']:<20}")


def scan_loop():
    """Repeatedly scan and display networks until user is ready to pick."""
    networks = []
    while True:
        networks = get_scan_results()
        os.system("cls" if os.name == "nt" else "clear")
        print("=== UZ801 WiFi Scanner ===\n")
        if networks:
            display_networks(networks)
        else:
            print("  No networks found yet.")
        print(f"\nLast scan: {time.strftime('%H:%M:%S')}")
        choice = input("\nPress Enter to re-scan, or type 'q' to pick a network: ").strip().lower()
        if choice == "q":
            break

    if not networks:
        networks = get_scan_results()

    return networks


def connect_to_network(ssid, password=None):
    """Configure wpa_supplicant and connect to the given network."""
    hex_ssid = ssid_to_hex(ssid)

    # Remove any existing networks
    existing = adb(f"{WPA_CLI} list_networks", check=False)
    for line in existing.splitlines()[1:]:
        net_id = line.split("\t")[0].strip()
        if net_id.isdigit():
            adb(f"{WPA_CLI} remove_network {net_id}", check=False)

    # Add new network
    net_id = adb(f"{WPA_CLI} add_network").strip()
    print(f"  Network ID: {net_id}")

    # Set SSID (hex-encoded)
    res = adb(f"{WPA_CLI} set_network {net_id} ssid {hex_ssid}")
    if "OK" not in res:
        print(f"  [!] Failed to set SSID: {res}")
        return False

    if password:
        # WPA-PSK
        hex_psk = password.encode().hex()
        adb(f"{WPA_CLI} set_network {net_id} key_mgmt WPA-PSK")
        # Pass password as a quoted string via hex
        res = adb(f'{WPA_CLI} set_network {net_id} psk \\"{password}\\"')
        if "OK" not in res:
            print(f"  [!] Failed to set PSK: {res}")
            return False
    else:
        # Open network
        res = adb(f"{WPA_CLI} set_network {net_id} key_mgmt NONE")
        if "OK" not in res:
            print(f"  [!] Failed to set key_mgmt: {res}")
            return False

    # Connect
    res = adb(f"{WPA_CLI} select_network {net_id}")
    if "OK" not in res:
        print(f"  [!] Failed to select network: {res}")
        return False

    # Wait for connection
    print("  Connecting", end="", flush=True)
    for _ in range(20):
        time.sleep(1)
        print(".", end="", flush=True)
        status = adb(f"{WPA_CLI} status", check=False)
        if "wpa_state=COMPLETED" in status:
            print(" Connected!")
            # Extract IP
            for line in status.splitlines():
                if line.startswith("ip_address="):
                    print(f"  IP: {line.split('=', 1)[1]}")
                if line.startswith("ssid="):
                    print(f"  SSID: {line.split('=', 1)[1]}")
            # Save config
            adb(f"{WPA_CLI} save_config")
            print("  Configuration saved.")
            return True

    print(" FAILED (timeout)")
    status = adb(f"{WPA_CLI} status", check=False)
    print(f"  wpa_supplicant status:\n{status}")
    return False


def switch_to_client():
    """Switch from Hotspot to WiFi Client mode."""
    print("\n[1/3] Disabling MifiService...")
    out = adb("pm disable com.mifiservice.hello")
    print(f"  {out}")

    print("[2/3] Disabling WiFi Access Point...")
    adb("service call wifi 29 i32 0 i32 0")

    print("[3/3] Enabling WiFi client mode...")
    adb("svc wifi enable")

    if not wait_for_wifi_enabled():
        print("[!] WiFi client mode did not start. Aborting.")
        sys.exit(1)

    print("\nWiFi client mode is active.")

    # Scan and let user pick a network
    networks = scan_loop()

    if not networks:
        print("No networks found. Exiting.")
        sys.exit(1)

    # Show final list
    print("\n=== Available Networks ===")
    display_networks(networks)

    # Ask user for SSID
    ssid = input("\nEnter the SSID to connect to: ").strip()
    if not ssid:
        print("No SSID entered. Exiting.")
        sys.exit(1)

    # Find if the network is encrypted
    match = next((n for n in networks if n["ssid"] == ssid), None)
    encrypted = match["encrypted"] if match else False

    if not match:
        print(f"  Warning: '{ssid}' was not found in scan results. Attempting to connect anyway.")
        choice = input("  Does this network require a password? (y/n): ").strip().lower()
        encrypted = choice == "y"

    password = None
    if encrypted:
        password = input("Enter the WiFi password: ").strip()
        if not password:
            print("No password entered. Exiting.")
            sys.exit(1)

    print(f"\nConnecting to '{ssid}'...")
    if connect_to_network(ssid, password):
        print("\n--- Verifying internet connectivity ---")
        ping = adb("ping -c 3 8.8.8.8", check=False)
        print(ping)
        print("\nDone! Device is connected to WiFi.")
    else:
        print("\nFailed to connect. Check the SSID/password and try again.")


def switch_to_hotspot():
    """Switch from WiFi Client back to Hotspot mode."""
    print("\n[1/2] Re-enabling MifiService...")
    out = adb("pm enable com.mifiservice.hello")
    print(f"  {out}")

    print("[2/2] Rebooting device...")
    adb("reboot", check=False)
    print("  Device is rebooting. Hotspot will be available in ~30 seconds.")


def get_current_mode():
    """Detect whether the device is in Hotspot (AP) or Client (STA) mode."""
    state = adb("dumpsys wifi | grep curState", check=False)
    if "ApEnabledState" in state:
        # Read hotspot SSID and password from hostapd.conf
        conf = adb("grep -E '^ssid=|^wpa_passphrase=' /data/misc/wifi/hostapd.conf", check=False)
        ap_ssid = ""
        ap_pass = ""
        for line in conf.splitlines():
            if line.startswith("ssid="):
                ap_ssid = line.split("=", 1)[1]
            elif line.startswith("wpa_passphrase="):
                ap_pass = line.split("=", 1)[1]
        info = "Hotspot (AP)"
        if ap_ssid:
            info += f"\n  SSID: {ap_ssid}"
        if ap_pass:
            info += f"\n  Password: {ap_pass}"
        return info
    elif "ConnectedState" in state or "DisconnectedState" in state or "ScanningState" in state:
        # Check if actually connected
        status = adb(f"{WPA_CLI} status", check=False)
        if "wpa_state=COMPLETED" in status:
            ssid = None
            ip = None
            for line in status.splitlines():
                if line.startswith("ssid="):
                    ssid = line.split("=", 1)[1]
                elif line.startswith("ip_address="):
                    ip = line.split("=", 1)[1]
            if ssid and ip:
                return f"Client (STA) — connected to '{ssid}'\n  IP: {ip}"
            elif ssid:
                return f"Client (STA) — connected to '{ssid}'"
            elif ip:
                return f"Client (STA) — connected\n  IP: {ip}"
            else:
                return "Client (STA) — connected"
        return "Client (STA) — not connected"
    else:
        return "Unknown"


def main():
    # Verify ADB connection
    result = subprocess.run(["adb", "devices"], capture_output=True, text=True, timeout=10)
    if "0123456789ABCDEF" not in result.stdout and "device" not in result.stdout:
        print("Error: No ADB device found. Make sure the dongle is connected and ADB is enabled.")
        sys.exit(1)

    print("=" * 50)
    print("  UZ801 WiFi Mode Switcher")
    print("=" * 50)
    print()
    print(f"  Current mode: {get_current_mode()}")
    print()
    print("  1. Switch to WiFi Client (connect to a network)")
    print("  2. Switch to Hotspot (restore default AP mode)")
    print()

    choice = input("Choose mode [1/2]: ").strip()

    if choice == "1":
        switch_to_client()
    elif choice == "2":
        switch_to_hotspot()
    else:
        print("Invalid choice.")
        sys.exit(1)


if __name__ == "__main__":
    main()
