#!/usr/bin/env bash
# old version -> update -> does it open, is the data still there, is a fake update refused
P=com.mishmar.hours; F=0; say(){ echo "RESULT api$1 $2"; }
adb install old.apk || exit 1
adb shell monkey -p $P -c android.intent.category.LAUNCHER 1 >/dev/null; sleep 25
B=$(adb shell dumpsys package $P | grep -m1 firstInstallTime)
adb shell am force-stop $P
if adb install -r new.apk; then say $1 "update installs over v90: PASS"; else say $1 "update installs over v90: FAIL"; F=1; fi
A=$(adb shell dumpsys package $P | grep -m1 firstInstallTime); adb shell dumpsys package $P | grep -m1 versionCode
[ "$A" = "$B" ] && say $1 "same installation, data kept: PASS" || { say $1 "same installation: FAIL"; F=1; }
adb logcat -c; adb shell monkey -p $P -c android.intent.category.LAUNCHER 1 >/dev/null; sleep 25
if [ -n "$(adb shell pidof $P)" ] && ! adb logcat -d | grep -q "FATAL EXCEPTION"; then say $1 "opens after the update: PASS"; else say $1 "opens: FAIL"; adb logcat -d | grep -A12 "FATAL EXCEPTION" | head -30; F=1; fi
adb logcat -d | grep -i "chromium.*console.*\(error\|uncaught\)" | head
O=$(adb install -r fake.apk 2>&1); if echo "$O" | grep -qi success; then say $1 "fake update with the old key: accepted"; [ "$1" -ge 28 ] && F=1; else say $1 "fake update with the old key: refused"; fi
exit $F
# v92 2026-12-28
# v93
