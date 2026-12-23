#!/bin/zsh
# Shared paths for OpenFall on this Mac.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export OPENFALL_ROOT="$ROOT"
export JAVA_HOME="${JAVA_HOME:-/opt/homebrew/opt/openjdk@21}"
export ANDROID_HOME="$ROOT/.toolchain/android-sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export PATH="$JAVA_HOME/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/cmdline-tools/latest/bin:$ROOT/.toolchain/gradle-8.11.1/bin:$PATH"
