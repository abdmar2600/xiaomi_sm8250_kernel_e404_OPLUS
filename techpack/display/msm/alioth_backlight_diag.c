// SPDX-License-Identifier: GPL-2.0
#include <linux/init.h>
#include <linux/ktime.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/slab.h>
#include <linux/spinlock.h>

#include "alioth_backlight_diag.h"

#define ALIOTH_BL_EVENTS 512

struct alioth_bl_event {
	u64 boot_ns;
	const char *name;
	int a, b, c, d;
};

static struct alioth_bl_event events[ALIOTH_BL_EVENTS];
static DEFINE_SPINLOCK(events_lock);
static u64 event_count;

/* Event names must have static lifetime. */
void alioth_bl_diag(const char *name, int a, int b, int c, int d)
{
	struct alioth_bl_event *event;
	unsigned long flags;

	spin_lock_irqsave(&events_lock, flags);
	event = &events[event_count++ % ALIOTH_BL_EVENTS];
	*event = (struct alioth_bl_event) {
		.boot_ns = ktime_get_boottime_ns(), .name = name,
		.a = a, .b = b, .c = c, .d = d,
	};
	spin_unlock_irqrestore(&events_lock, flags);
}

static int alioth_bl_diag_show(struct seq_file *seq, void *unused)
{
	struct alioth_bl_event *snapshot;
	unsigned long flags;
	u64 end, begin, i;

	snapshot = kmalloc(sizeof(events), GFP_KERNEL);
	if (!snapshot)
		return -ENOMEM;

	spin_lock_irqsave(&events_lock, flags);
	end = event_count;
	memcpy(snapshot, events, sizeof(events));
	spin_unlock_irqrestore(&events_lock, flags);

	begin = end > ALIOTH_BL_EVENTS ? end - ALIOTH_BL_EVENTS : 0;
	seq_printf(seq, "# alioth-backlight v1 total=%llu overwritten=%llu\n",
		   end, begin);
	seq_puts(seq, "# sequence boot_ns event a b c d\n");
	for (i = begin; i < end; i++) {
		const struct alioth_bl_event *e = &snapshot[i % ALIOTH_BL_EVENTS];

		seq_printf(seq, "%llu %llu %s %d %d %d %d\n", i + 1, e->boot_ns,
			   e->name, e->a, e->b, e->c, e->d);
	}
	kfree(snapshot);

	return 0;
}

static int alioth_bl_diag_open(struct inode *inode, struct file *file)
{
	return single_open(file, alioth_bl_diag_show, NULL);
}

static const struct file_operations alioth_bl_diag_fops = {
	.open = alioth_bl_diag_open,
	.read = seq_read,
	.llseek = seq_lseek,
	.release = single_release,
};

static int __init alioth_bl_diag_init(void)
{
	if (!proc_create("alioth_backlight_diag", 0444, NULL,
			 &alioth_bl_diag_fops))
		return -ENOMEM;
	return 0;
}
late_initcall(alioth_bl_diag_init);
