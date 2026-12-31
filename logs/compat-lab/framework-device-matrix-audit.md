# Munch device matrix vs extracted framework manifests and per-service fragments (offline)

**INCOMPLETE: Not checkvintf; APEX-provided manifests not yet included.**

Requested VNDK versions: 30. Requested System SDK versions: 30

| Framework | Fragment XML files | Required HIDL declared | Required HIDL absent after fragments | VNDK declaration satisfied | System SDK declaration satisfied |
|---|---:|---:|---:|---|---|
| pudding-Android17-donor | 19 | 6 | 1 | False | True |
| munch-Android14-stock | 12 | 7 | 0 | True | True |
| KiProject-reference | 19 | 6 | 1 | True | True |

## pudding-Android17-donor missing HALs (extracted configs only)
- android.frameworks.schedulerservice@1.0::ISchedulingPolicyService/default

## munch-Android14-stock missing HALs (extracted configs only)

### Invalid XML fragments (not silently normalized)
- /stock/munch-system_ext/etc/vintf/manifest/atcmdfwd-saidl.xml SHA256 38c7de4813d605d2130ee7967ffebcd79a9ccd1ff8bd7bed67ca4e75a17e3163: Invalid XML source /stock/munch-system_ext/etc/vintf/manifest/atcmdfwd-saidl.xml first_bytes=2f2a0a202a20436f707972696768742028632920 error=not well-formed (invalid token): line 1, column 0
- /stock/munch-system_ext/etc/vintf/manifest/vendor.qti.qesdsys.service.xml SHA256 7834325792417d9c9b3d221e5acffd1182f098c6b85d6c920202e09544f9cc5b: Invalid XML source /stock/munch-system_ext/etc/vintf/manifest/vendor.qti.qesdsys.service.xml first_bytes=2f2a2a0a202a20436f7079726967687420286329 error=not well-formed (invalid token): line 1, column 0

## KiProject-reference missing HALs (extracted configs only)
- android.frameworks.schedulerservice@1.0::ISchedulingPolicyService/default

## Limitations
- HIDL same-major and later-minor compatibility approximation, NOT libvintf.
- APEX-supplied VINTF fragments are omitted: missing HAL in these files is not a confirmed runtime failure.
- VNDK XML declarations alone are not proof of signed and activated VNDK30 APEX or linker compatibility.
- No device, ROM image, or protected source modified.
