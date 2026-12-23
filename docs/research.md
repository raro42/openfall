# Research notes

Date: 2026-12-23

## Question

Is there an open source Wear OS fall detector that works without a phone and without an eSIM, and that notifies WhatsApp, Signal, Telegram, mail, or SIP?

## Short answer

No complete open source match was found.

Some projects detect a fall on the watch. Most still send help through the phone.
Some projects raise only a local alarm.
None of the projects below ship a WiFi gateway with all five notify paths.

## Projects checked

| Project | Watch detect | No phone | WiFi alert | Multi-channel gateway |
| --- | --- | --- | --- | --- |
| [BlackF1re/fall-guard](https://github.com/BlackF1re/fall-guard) | Yes | Yes | No. Local alarm only | No |
| [shreyshrivastava/fallguard-watch](https://github.com/shreyshrivastava/fallguard-watch) | Yes | Detect only | No. Phone sends SMS and call | No |
| [TurgayTurk/epieye](https://github.com/TurgayTurk/epieye) | Yes | No. Phone companion | No | No |
| [la-espada-v1/wazzer-watch](https://github.com/la-espada-v1/wazzer-watch) | Yes | Partial. HTTP to a server | Yes, HTTP POST | No |
| [callmerishi1508/AEGIS](https://github.com/callmerishi1508/AEGIS) | Phone first. Wear companion | Mixed | LAN server | Broader system, not this POC |
| [GiacomoPolastri/FallDetection](https://github.com/giacomopolastri/FallDetection) | Phone app | No | No | Planned only |

## Wear OS network fact

Google documents that a Wear OS watch can open HTTP, TCP, and UDP without a phone.
When the phone is absent, the watch uses WiFi or cellular hardware.
Source: https://developer.android.com/training/wearables/data/network-communication

A WiFi-only watch can run this POC if the user saves a WiFi network on the watch.

The Redmi Watch 5 Active cannot run this POC. It uses HyperOS, Bluetooth only, and no third-party APK.
See `docs/redmi-watch-5-active.md`.

## Toolchain fact

Android Studio is the usual IDE.
A build does not need the IDE.
The Android command-line tools, platform SDK, build-tools, JDK, and Gradle can build the APK.

This Mac had JDK 17, Homebrew OpenJDK 21, and `adb`.
This Mac did not have Android Studio or a full SDK at the start of the work.
