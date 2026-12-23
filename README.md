# OpenFall

OpenFall is a proof of concept for fall alerts from a Wear OS watch.

The watch does not need a phone. The watch does not need an eSIM.
The watch sends the alert over WiFi to the OpenFall gateway.
The gateway can notify Telegram, Signal, WhatsApp, mail, or a SIP call.

This software is not a medical device.

## What you need

Android Studio is optional. The command-line SDK is enough to build.

Already used on this Mac:

- JDK 17 or JDK 21
- Android SDK platform 35 and build-tools 35
- Gradle 8.11.1
- Python 3.9
- `adb` to install on a watch

You still need one of these to run the watch app:

- A Wear OS 3+ watch with WiFi
- Or a Wear OS emulator (Android Studio makes this easier)

A phone companion app is not part of this POC.

## Quick start

1. Start the gateway:

```bash
./scripts/run-gateway.sh
```

2. Build the watch app:

```bash
./scripts/build-wear.sh
```

3. Install on a watch with USB or wireless debugging:

```bash
adb install -r wear/app/build/outputs/apk/debug/app-debug.apk
```

4. On the watch, open Settings. Set the gateway URL to the LAN address of the computer, for example `http://192.168.1.10:8787`. On the emulator use `http://10.0.2.2:8787`. Set the same token as `gateway/config.json`.

5. Tap Start watch. After a possible fall, the watch waits 30 seconds. If the wearer does not tap I am OK, the watch posts to the gateway.

## Simulate without a watch

```bash
./scripts/run-gateway.sh
# other terminal
OPENFALL_TOKEN=change-me python3 gateway/simulate_fall.py
```

## Gateway channels

Edit `gateway/config.json`. Enable a channel and fill its fields.

| Channel | What to set |
| --- | --- |
| log | Always on in the example config |
| telegram | Bot token and chat id |
| signal | signal-cli REST URL, from number, recipients |
| whatsapp | Cloud API token, phone number id, destination. Or a webhook URL |
| mail | SMTP host, from, to |
| sip | SIP host and user. Or a webhook URL |

If a channel is enabled but empty, the gateway records a dry-run result.

## Limits

- Fall detection uses impact plus stillness. It will miss some falls. It will also raise some false alarms.
- The gateway must be reachable on the same WiFi, or on a URL the watch can open.
- Live WhatsApp, Signal, Telegram, mail, and SIP need real credentials. Those credentials are not in this repo.
- Live channel delivery needs credentials. The first emulator test used the log channel only.
- A physical watch still needs a field test. The emulator test is not a medical validation.

See `docs/architecture.md`, `docs/research.md`, `docs/real-device-test.md`, `docs/install-from-url.md`, and `docs/redmi-watch-5-active.md`.
