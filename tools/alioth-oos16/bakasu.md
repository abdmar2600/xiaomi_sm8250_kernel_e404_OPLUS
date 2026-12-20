# Firefly BakaSU integration for Alioth OxygenOS 16

This branch updates the KernelSU submodule to the official BakaSU v1.0.0
release (5a0e8dd6cbfe62690d8060a3c3e98d35fe686eac). The Firefly comparison branch pins
5785bdb8091304322f597f67d50e0b79f9815cb2. Both use the manual 4.19 hooks.
Initialize it with git submodule update --init before configuring the kernel.
The single drivers/kernelsu entry now links to the upstream kernel directory.

Alioth uses Firefly's manual integration for its 4.19 kernel. The configuration
uses the automatic LSM setuid and init.rc hooks with Firefly's input hook.
The standard BakaSU manager identification and per-app policies are enabled.
The build checks the pinned revision and effective configuration.
BakaSU needs KALLSYMS_ALL on this 4.19 kernel. The kernel enables its
DEBUG_KERNEL dependency and keeps SCHED_DEBUG disabled.

The normal uname release comes from upstream E404, with 4.19.404R and its
usual Git suffix. The existing OxygenOS BPF loader compatibility path keeps
the 5.10.248 value for the kernel's designated root networking processes.
The installer string identifies E404 OxygenOS 16 for Alioth.

Before installing, preserve a working boot image. On hardware, verify Android
boot, manager recognition, approval and denial of a root request, SELinux
state, Wi-Fi and tethering, and display brightness across suspend and wake.
Existing policy state should be backed up before migrating from a different
KernelSU implementation.
