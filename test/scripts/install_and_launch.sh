#!/usr/bin/env bash
set -euo pipefail

APK="${1:-apk/original-we-test.apk}"
PKG="com.example.myempty.xray"

if ! command -v adb >/dev/null 2>&1; then
  echo "adb not found" >&2
  exit 1
fi

if [ ! -f "$APK" ]; then
  echo "APK not found: $APK" >&2
  exit 1
fi

echo "[*] devices:"
adb devices

echo "[*] installing $APK"
if ! adb install -r "$APK"; then
  echo "[!] install failed; trying after uninstall" >&2
  adb uninstall "$PKG" || true
  adb install "$APK"
fi

adb logcat -c || true
echo "[*] launching $PKG"
adb shell monkey -p "$PKG" -c android.intent.category.LAUNCHER 1

echo "[*] done; collect logs with:"
echo "    adb logcat -v threadtime | grep -Ei 'miftah|talsec|AndroidRuntime|xray|FATAL|SecurityBlock'"
