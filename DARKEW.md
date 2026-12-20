# DARKEW Runtime — development edition

An independent Android fork of [iDroid](https://github.com/tiann/iDroid) under GPL-3.0-or-later. This is a genuine compatibility-layer experiment, not an HTML imitation. The release base is iDroid 0.11.0 (commit `4dd8a9ade0fcb81839612122e55c1730877cf5cc`).

## Changes
- Android identity: DARKEW Runtime, package `dev.darkew.iosruntime`.
- New dark-blue/cyan Android palette, original geometric icon and boot animation.
- Default 120 Hz ceiling for the guest display, respecting Android's actual display modes and power/graphics limitations.
- Upstream APK auto-updater disabled: these builds must not install upstream packages as updates.
- Real upstream ARM64 compatibility kernel and Apple firmware downloader preserved; unmodified open-source guest and GPU build components are taken from the SHA-256 verified official 0.11.0 release. Android app, ikernel and JNI are rebuilt from pinned source. No Apple firmware is in this repo or APK.

The reproducible source preparation is `darkew/prepare.py` and the packaging is `darkew/build.sh`. The workflow **DARKEW Runtime APK** is manual; its artifact contains a separately signed development APK and checksum. The ephemeral build signing key means different builds may require uninstall/reinstall; back up guest data before doing that. Not yet tested on Xiaomi 15T. This is experimental and stable 120 FPS cannot be guaranteed. App Store encrypted apps remain unsupported; only compatible unencrypted IPA apps can run. Upstream license, authors and dependency notices remain applicable. See the upstream project's trademark and firmware terms. No affiliation with Apple, Google or the upstream contributors.

## v2 — Xiaomi 15T and visual redesign
- New lilac/graphite visual system: onboarding progress rail and controls, device/profile console, separated settings cards, dialog typography, original prism logo and animated boot emblem. Light/dark Android resources are supported.
- If Android identifies Xiaomi 15T (25069PTEBG or Xiaomi 15T), Auto tries real native Vulkan and includes PanVK even if Android hides the Mali device node; excludes Adreno-only Turnip. A recorded native runtime device-loss event can promote PanVK. User-selectable re-probe actions in setup invoke the actual GPU host, not a fictional compatibility flag. The last accepted driver and display limit are displayed; a successful probe is not a guarantee of stable rendering. Small-floor and power constraints are unchanged.
- The build asserts the presence of the PanVK shared object alongside the original Metal/Vulkan runtime. No root, kernel security bypass or proprietary device driver replacement. Native system and PanVK behavior must be checked on the actual device; 120 FPS is not guaranteed.
