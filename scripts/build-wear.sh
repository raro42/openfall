#!/bin/zsh
set -euo pipefail
source "$(dirname "$0")/env.sh"
cd "$OPENFALL_ROOT/wear"
if [ ! -f local.properties ]; then
  echo "sdk.dir=$ANDROID_HOME" > local.properties
fi
if [ -x ./gradlew ]; then
  ./gradlew :app:assembleDebug :app:testDebugUnitTest
else
  gradle :app:assembleDebug :app:testDebugUnitTest
fi
echo "APK: $OPENFALL_ROOT/wear/app/build/outputs/apk/debug/app-debug.apk"
