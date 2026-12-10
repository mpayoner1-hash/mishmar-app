#!/usr/bin/env bash
# Copies the OCR and face engines into the APK so the door check works offline.
# Each part is optional: if a package can't be fetched the page falls back to the internet copy.
set -u
OUT="${1:-android/app/src/main/assets/www/vendor}"
mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
TMP=$(mktemp -d); cd "$TMP"
TESS=false; FACE=false
if npm pack tesseract.js@5.1.1 tesseract.js-core@5.1.1 @tesseract.js-data/eng @tesseract.js-data/heb >/dev/null 2>&1; then
  for f in *.tgz; do mkdir -p "x_$f" && tar xzf "$f" -C "x_$f"; done
  mkdir -p "$OUT/tesseract/core" "$OUT/tesseract/lang"
  cp x_tesseract.js-5*/package/dist/tesseract.min.js x_tesseract.js-5*/package/dist/worker.min.js "$OUT/tesseract/" 2>/dev/null
  cp x_tesseract.js-core-*/package/tesseract-core*lstm.wasm.js "$OUT/tesseract/core/" 2>/dev/null
  L=$(find . -path '*best_int*' -name 'eng.traineddata.gz' | head -1); [ -z "$L" ] && L=$(find . -name 'eng.traineddata.gz' | head -1)
  [ -n "$L" ] && cp "$L" "$OUT/tesseract/lang/"
  H=$(find . -path '*best_int*' -name 'heb.traineddata.gz' | head -1); [ -z "$H" ] && H=$(find . -name 'heb.traineddata.gz' | head -1)
  [ -n "$H" ] && cp "$H" "$OUT/tesseract/lang/"
  if [ -f "$OUT/tesseract/tesseract.min.js" ] && [ -f "$OUT/tesseract/worker.min.js" ] && ls "$OUT"/tesseract/core/*.wasm.js >/dev/null 2>&1 && [ -f "$OUT/tesseract/lang/eng.traineddata.gz" ]; then TESS=true; fi
fi
if npm pack @vladmandic/face-api@1.7.15 >/dev/null 2>&1; then
  mkdir -p xf && tar xzf vladmandic-face-api-1.7.15.tgz -C xf
  mkdir -p "$OUT/face/model"
  cp xf/package/dist/face-api.js "$OUT/face/" 2>/dev/null
  for m in tiny_face_detector_model face_landmark_68_model face_recognition_model; do cp xf/package/model/$m* "$OUT/face/model/" 2>/dev/null; done
  if [ -f "$OUT/face/face-api.js" ] && ls "$OUT"/face/model/face_recognition_model*.json >/dev/null 2>&1 && ls "$OUT"/face/model/tiny_face_detector_model*.json >/dev/null 2>&1; then FACE=true; fi
fi
echo "{\"tess\":$TESS,\"face\":$FACE}" > "$OUT/vendor.json"
ls xf/package/model 2>/dev/null | head -30; echo "vendor: tess=$TESS face=$FACE"; find "$OUT" -type f | sed "s|$OUT/||" | sort | head -40; du -sh "$OUT"
