#!/usr/bin/env python3
"""Apply the project's only kernel source change to a BUILD COPY of the tree:
an opt-in Kconfig option that makes uname(2) report a configurable release
string to the Android BPF loader processes when they run as root.

Why: Android 17's netbpfload refuses kernels older than 5.10 before it even
tries to load anything. This kernel is 4.19 with BPF backports. The override
only gets the loader past its version gate; it does not add kernel features.
Scope is deliberately narrow: euid 0 AND comm in {netbpfload, bpfloader,
uprobestats}; every other process sees the real release. Off by default.
Usage: apply-uname-patch.py <kernel tree>"""
import sys
t = sys.argv[1]
p = t + '/kernel/sys.c'
s = open(p, encoding='utf-8').read()
anchor = "SYSCALL_DEFINE1(newuname, struct new_utsname __user *, name)\n{\n\tstruct new_utsname tmp;\n\n\tdown_read(&uts_sem);\n\tmemcpy(&tmp, utsname(), sizeof(tmp));\n\tup_read(&uts_sem);\n"
assert s.count(anchor) == 1, 'newuname anchor not found exactly once'
helper = '''#ifdef CONFIG_BPFLOADER_UNAME_OVERRIDE
/*
 * Report CONFIG_BPFLOADER_UNAME_RELEASE to the Android BPF loader processes
 * (root only). See init/Kconfig. Everything else sees the real release.
 */
static bool bpfloader_uname_override(void)
{
	static const char * const comms[] = { "netbpfload", "bpfloader", "uprobestats" };
	char comm[TASK_COMM_LEN];
	int i;

	if (!uid_eq(current_euid(), GLOBAL_ROOT_UID))
		return false;
	get_task_comm(comm, current);
	for (i = 0; i < ARRAY_SIZE(comms); i++)
		if (!strcmp(comm, comms[i]))
			return true;
	return false;
}
#endif

'''
inject = '''#ifdef CONFIG_BPFLOADER_UNAME_OVERRIDE
	if (bpfloader_uname_override())
		strlcpy(tmp.release, CONFIG_BPFLOADER_UNAME_RELEASE, sizeof(tmp.release));
#endif
'''
s = s.replace(anchor, helper + anchor + inject)
open(p, 'w', encoding='utf-8').write(s)
p = t + '/init/Kconfig'
s = open(p, encoding='utf-8').read()
anchor = 'config UTS_NS\n'
assert s.count(anchor) == 1
s = s.replace(anchor, '''config BPFLOADER_UNAME_OVERRIDE
	bool "Report a different kernel release to Android BPF loaders"
	default n
	help
	  Makes uname(2) return BPFLOADER_UNAME_RELEASE to root processes named
	  netbpfload, bpfloader or uprobestats. Newer Android releases refuse
	  to load BPF programs on kernels below a minimum version. This does
	  NOT add any kernel feature; programs that need missing features will
	  still fail to load. If unsure, say N.

config BPFLOADER_UNAME_RELEASE
	string "Kernel release reported to Android BPF loaders"
	depends on BPFLOADER_UNAME_OVERRIDE
	default "5.10.199"

''' + anchor)
open(p, 'w', encoding='utf-8').write(s)
print('patched kernel/sys.c and init/Kconfig')
