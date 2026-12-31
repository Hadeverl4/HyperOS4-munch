# AOSP checkvintf host CLI source-contract audit (2026-11-20)

**Status: SOURCE-LEVEL CLI FIX ONLY. Official checkvintf not compiled or run; 86 offline input files remain incomplete for APEX/ODM/runtime, and port is NOT FLASHABLE.**

- Trusted upstream: Google AOSP platform/system/libvintf, pinned commit `9a095008eaf2b4ac7cb6e9d2da6aeca596f04062`; source archive SHA256 `ac50930d20387f3b1124c0acfde5af7fa891f3fda5d75bbdbbff4bc65eae052e`.
- In pinned `check_vintf.cpp`, line 555 computes a *value* `auto dirmap = getDirmap(iterateValues(args, DIR_MAP));`. Line 581 then appends `DIR_MAP` from `--rootdir` to the argument multimap, but does **not** recompute the already-created `dirmap`. Line 593 checks `if (dirmap.empty())`; a `--rootdir`-only invocation can therefore reject the command as missing a directory mapping. This is an inference from the pinned C++ source, not an observed binary execution.
- In pinned `include-host/vintf/Dirmap.h`, lines 30-38 and 43-44 parse `/ : path` using ':' and return a newly constructed map. Explicit `--dirmap /:/stage/root` is parsed before the empty-map check and does not rely on the source's late `--rootdir` insertion.
- In pinned `check_vintf.cpp`, lines 237-315 handle `--kernel <version>:<config>`, and lines 200-207 declare `--property` and `--dirmap`; exact CLI tokens are tracked in the stage manifest and JSON report.

## Corrected command for an isolated Linux sandbox, AFTER obtaining a trusted host executable

```bash
checkvintf --check-compat --dirmap /:/stage/root \
  --kernel 4.19.157:/stage/kernel/config \
  --property ro.product.first_api_level=31
```

The directory `/stage` is a **future read-only mount point**, not a created Docker container or a command execution result. The stage remains `work/compat-lab/checkvintf-input-v1` with 86 SHA256-verified input files. Existing staged inputs are untouched; only the command metadata and documentation were corrected.

**Outstanding:** acquire/build and independently verify the actual AOSP host executable; inventory and activate all needed donor/vendor APEX VINTF fragments (via the proper host APEX workflow); complete ODM/SKU property data; evaluate genuine kernel/HAL/runtime compatibility and official SELinux source policy. Do not treat eventual success on an incomplete tree as release approval.

## CORRECTION (2026-11-20, CP-0189 / CP-0194)

The command above is WRONG. A real run of the android17-release checkvintf showed that `--dirmap /:/stage/root` (and `--rootdir`) never resolves any path: `HostFileSystem::resolve()` matches `prefix + "/"`, i.e. `"//"`; result `Cannot resolve path`, exit 70. Each partition must be mapped separately (`/system`, `/vendor`, `/product`, `/system_ext`, `/odm`, `/apex`). The stage manifest, stage script and QA gate now record the per-partition command. Real results: `logs/compat-lab/checkvintf-a17-report.md`.
