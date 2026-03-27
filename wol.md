# Wake-On-LAN Android 4.4.4 Setup Guide (ADB + Manual DB Injection)

This guide explains how to install, modify, and use the Wake-On-Lan app on Android 4.4.4 devices where the UI may not work properly.

---

## 1. Download the correct APK

Install the last compatible version (newer versions do NOT support Android 4.4.4):

https://www.apkmirror.com/apk/mike-webb/wake-on-lan/wake-on-lan-1-26-release/wake-lan-1-26-android-apk-download/download/?key=4c7638e2e8833e1991c653837264adc4d200f4ac

Install via:

```sh
adb install wake-on-lan.apk
```

---

## 2. Locate and pull the database from the device

Find the app database:

```sh
adb shell
su
ls /data/data/co.uk.mrwebb.wakeonlan/databases/
```

You should see: `wol.db`
Might also see `-journal`/`-wal`.


Pull it to your PC:

```sh
adb pull /data/data/co.uk.mrwebb.wakeonlan/databases/wol.db .
```

---

## 3. Insert a machine into the database

Open the DB locally:

```sh
sqlite3 wol.db
```

Run this SQL command:

```sql
INSERT INTO Machines (
  hostname,
  mac,
  ip,
  broadcastip,
  port,
  last_used,
  colour,
  mGroup,
  mSort,
  online,
  mDeleting,
  last_port,
  ping_port,
  PingSSID,
  SecureOn
)
VALUES (
  'MyPC',
  'AA:BB:CC:DD:EE:FF',
  '192.168.1.10',
  '192.168.1.255',
  9,
  datetime('now'),
  NULL,
  0,
  0,
  -1,
  0,
  -1,
  NULL,
  NULL,
  ''
);
```

Save the DB!

---

## 4. Push the modified database back to the device

Stop the app first:

```sh
adb shell am force-stop co.uk.mrwebb.wakeonlan
```

Push DB:

```sh
adb push wol.db /data/local/tmp/wol.db
```

Move it into place (requires root):

```sh
adb shell
su
mv /data/local/tmp/wol.db /data/data/co.uk.mrwebb.wakeonlan/databases/wol.db
```

---

## 5. Fix permissions (IMPORTANT)

Set correct permissions:

```sh
chmod 660 /data/data/co.uk.mrwebb.wakeonlan/databases/wol.db
chown u0_aXX:u0_aXX /data/data/co.uk.mrwebb.wakeonlan/databases/wol.db
```

Replace `u0_aXX` with the app’s actual UID. To find the UID ls the parent dir:

```sh
ls -l /data/data/co.uk.mrwebb.wakeonlan/
```

---

## 6. Start the app

```sh
adb shell am start -n co.uk.mrwebb.wakeonlan/.MainActivity
```

---

## 7. Send Wake-on-LAN intent

Wake by name:

```sh
adb shell am broadcast -a co.uk.mrwebb.wakeonlan.wakeup --es name "MyPC"
```

---

## Notes

- Always stop the app before replacing the database.
- Android 4.4 is strict about file ownership; wrong UID will prevent SQLite from opening the DB.
- If the app crashes on launch, the database is usually corrupted or has incorrect permissions.
