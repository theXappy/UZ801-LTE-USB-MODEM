<br /> <p align="center"><a href="https://github.com/theXappy/UZ801-LTE-USB-MODEM" target="_blank"><img src="img/4g_lte.png" width="200"></a></p>

<p align="center"><img src="https://img.shields.io/packagist/l/laravel/framework" alt="License"></a>
</p>

## Intro
I bought this "4G LTE USB Dongle WiFi" from AliExpress around 2023.  
After playing with it for a while, I decied to document all the quirks/tricks I've learned.  
I'm not the first one to research this thing, so some of the link below are to other GH repos by other, smarter people.  
SoC seems to be: `Qualcomm Snapdragon 410 (MSM8916)`  
USB Hardware IDs: `VID_05C6 PID_90B6`  
Modem Identifiers (fetched with AT commands):
```
ATI
Manufacturer: QUALCOMM INCORPORATED
Model: 4094
Revision: UZ801_V01R01B06  1  [Sep 07 2015 23:00:00]
SVN: 01
IMEI: +CGSN:8666800XXXXXXXX
+GCAP: +CGSM,+DS,+ES

AT^SWVER
UZ801_2.0.0

AT^HWVER
Part=206  version=1.0
```

## Table of Contents

### 🌐 Web App & ADB
1. [Blackbox Web App UI + API Research](Web_Interface.md)
2. [Whitebox Web Server via ADB exploration](Web_Server_ADB_exploration.md)
3. [Replacing the Web Server (or any APK) by abusing test-keys (Part 1)](https://www.blinkenlights.ch/ccms/posts/aliexpress-lte-1/) [[Part 2](https://www.blinkenlights.ch/ccms/posts/aliexpress-lte-2/)] (by adrian-bl)
   - Their device doesn't look the same (+ I had root on by default) but mine also deployed test-keys so the same logic applies.
4. Persistent ADB over WiFi
   - Usually ADB over Wifi is enabled by first connecting the device via USB and running (on PC) `adb tcpip 5555`. This won't survive a reboot.
   - Alternatively, you can use (on Android) `setprop persist.adb.tcp.port 5555`. That one will. Follow with `adb connect <device-ip>:5555` on PC to access it.

### ☎️ Modem
1. [Modem drivers for Windows + AT Commands communication](Modem_AT_Commands.md)
2. [Sniffing 3G/4G Traffic via QCSuper & Wireshark](https://github.com/P1sec/QCSuper) (by P1sec).
   - Just run the `./qcsuper.py --adb --wireshark-live` afte enabling ADB (which enables DIAG as well, I think)

### 📱Screen Control
1. [Screenshots + Disabling Screen Timeout](https://github.com/u0d7i/uz801) (by u0d7i)
   - Don't use the screenshots manually, use the next link (adbcontrol) for 2-way interactions.
   - The device is running Android KitKat (4.4.4, SDK 19) so neither scrcpy nor Vysor work.
2. [View & Control Device "Display" via adbcontrol](https://github.com/AlienWolfX/UZ801-USB_MODEM?tab=readme-ov-file#view-device-display) (by AlienWolfX)
3. [Change UI Language to English](https://www.youtube.com/watch?v=8krFZxOXuiE)
   - I tried u0d7i's way and it didn't work for me. Using the Settings app via remote control did.

### 📶 WiFi
1. [Connecting to a WiFi Network (Client/STA Mode)](WiFi_Client_Mode.md)
   - Switch from hotspot to WiFi client via ADB
2. [Use this device to send Wake-over-LAN packets](wol.md)

### 🪄 Firmware Backup/Flashing
1. [SuperSU, EDL, FW Dump/Restore, Installing OpenWRT/Debian](https://github.com/AlienWolfX/UZ801-USB_MODEM) (by AlienWolfX)
2. [Another EDL Guide, Lots of hardware/software documentations](https://github.com/u0d7i/uz801) (by u0d7i)
3. [OpenStick: Install Debian and bridge LTE to WiFi/rndis](https://www.kancloud.cn/handsomehacker/openstick/2636505) [[Repo](https://github.com/OpenStick/OpenStick)] (by handsomehacker)

### ⚡ UART
UART pins are arranged in a row, on the side without the SIM slot.  
Mapping, assuming the USB connector points down:  
* Topmost: VCC
* 2nd from top: GND   
* 2nd from bottom: TX
* Bottommost: RX  
![uart](https://github.com/user-attachments/assets/421b63f6-ae34-4b81-8250-f27c9c5bff09)

Connect using default parameters in PuTTY except:
* Session -> Baud Rate: 115200
* Connection -> Serial -> Flow Control: None
You'll be greated with a shell, the user is `shell` and has the following `id` values:
```
shell@msm8916_32_512:/ $ id
uid=2000(shell) gid=1007(log) context=u:r:init_shell:s0
```
In comparison, ADB shell defaults to the `root` user and these values:
```
root@msm8916_32_512:/ # id
uid=0(root) gid=0(root) context=u:r:shell:s0
```
Anyway, using `su root` from the `shell` user just switches to root ¯\\\_(ツ)_/¯.

#### EDL via USB pins
As mentioned in [AlienWolfx's repo](https://github.com/AlienWolfX/UZ801-USB-MODEM/blob/main/wiki/Firmware\(Dump_and_Restore\).md), you can enter "EDL mode" by shorting the GND and D+ pins on the USB connector. This has been confirmed on at least two UZ801 v3.2 boards.
