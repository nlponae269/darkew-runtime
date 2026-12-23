#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
ROOT="$(realpath "${1:?upstream source checkout}")"
OUT="$(realpath -m "${2:?output directory}")"
KIT="$(cd "$(dirname "$0")" && pwd)"
export VERSION_NAME=0.11.0-darkew.4.1 VERSION_CODE=11005
cd "$ROOT"
python3 "$KIT/prepare.py" "$ROOT"
python3 "$KIT/v4.py" prepare "$ROOT"
# Recompile ikernel and the Android JNI libraries with the new identity.
scripts/build.sh
REL="$(mktemp --suffix=.apk)"
trap 'rm -f "$REL"' EXIT
curl --fail --location --retry 3 'https://github.com/tiann/iDroid/releases/download/v0.11.0/iDroid-v0.11.0.apk' -o "$REL"
echo "27369108944b10dbbcd2ed744eb497fe0f6a691b36a92b3a4f38b01d12616e7c  $REL" | sha256sum -c -
BT="$ANDROID_HOME/build-tools/$(ls "$ANDROID_HOME/build-tools" | sort -V | tail -1)"
"$BT/apksigner" verify "$REL"
# The upstream build script's initial stage compiles resources, Java, DEX and native Android
# entrypoints. Stop before its Xcode-dependent guest packaging, since the identical release
# already supplies the open-source guest binaries, GPU stack and license notices.
sed '/^# Hardware rendering, where it is built/,$d' scripts/build-apk.sh > scripts/darkew-build-panel.sh
grep -q 'libidroidrelay.so' scripts/darkew-build-panel.sh
bash scripts/darkew-build-panel.sh
python3 - "$REL" build/apk/base.apk <<'PACK'
import sys, zipfile
original, target = sys.argv[1:]
with zipfile.ZipFile(original) as src, zipfile.ZipFile(target, "a") as out:
    existing = set(out.namelist())
    for item in src.infolist():
        name = item.filename
        if not (name.startswith("assets/") or name.startswith("lib/arm64-v8a/")) or name in existing or item.is_dir():
            continue
        data = src.read(item)
        if name.startswith("lib/") and any(x in data for x in (b"dev.idroid.panel", b"dev/idroid/panel", b"Java_dev_idroid_panel")):
            raise SystemExit(f"Unchanged native library has old Android package references; rebuild required: {name}")
        out.writestr(item, data)
        existing.add(name)
    required = ("lib/arm64-v8a/libikernel.so", "lib/arm64-v8a/libidroidpanel.so",
                "lib/arm64-v8a/libfwprep.so", "lib/arm64-v8a/libgpuhost.so",
                "lib/arm64-v8a/libreims_vgpu.so", "lib/arm64-v8a/libidroid_vulkan.so",
                "lib/arm64-v8a/libvulkan_panfrost.so",
                "assets/LICENSE", "assets/NOTICES.txt")
    missing = set(required) - existing
    if missing: raise SystemExit(f"Missing components: {missing}")
    out.writestr("assets/DARKEW-SOURCE.txt", "DARKEW Runtime\nGPL-3.0-or-later, based on iDroid v0.11.0, commit 4dd8a9ade0fcb81839612122e55c1730877cf5cc\nSource: https://github.com/nlponae269/darkew-runtime\nUnchanged guest and graphics release binaries: https://github.com/tiann/iDroid/releases/tag/v0.11.0\nNo Apple firmware is included.\n")
PACK
bash "$KIT/v4_pack.sh" build/apk/base.apk "$OUT"
mkdir -p "$OUT"
"$BT/zipalign" -P 16 -f 4 build/apk/base.apk build/apk/darkew-aligned.apk
keytool -genkeypair -keystore build/darkew-debug.keystore -storepass android -keypass android -alias darkew -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=DARKEW Runtime Development"
"$BT/apksigner" sign --ks build/darkew-debug.keystore --ks-pass pass:android --key-pass pass:android --out "$OUT/DARKEW-Runtime-0.11.0-v4.1-AndroidVM.apk" build/apk/darkew-aligned.apk
"$BT/apksigner" verify --verbose "$OUT/DARKEW-Runtime-0.11.0-v4.1-AndroidVM.apk"
"$BT/aapt2" dump badging "$OUT/DARKEW-Runtime-0.11.0-v4.1-AndroidVM.apk" > "$OUT/APK-info.txt"
head -n 8 "$OUT/APK-info.txt"
grep -q "package: name='dev.darkew.iosruntime'" "$OUT/APK-info.txt"
(cd "$OUT" && sha256sum DARKEW-Runtime-0.11.0-v4.1-AndroidVM.apk > SHA256SUMS)
