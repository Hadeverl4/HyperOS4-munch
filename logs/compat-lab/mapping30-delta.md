# Munch stock versus KiProject: SELinux 30.0 mapping delta

Read-only diff of original munch China HyperOS1 (Android14) platform mapping and modified KiProject Android17 reference mappings. This is NOT a deployable security-policy patch.

| Source | Stock vs KiProject SHA256 same? | Lines added | Lines removed |
|---|---|---:|---:|
| system | NO | 39 | 8 |
| system_ext | NO | 96 | 0 |
| product | NO | 6 | 0 |

The KiProject reference adds public type aliases and compatibility attributes. These differences may help with type resolution, but strict neverallow checks still fail (316 errors) for both vendor variants.
Do not blindly replay this diff against pudding: platform and system_ext/product policy differ. Inspect declarations and run full policy compilation with kernel/ODM context.

Sources: logs/vintf/unpacked/munch-system*, logs/reference-ki/unpacked/ki-system*.
Patch text is a research comparison only and is not a tool-executable installer.
