# SELinux 3.11 - China versus KiProject vendor differential

Both experiments use Xiaomi 17 platform and KiProject SELinux 30.0 mappings. Only the vendor CIL source is different.

| Result | China vendor | Reference vendor |
|---|---:|---:|
| Strict mode | FAIL | FAIL |
| Neverallow diagnostics | 316 | 316 |
| Compiler with -N | PASS | PASS |

## Normalized compiler diagnostic overlap

- Common neverallow/allow expression combinations: 316
- China-only diagnostic combinations: 0
- Reference-only diagnostic combinations: 0
- Same vendor public versioned policy checksum confirmed from source files; vendor-specific policy source differs.

## Interpretation

The strict SELinux incompatibility is not exclusive to the China vendor. The -N mode is not proof that an enforcing or neverallow-compliant ROM will boot. No security policy rules were weakened or disabled in source ROMs.
The compiler input set contains selected CIL files and lacks certain device/ODM policy and runtime context: treat it as a targeted diagnostic rather than an entire Android build test.

## Examples unique to China

## Examples unique to reference

## Sources
- logs/compat-lab/debian-3_11/selinux/strict.stderr.log
- logs/compat-lab/reference-vendor-3_11/selinux/strict.stderr.log
