# Test on a real Wear OS watch

Date: 2026-12-23

The OpenFall APK is a watch app. It needs Wear OS 3 or newer (Android 11 / API 30).
A normal Android phone is not a valid target. The manifest requires watch hardware.

No watch is attached to this Mac right now.

## What you need

- A Wear OS watch with WiFi
- The watch and this Mac on the same WiFi
- Developer options and debugging on the watch

This Mac already has:

- Gateway: `http://192.168.1.164:8787`
- Token: `change-me`
- APK: `wear/app/build/outputs/apk/debug/app-debug.apk`

The gateway process was already running when this note was written.
If it is down, start it with `./scripts/run-gateway.sh`.

Allow incoming connections to Python if the macOS firewall asks.

## 1. Enable debugging on the watch

1. Open Settings.
2. Open System, then About.
3. Tap Build number 7 times.
4. Open Developer options.
5. Turn on ADB debugging.
6. Turn on Wireless debugging.

USB debugging also works if the watch or cradle exposes USB.

## 2. Connect adb from this Mac

On the watch, open Wireless debugging. Note the pair port and the connect port. They are different.

```bash
adb pair WATCH_IP:PAIR_PORT
adb connect WATCH_IP:CONNECT_PORT
adb devices -l
```

Enter the pairing code from the watch when `adb pair` asks.

`adb devices` must show the watch as `device`.

## 3. Install OpenFall

```bash
cd /Users/raro42/projects/openfall
adb install -r wear/app/build/outputs/apk/debug/app-debug.apk
```

If install fails with a missing watch feature, the device is not Wear OS.

## 4. Point the watch at the gateway

1. Open OpenFall on the watch.
2. Allow notifications if the watch asks.
3. Open Settings.
4. Set Gateway URL to `http://192.168.1.164:8787`.
5. Set Token to `change-me`.
6. Tap Save.

Do not use `10.0.2.2` on a real watch. That address is only for the emulator.
Do not use `127.0.0.1`. That address is the watch itself.

## 5. First proof: SOS

1. Tap SOS.
2. On this Mac, read the gateway log:

```bash
tail -5 /Users/raro42/projects/openfall/gateway/data/alerts.jsonl
```

A new line with `"event": "sos"` means the watch reached the gateway over WiFi.

You can also open `http://127.0.0.1:8787/health` on the Mac.

## 6. Second proof: fall watch

1. Tap START WATCH.
2. Keep the watch still for a few seconds.
3. Make a hard wrist impact, then keep the wrist still for about 10 seconds.
4. The watch shows Are you OK?
5. Tap I AM OK to cancel, or wait 30 seconds to send help.

A sofa drop of the watch can test the sensor path. Do not stage a real person fall.

## 7. Optional channel test

The log channel is enough for the first device test.
To send Telegram, Signal, WhatsApp, mail, or SIP, edit `gateway/config.json`, enable the channel, and restart the gateway.

A stock watch cannot install OpenFall by opening a URL. See `docs/install-from-url.md`.

## Common failures

| Symptom | Likely cause |
| --- | --- |
| `adb devices` is empty | Pairing used the connect port, or WiFi client isolation is on |
| Install refused | Device is a phone, or Wear OS is older than 3 |
| SOS shows Send failed | Wrong gateway URL, firewall, or watch not on WiFi |
| Alert never arrives | Watch still uses the default URL `192.168.1.10` |
