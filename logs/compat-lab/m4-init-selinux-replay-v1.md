# M4 reproducing A17 init-equivalent split policy CIL compilation

**Offline only, NOT FLASHABLE. Host secilc binary pinned. No system image edited.**

| Case | Init -N link | Policy bytes | SHA256 | Strict neverallow blocks |
|---|---|---:|---|---:|
| stock-original | 0 | 1342861 | 8a00fbe8dba6e3286348b156786b0624fdc26061f4300ebd41d60ee50f4557ad | 203 |
| a17-stock30 | 0 | 1701548 | f96e77ad1ed1b6aa37b20ccf0425530e44d545e013b21c064dc65125cb6b82de | 314 |
| a17-reference30 | 0 | 1707937 | fa14aa0bfda49baba3ba3da5c200c86bd6b39fdce1d04711e304a25fcd6c6e6e | 316 |
| a17-patch-v4 | 0 | 1714381 | 68fc5a11c6030aa9c94c6366c840fe5ebccfc4ca7cce0daca3ea6055ad1dd805 | 316 |

Existing donor Android17 + v4 CIL mappings **reproduces the init-equivalent link**, but strict security neverallow diagnostic count remains nonzero. Stock alone also has 203 host-strict diagnostic blocks; neither result is an official on-device CTS / security pass.

Next: inspect first-stage property and SELinux context loading, stage versioned mapping only in isolated PC image if justified, reconcile charging DTBO and vendor early audio modules.
