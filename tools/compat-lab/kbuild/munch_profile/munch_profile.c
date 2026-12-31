// SPDX-License-Identifier: GPL-2.0
/*
 * munch_profile - simple CPU performance profiles for the HyperOS4-munch project kernel (Redmi K40S / POCO F4, SM8250 kona).
 *
 * Modes (written to /sys/kernel/munch_profile/mode or /proc/munch_profile):
 *   0 = battery     : caps each cluster below its maximum
 *   1 = balanced    : no cap, no floor (default; the hardware maximum is available, schedutil decides)
 *   2 = performance : no cap, raises the minimum frequency of each cluster
 * Thermal protection is NOT handled here: LMh (dcvsh), the thermal framework cooling devices and the vendor thermal
 * daemon keep lowering the frequency when the device is hot, because they act after this policy notifier.
 *
 * Implementation: a CPUFREQ_POLICY_NOTIFIER on CPUFREQ_ADJUST clamps policy->min/max per cluster; changing the mode calls
 * cpufreq_update_policy() for the first CPU of each cluster. Clusters: cpu0-3 silver, cpu4-6 gold, cpu7 prime.
 */
#include <linux/cpu.h>
#include <linux/cpufreq.h>
#include <linux/init.h>
#include <linux/kernel.h>
#include <linux/kobject.h>
#include <linux/module.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/sysfs.h>
#include <linux/uaccess.h>

#define NR_MODES	3
#define NR_CLUSTERS	3

static const char * const mode_names[NR_MODES] = { "battery", "balanced", "performance" };
static const unsigned int first_cpu[NR_CLUSTERS] = { 0, 4, 7 };

/* kHz, 0 = no limit. Values are clamped by the cpufreq table, so they need not be exact table entries. */
static unsigned int cap_khz[NR_MODES][NR_CLUSTERS] = {
	{ 1612800, 1689600, 1958400 },	/* battery */
	{ 0, 0, 0 },			/* balanced */
	{ 0, 0, 0 },			/* performance */
};
static unsigned int floor_khz[NR_MODES][NR_CLUSTERS] = {
	{ 0, 0, 0 },
	{ 0, 0, 0 },
	{ 1036800, 1286400, 1478400 },
};

static int cur_mode = 1;
static DEFINE_MUTEX(mode_lock);

static int cluster_of(unsigned int cpu)
{
	if (cpu >= 7)
		return 2;
	if (cpu >= 4)
		return 1;
	return 0;
}

static int munch_profile_notify(struct notifier_block *nb, unsigned long val, void *data)
{
	struct cpufreq_policy *policy = data;
	int c, m = READ_ONCE(cur_mode);
	unsigned int cap, flr;

	if (val != CPUFREQ_ADJUST)
		return NOTIFY_OK;
	c = cluster_of(policy->cpu);
	cap = cap_khz[m][c];
	flr = floor_khz[m][c];
	if (cap)
		cpufreq_verify_within_limits(policy, 0, cap);
	if (flr && policy->min < flr)
		policy->min = min(flr, policy->max);
	return NOTIFY_OK;
}

static struct notifier_block munch_profile_nb = {
	.notifier_call = munch_profile_notify,
};

static void apply_mode(void)
{
	int c;

	get_online_cpus();
	for (c = 0; c < NR_CLUSTERS; c++)
		if (cpu_online(first_cpu[c]))
			cpufreq_update_policy(first_cpu[c]);
	put_online_cpus();
}

static int set_mode(int m)
{
	if (m < 0 || m >= NR_MODES)
		return -EINVAL;
	mutex_lock(&mode_lock);
	WRITE_ONCE(cur_mode, m);
	apply_mode();
	mutex_unlock(&mode_lock);
	pr_info("munch_profile: %s mode active\n", mode_names[m]);
	return 0;
}

static int parse_mode(const char *buf)
{
	int i, v;

	for (i = 0; i < NR_MODES; i++)
		if (sysfs_streq(buf, mode_names[i]))
			return i;
	if (kstrtoint(buf, 10, &v))
		return -EINVAL;
	return v;
}

static ssize_t mode_show(struct kobject *kobj, struct kobj_attribute *attr, char *buf)
{
	int m = READ_ONCE(cur_mode);

	return scnprintf(buf, PAGE_SIZE, "%d (%s)\n", m, mode_names[m]);
}

static ssize_t mode_store(struct kobject *kobj, struct kobj_attribute *attr, const char *buf, size_t count)
{
	int ret = set_mode(parse_mode(buf));

	return ret ? ret : count;
}

static ssize_t available_modes_show(struct kobject *kobj, struct kobj_attribute *attr, char *buf)
{
	return scnprintf(buf, PAGE_SIZE, "0: battery\n1: balanced\n2: performance\n");
}

static ssize_t limits_show(struct kobject *kobj, struct kobj_attribute *attr, char *buf)
{
	int m = READ_ONCE(cur_mode), c, n = 0;

	for (c = 0; c < NR_CLUSTERS; c++)
		n += scnprintf(buf + n, PAGE_SIZE - n, "cluster%d cpu%u cap=%u floor=%u\n", c, first_cpu[c], cap_khz[m][c], floor_khz[m][c]);
	return n;
}

static struct kobj_attribute mode_attr = __ATTR(mode, 0664, mode_show, mode_store);
static struct kobj_attribute avail_attr = __ATTR_RO(available_modes);
static struct kobj_attribute limits_attr = __ATTR_RO(limits);
static struct attribute *munch_profile_attrs[] = { &mode_attr.attr, &avail_attr.attr, &limits_attr.attr, NULL };
static const struct attribute_group munch_profile_group = { .attrs = munch_profile_attrs };
static struct kobject *munch_profile_kobj;

static int proc_show(struct seq_file *m, void *v)
{
	int md = READ_ONCE(cur_mode);

	seq_printf(m, "%d (%s)\n", md, mode_names[md]);
	return 0;
}

static int proc_open(struct inode *inode, struct file *file)
{
	return single_open(file, proc_show, NULL);
}

static ssize_t proc_write(struct file *file, const char __user *ubuf, size_t count, loff_t *ppos)
{
	char kbuf[16];
	size_t n = min(count, sizeof(kbuf) - 1);
	int ret;

	if (copy_from_user(kbuf, ubuf, n))
		return -EFAULT;
	kbuf[n] = '\0';
	ret = set_mode(parse_mode(kbuf));
	return ret ? ret : count;
}

static const struct file_operations proc_fops = {
	.owner = THIS_MODULE,
	.open = proc_open,
	.read = seq_read,
	.llseek = seq_lseek,
	.release = single_release,
	.write = proc_write,
};

static int __init munch_profile_init(void)
{
	int ret;

	ret = cpufreq_register_notifier(&munch_profile_nb, CPUFREQ_POLICY_NOTIFIER);
	if (ret)
		return ret;
	munch_profile_kobj = kobject_create_and_add("munch_profile", kernel_kobj);
	if (munch_profile_kobj && sysfs_create_group(munch_profile_kobj, &munch_profile_group))
		pr_warn("munch_profile: sysfs group failed\n");
	if (!proc_create("munch_profile", 0664, NULL, &proc_fops))
		pr_warn("munch_profile: /proc entry failed\n");
	pr_info("munch_profile: initialized (default: %s)\n", mode_names[cur_mode]);
	return 0;
}
late_initcall(munch_profile_init);

MODULE_DESCRIPTION("HyperOS4-munch CPU performance profiles");
MODULE_LICENSE("GPL v2");
