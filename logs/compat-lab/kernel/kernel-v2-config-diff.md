# Kernel v1 vs kernel v2 config (offline)

Source: verified config output of both 4.19.325 experimental kernel builds.

- Exactly two effective Kconfig changes (no other config differences):
- CONFIG_RMNET_PERF: m to y
- CONFIG_RMNET_SHS: m to y
- Same Android17 BPF loader uname override as kernel v1; this is still a risky untested workaround.
- No Image v2 or runtime has been validated at the time of this report.
- Source kernel, v1 Image, stock vendor and phone unchanged.
