#!/system/bin/sh
# Run munch-bootctl from TWRP's own recovery process (through 'twrp cmd', i.e. an openrecoveryscript "cmd"),
# not from the adb shell: the KiProject kernel's baseband_guard LSM denies GPT writes (/dev/block/sdX) from any
# process exec'd from u:r:su:s0 / magisk / ksu, and the TWRP adb shell runs as u:r:su:s0.
# Usage (adb shell in TWRP, after pushing the binary to /tmp/munch-bootctl and this file to /tmp):
#   twrp cmd "sh /tmp/twrp-ors-run.sh status"            (read only)
#   twrp cmd "sh /tmp/twrp-ors-run.sh mark-successful"   (marks the current slot successful)
#   cat /tmp/munch-bootctl.out
case "$1" in status|mark-successful) ;; *) echo "bad mode: $1" > /tmp/munch-bootctl.out; exit 2 ;; esac
{
  echo "mode: $1"
  echo "context: $(cat /proc/self/attr/current)"
  LD_LIBRARY_PATH=/vendor/lib64:/system/lib64 /tmp/munch-bootctl "$1"
  echo "exit: $?"
} > /tmp/munch-bootctl.out 2>&1
