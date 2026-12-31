# Staged inputs for the official AOSP checkvintf

This is a SHA256 verified offline VINTF experiment (v3) + stock munch embedded kernel configuration. It is not a ROM image and cannot be flashed.

Command (each partition mapped separately; /empty/odm and /empty/apex are existing empty directories):

    checkvintf --check-compat --dirmap /system:/stage/root/system --dirmap /vendor:/stage/root/vendor --dirmap /product:/stage/root/product --dirmap /system_ext:/stage/root/system_ext --dirmap /odm:/empty/odm --dirmap /apex:/empty/apex --kernel 4.19.157:/stage/kernel/config --property ro.product.first_api_level=31

A root mapping (--dirmap /:<root> or --rootdir) does NOT work: HostFileSystem::resolve() matches prefix + "/", i.e. "//". Observed: Cannot resolve path, exit 70.

Real result with the android17-release build (tools/compat-lab/checkvintf-a17/run-host.sh): INCOMPATIBLE, exit 65. See logs/compat-lab/checkvintf-a17-report.md. APEX fragments, ODM/SKU and runtime-specific data are still incomplete.

Requirements and missing data are recorded in manifest.json. No device access or firmware modification.
