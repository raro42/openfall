# Can a watch install OpenFall from a URL?

Date: 2026-12-23

## Short answer

No. A stock Wear OS watch cannot open a URL and install OpenFall by itself.

The watch has no normal browser install flow like a phone.
OpenFall does not host the APK yet.
The gateway serves alerts, not the APK.

## What works

| Method | Watch opens a URL? | Needs a computer? |
| --- | --- | --- |
| `adb install` | No | Yes, or a phone with an ADB app |
| Play Store | No | No, after the app is published |
| Watch installer app, then upload from a phone or Mac browser | The other device opens the URL. The watch confirms install. | No computer if the installer is already on the watch |

Installer apps such as Wear APK Install, WearLoad, or Pakkit can receive an APK over WiFi.
Those apps must already be on the watch.
The first install of that helper still needs Play Store or adb.

## Why a plain APK link fails

1. Many Wear OS watches have no full browser.
2. Wear OS hides or limits Install unknown apps.
3. A downloaded file does not start the package installer by itself.

## Practical path for this POC

Use wireless `adb install` as in `docs/real-device-test.md`.

A later change could add `GET /openfall.apk` on the gateway.
That would help a helper installer. It would still not make a stock watch install from a tapped link.
