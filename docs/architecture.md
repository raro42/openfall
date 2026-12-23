# Architecture

Date: 2026-12-23

## Goal

Detect a possible fall on the watch. Notify people through a gateway.
Do this with WiFi only. Do not require a paired phone. Do not require an eSIM.

## Flow

1. The Wear OS app runs a foreground service.
2. The service reads the accelerometer.
3. `FallDetector` looks for a hard impact, then a still wrist.
4. The watch shows Are you OK? for 30 seconds.
5. If the wearer does not cancel, the watch requests WiFi.
6. The watch posts JSON to `POST /v1/alert`.
7. The gateway fans the alert out to the enabled channels.

```text
Watch (Wear OS, standalone)
  accelerometer -> detector -> cancel window
       |
       | WiFi HTTP
       v
Gateway (Python, LAN)
  -> log
  -> Telegram Bot API
  -> Signal REST
  -> WhatsApp Cloud API or webhook
  -> SMTP mail
  -> SIP INVITE or webhook
```

## Why the gateway exists

WhatsApp, Signal, Telegram, mail, and SIP need accounts, tokens, or a PBX.
Those secrets must not live on the watch.
The watch only knows the gateway URL and a shared token.

## Standalone Wear OS

The manifest sets `com.google.android.wearable.standalone` to true.
The app uses `INTERNET` and talks HTTP itself.
It does not use the Wear Data Layer. The Data Layer needs a phone.

## Detector

States: idle, settle, still, cooldown.

- Impact: magnitude at least 2.8 g
- Settle: 1.5 s
- Still: 8 s near 1 g
- If the wrist moves during still, the event is dropped
- Cooldown: 60 s

The same numbers live in `gateway/detector.py` and `wear/.../FallDetector.kt`.

## Security for the POC

- Shared bearer token
- Cleartext HTTP on the LAN, because many home gateways have no TLS
- Change `change-me` before any real use
