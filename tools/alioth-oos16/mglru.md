# Multi-Gen LRU on Alioth OxygenOS 16

E404 uses Linux 4.19.404. This integration starts from the original E404
[`mglru` history](https://github.com/abdmar2600/xiaomi_sm8250_kernel_e404_OPLUS/compare/4d3a8e62f...45ec97032).
That branch ports [Yu Zhao's Linux MGLRU implementation](https://github.com/torvalds/linux/commit/ac35a490237446b71e3b4b782b1596967edd0aa8)
and includes Android Common fixes for swap exhaustion, workingset accounting,
cgroup migration, CMA, reclaim by zone, and reclaim stalls. It also includes
the E404 fix for the vmpressure division by zero. The Alioth port preserves
the target's swapoff implementation and uses its XArray and VMA recency APIs.

Additional fixes come from [Linux f1001f3d3b686](https://github.com/torvalds/linux/commit/f1001f3d3b6868998cab73d10fda1a5c99ddf963)
for reference tiers and [Android Common 4b0b3a2ed2ba](https://android.googlesource.com/kernel/common/+/4b0b3a2ed2ba9f763782421f7b22b87c5700c8b5)
for handling unevictable pages in the normal reclaim path.

## Configuration and trial

Alioth starts with the MGLRU core enabled (`0x0001`). The optional
page-table walking components start disabled and remain configurable
through sysfs. The kernel applies these defaults before Android init.
The build keeps swap, ZRAM and Simple LMK with MEMCG disabled. With
MGLRU enabled, the pressure hook runs below half the default reclaim
priority. Simple LMK publishes each request and its allocation
order together, and starts the cooldown only after a successful kill
request. With MGLRU disabled, Simple LMK uses the original vmpressure
notification and fixed-size victim selection.

After booting the candidate, use a root shell to check the boot default
and compare with classic LRU in the current boot.

```sh
p=/sys/kernel/mm/lru_gen/enabled
cat "$p"
# Run the app cycle with swap enabled and record meminfo, vmstat and dmesg.
printf '0\n' > "$p"
cat "$p"
# Repeat the same workload on the classic LRU.
printf '1\n' > "$p"
cat "$p"
```

The core bit is `0x0001`. Leave the optional page-table walking bits
disabled for the first comparison. Check that `MemAvailable` stays
within `MemTotal`, that ZRAM remains available, and that heavy app
switching does not produce reclaim stalls, kernel warnings or repeated
foreground kills. The same workload with the switch off is the baseline.
The full activation mask and its hardware-dependent components are
described in the [upstream admin guide](https://docs.kernel.org/6.1/mm/multigen_lru.html).
