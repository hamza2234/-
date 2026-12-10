#!/usr/bin/env bash
set -euo pipefail

OUT="${1:-miftah-logcat.txt}"

if ! command -v adb >/dev/null 2>&1; then
  echo "adb not found" >&2
  exit 1
fi

adb logcat -d -v threadtime \
  | grep -Ei 'miftah|talsec|AndroidRuntime|xray|FATAL|SecurityBlock|zycr|ApkVerifier|keystore' \
  > "$OUT" || true

echo "written: $OUT"
echo "lines: $(wc -l < "$OUT")"
