# HyperOS 4 munch — Full animation with adaptive rendering (plan v1)

Status: DESIGN / NOT INTEGRATED / NOT TESTED ON DEVICE. Date 2026-11-21. Keep HyperOS 4 CNXM pudding Android 17 donor baseline. No changes to boot/ROM images, launcher APK, system properties, SELinux or phone under this task.

## Goal

Preserve the **animation repertoire** (app opening/closing, home return, gestures, recents overview, icon and folder transitions) even when the device is classed as lower-tier. Decouple *animation availability* from *rendering quality*, to avoid equating "full animation" with always-full-resolution blur, high alpha overdraw and expensive compositing. Do NOT promise full effects at full fidelity or stable 120fps without hardware measurements.

## Current project evidence / important limits

- HyperOS4 donor base and `product v4` are OFFLINE trial work; no validated live launcher from our project yet.
- Local `research/kiproject-HOS4-port-hongkong.zip` manifest claims a Rust launcher + HyperLauncherExt, SurfaceFlinger blur/backpressure/timers, and graphical changes, but `device_boot_tested=false` and `device_installer_tested=false`. These are reference claims, not compatibility/safety proofs. In particular, avoid copying its OC/UV, FBE-decryption, SUSFS, CorePatch or broad SELinux edits just for animation.
- The project has no verified modified launcher `com.miui.home` for Android17 `munch`; we must first extract and audit original target/donor and verify signatures, shared UID, native libraries and required services.
- Community examples: https://github.com/alhasanayon26/HyperOS-Lite-Launcher discusses retaining app transitions with reduced blur; https://github.com/Mods-Center/HyperOS-Rust-Launcher-Mod discusses full animations independent of low-end classifications. These are **untrusted technical leads**, not safe drops-in or tested source/binary compatibility.

## Three logical profiles — user-facing designs, not active settings

| Profile | Motion / gestures | Rendering strategy | Trigger |
| --- | --- | --- | --- |
| Full Motion Balanced (default) | All supported animations; original timing/curves | Adaptive blur resolution and radius within tested limits, reuse safe layers/snapshots where supported; no aggressive overdraw | 60/90/120Hz based on observed device/display capability and thermal headroom |
| Full Motion Performance (lower-end) | Same animation *types* and interactions; no feature cut | Reduce blur shader/downscale and shadow quality; cache expensive backgrounds; preserve text/icon clarity; avoid layout during transforms | Lower available GPU budget, memory pressure or persistent measured jank |
| Full Motion Quality (capable devices) | Same animation types | Original/high-quality blur, shadows, compositor effects only if frame budgets verified | Opt-in after device test and temperature stability |

Never force `persist.sys.computility.cpulevel` or `gpulevel`, device-model spoof, unsafe GPU clocks, driver overrides, HWC bypass, SELinux permissive or large property sets as universal tweaks. Feature gates should be scoped to exact launcher version, preferably reversible, and verified without signature/system-service failures.

## Ordered implementation / acceptance

1. Inventory donor `com.miui.home` APK, any Rust component and HyperLauncherExt, dependencies, version and signatures. Diff against compatible reference. Do not transplant entire mod APK.
2. Map feature gates to their controlling layer: launcher-only capability check vs system/framework vs compositor/GPU. Record exact file/class/property before modification. Reversible overlay/feature flag only if supported by build.
3. Make a *staged, non-flashable* profile in the build pipeline, gated off by default until safe validation. Keep full motion sequences enabled for all profiles; swap only heavy rendering implementation/quality.
4. Verify offline APK/ELF/resources, versioned integration, permission/signature constraints; add QA gate for launcher integrity, no repeated `com.miui.home`/SystemUI/`system_server` crash, and restore strategy.
5. On a separately approved and recoverable test device only, benchmark 20 repeated cycles each: opening/closing apps, quick swipe home, recents enter/exit, app switching, folders, wallpaper and unlock; compare stock/balanced/performance/quality at ambient/warm state.
6. Record Perfetto FrameTimeline present/janky frames, app render/UI-thread and GPU finish times, visible refresh rate, memory/low-memory kills, thermal throttling, and battery impact. Use `dumpsys gfxinfo com.miui.home framestats` only where meaningful; prefer Perfetto for compositor-caused jank.
7. Acceptance thresholds are *targets for validation*, not achieved results: no crash/bootloop; 0 missing animations; within vsync budgets 16.67ms@60Hz / 11.11ms@90Hz / 8.33ms@120Hz where supported; reduce jank versus baseline and avoid major thermal/memory regression. A profile only becomes default with repeatable measured evidence.
8. Preserve 8 pre-existing ROM QA release blockers. Launcher animation acceptance does not waive kernel, VINTF, SELinux, APEX/VNDK, HAL or actual boot-test blockers.

Sources: official Android Perfetto FrameTimeline https://github.com/google/perfetto/blob/main/docs/data-sources/frametimeline.md ; Android UI jank investigation https://developer.android.com/studio/profile/jank-detection ; refresh-rate framework https://developer.android.com/develop/ui/views/animations/adaptive-refresh-rate .

**Next practical task:** identify actual launcher package in HyperOS4 product/system partitions with read-only extraction, inventory version/signature, then propose a minimal reversible feature-gate and dynamic blur proof of concept in an isolated offline staging tree. No claim of success until independently tested.
