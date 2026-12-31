# Direct Android 17 resources.arsc locale configs — core HyperOS UI

Read-only APK SHA256 checked. ResTable_type locale resource configurations are enumerated without depending on older aapt, which cannot parse Android17 Settings and SystemUI.
**vi resource presence is not proof that UI text is translated or app works on munch.**

| Application | ResTable read | vi resource type configurations | Earlier aapt vi |
|---|---|---:|---|
| Android framework | PARSED_ARSC_RESOURCE_CONFIGS_ONLY | 0 | None |
| System Settings | PARSED_ARSC_RESOURCE_CONFIGS_ONLY | 0 | None |
| HyperOS SystemUI | PARSED_ARSC_RESOURCE_CONFIGS_ONLY | 0 | None |
| SecurityCenter | PARSED_ARSC_RESOURCE_CONFIGS_ONLY | 0 | False |
| ThemeManager | PARSED_ARSC_RESOURCE_CONFIGS_ONLY | 0 | False |
| Launcher | PARSED_ARSC_RESOURCE_CONFIGS_ONLY | 1 | True |
| Camera | PARSED_ARSC_RESOURCE_CONFIGS_ONLY | 2 | True |
| Xiaomi Settings | PARSED_ARSC_RESOURCE_CONFIGS_ONLY | 3 | True |
| Browser | PARSED_ARSC_RESOURCE_CONFIGS_ONLY | 3 | True |
| Contacts | PARSED_ARSC_RESOURCE_CONFIGS_ONLY | 6 | True |
| File Explorer | PARSED_ARSC_RESOURCE_CONFIGS_ONLY | 2 | True |

AAPT result discrepancies: 0; unresolved table parsers: 0.
No APK translations patched, SecurityCenter/ThemeManager not replaced, no images or phone modified.
