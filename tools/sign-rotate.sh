#!/usr/bin/env bash
# Signs an APK so that phones with the old key take the update and move to the new key. Usage: sign-rotate.sh <key folder> <apk>
set -euo pipefail
K="$1"; A="$2"
S=$(ls -d "$ANDROID_HOME"/build-tools/* | sort -V | tail -1)
NA="${NEW_ALIAS:-yomi}"; OA="${OLD_ALIAS:-mishmar}"
"$S/apksigner" rotate --out "$K/lineage" \
  --old-signer --ks "$K/old.ks" --ks-key-alias "$OA" --ks-pass "file:$K/old.pass" \
  --new-signer --ks "$K/new.ks" --ks-key-alias "$NA" --ks-pass "file:$K/new.pass"
"$S/zipalign" -f -p 4 "$A" "$A.al"; mv "$A.al" "$A"
"$S/apksigner" sign --ks "$K/old.ks" --ks-key-alias "$OA" --ks-pass "file:$K/old.pass" \
  --next-signer --ks "$K/new.ks" --ks-key-alias "$NA" --ks-pass "file:$K/new.pass" \
  --lineage "$K/lineage" --rotation-min-sdk-version 28 "$A"
rm -f "$A.idsig"
"$S/apksigner" verify --verbose --print-certs "$A" | grep -v "^WARNING" | head -20
