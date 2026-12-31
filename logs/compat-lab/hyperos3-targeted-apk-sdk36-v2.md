# Android SDK 36 targeted HyperOS3 APK signature audit â€” v2

For Android17 API37, using a modern v3.1-aware apksigner. Supersedes old Docker signer status for these APKs.

| Verified | 16 / 16 |

| ROM | Package name | API37 signer valid? | Signer SHA256 |
|---|---|---|---|
| china | com.sohu.inputmethod.sogou.xiaomi | True | 01cb5a64feb3f6169e9dbe9c4304b1a7fab12c92af6814dd5f9892aabc01f0f3 |
| china | com.baidu.input_mi | True | a6ef817bfd6c083442a149856e51036f6912c2db6b6009db8127cdd641e295a9 |
| china | com.iflytek.inputmethod.miui | True | 8e28b81d19efb0065cf017a31f1e86af48c652e4b88cc51e27f592fd3b2c4fc3 |
| china | com.miui.securityinputmethod | True | c9009d01ebf9f5d0302bc71b2fe9aa9a47a432bba17308a3111b75d7b2149025 |
| china | com.android.vending | True | f0fd6c5b410f25cb25c3b53346c8972fae30f8ee7411df910480ad6b2d60db83 |
| china | com.google.android.gms | True | 5f2391277b1dbd489000467e4c2fa6af802430080457dce2f618992e9dfb5402 |
| china | com.google.android.gms.policy_sidecar_aps | True | afee62fb653c9d863d1a6d6046b35225bf6380dd4657b105e8331a1de49f9f91 |
| china | com.miui.securitycenter | True | c9009d01ebf9f5d0302bc71b2fe9aa9a47a432bba17308a3111b75d7b2149025 |
| china | com.android.thememanager | True | c9009d01ebf9f5d0302bc71b2fe9aa9a47a432bba17308a3111b75d7b2149025 |
| eu | com.google.android.inputmethod.latin | True | 7ce83c1b71f3d572fed04c8d40c5cb10ff75e6d87d9df6fbd53f0468c2905053 |
| eu | com.android.vending | True | 7ce83c1b71f3d572fed04c8d40c5cb10ff75e6d87d9df6fbd53f0468c2905053 |
| eu | com.google.android.gms | True | 5f2391277b1dbd489000467e4c2fa6af802430080457dce2f618992e9dfb5402 |
| eu | com.google.android.gms.policy_sidecar_aps | True | afee62fb653c9d863d1a6d6046b35225bf6380dd4657b105e8331a1de49f9f91 |
| eu | com.miui.securitycenter | True | f87bd41b5bf1d78023a823b29a40e08ad3d90e7570c96f01d6a804b47245e869 |
| eu | com.android.thememanager | True | f87bd41b5bf1d78023a823b29a40e08ad3d90e7570c96f01d6a804b47245e869 |
| eu | com.google.android.syncadapters.contacts | True | f0fd6c5b410f25cb25c3b53346c8972fae30f8ee7411df910480ad6b2d60db83 |

Signature is one gate only. EU Xiaomi core apps may have different signing than CNXM and must NOT be transplanted as platform/shared UID packages.
No images modified, and not a bootable ROM.
