# Build status

Date: 2026-12-23

## Done on this Mac

- Command-line Android SDK lives in `.toolchain/android-sdk`.
- Wear debug APK built: `wear/app/build/outputs/apk/debug/app-debug.apk`.
- Kotlin detector unit tests: 2 passed.
- Python detector and gateway tests: 7 passed.
- Wear OS 4 emulator (`openfall_wear`) installed the APK.
- SOS on the emulator posted to the gateway over WiFi.
- Injected fall on the emulator: impact, still wrist, Are you OK?, countdown, then gateway fall alert with peak 3.87 g.

## Not done

- No physical watch was attached.
- Telegram, Signal, WhatsApp, mail, and SIP stayed disabled. No credentials were present.
- Android Studio is still not installed. The command-line build does not need it.

## Live channel check

1. Put credentials in `gateway/config.json`.
2. Enable the channel.
3. Start `./scripts/run-gateway.sh`.
4. Tap SOS on the watch.
