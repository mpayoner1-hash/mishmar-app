#!/usr/bin/env bash
# Copies the OCR engine into the APK so payslip/receipt reading works offline.
# Each part is optional: if a package can't be fetched the page falls back to the internet copy.
set -u
OUT="${1:-android/app/src/main/assets/www/vendor}"
mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
TMP=$(mktemp -d); cd "$TMP"
TESS=false
if npm pack tesseract.js@5.1.1 tesseract.js-core@5.1.1 @tesseract.js-data/eng @tesseract.js-data/heb @tesseract.js-data/ara >/dev/null 2>&1; then
  for f in *.tgz; do mkdir -p "x_$f" && tar xzf "$f" -C "x_$f"; done
  mkdir -p "$OUT/tesseract/core" "$OUT/tesseract/lang"
  cp x_tesseract.js-5*/package/dist/tesseract.min.js x_tesseract.js-5*/package/dist/worker.min.js "$OUT/tesseract/" 2>/dev/null
  cp x_tesseract.js-core-*/package/tesseract-core*lstm.wasm.js "$OUT/tesseract/core/" 2>/dev/null
  L=$(find . -path '*best_int*' -name 'eng.traineddata.gz' | head -1); [ -z "$L" ] && L=$(find . -name 'eng.traineddata.gz' | head -1)
  [ -n "$L" ] && cp "$L" "$OUT/tesseract/lang/"
  H=$(find . -path '*best_int*' -name 'heb.traineddata.gz' | head -1); [ -z "$H" ] && H=$(find . -name 'heb.traineddata.gz' | head -1)
  [ -n "$H" ] && cp "$H" "$OUT/tesseract/lang/"
  # Arabic, for rosters whose names are written in Arabic
  A=$(find . -path '*best_int*' -name 'ara.traineddata.gz' | head -1); [ -z "$A" ] && A=$(find . -name 'ara.traineddata.gz' | head -1)
  [ -n "$A" ] && cp "$A" "$OUT/tesseract/lang/"
  if [ -f "$OUT/tesseract/tesseract.min.js" ] && [ -f "$OUT/tesseract/worker.min.js" ] && ls "$OUT"/tesseract/core/*.wasm.js >/dev/null 2>&1 && [ -f "$OUT/tesseract/lang/eng.traineddata.gz" ]; then TESS=true; fi
fi
echo "{\"tess\":$TESS}" > "$OUT/vendor.json"
echo "vendor: tess=$TESS"; find "$OUT" -type f | sed "s|$OUT/||" | sort | head -40; du -sh "$OUT"
