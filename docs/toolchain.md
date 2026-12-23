# Toolchain

Date: 2026-12-23

## Answer to "Android Studio and anything else?"

Android Studio is useful. It is not required for a command-line build.

Also needed:

1. JDK 17 or newer
2. Android SDK Platform
3. Android SDK Build-Tools
4. Gradle
5. A Wear OS watch or emulator to run the app
6. Python 3 to run the gateway
7. WiFi that both the watch and the gateway can join

Optional:

- `adb` for install
- Credentials for Telegram, Signal, WhatsApp, SMTP, SIP
- Android Studio if you want the emulator UI and layout editor

## Paths on this Mac

- Project SDK: `.toolchain/android-sdk`
- Gradle: `.toolchain/gradle-8.11.1`
- JDK: `/opt/homebrew/opt/openjdk@21`

These folders are local. Git ignores `.toolchain/`.

## Build

```bash
./scripts/build-wear.sh
```

## Install

```bash
adb install -r wear/app/build/outputs/apk/debug/app-debug.apk
```

Wireless debugging on the watch also works with `adb pair` and `adb connect`.
