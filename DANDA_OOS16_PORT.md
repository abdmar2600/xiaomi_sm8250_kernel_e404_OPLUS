# Danda OxygenOS 16 / Alioth kernel port

## Base and target

- Device target: POCO F3 (Alioth).
- Kernel base: Xiaomi SM8250 Linux 4.19.404R.
- Danda reference: `Danda420/kernel_xiaomi_sm8250`, branch `bpf`.
- Dedicated branch: `danda-oos16-alioth`.

## Integrated

- Danda OPlus driver sources: OPlus project, OEM port nodes, stub nodes, subsystem sleep monitor, wakelock profiler, and NANDSWAP source.
- OPlus NWPower source and its socket/TCP/netlink integration.
- OPlus wakelock, alarmtimer, wake-reason, QCOM IPCC and GIC wakeup instrumentation.
- Danda userspace kernel-version spoof: `5.10.248-Oxygen+`, including the special root-process version behavior.
- Alioth defconfig uses `CONFIG_LOCALVERSION="-Oxygen+"` and enables the OPlus framework.

## Deliberately gated

- `CONFIG_OPLUS_NANDSWAP` is disabled. Danda's reclaim implementation depends on target-VMA/rmap changes that do not match the 4.19.404R memory-management API. It must be ported and tested before enabling.
- OPlus EROFS and OEXT4 changes are not enabled. Danda's EROFS implementation differs from this base tree, and copying its filesystem sources without a compatibility port would be unsafe. The base EROFS/EXT4 implementations are retained.
- KernelSU is not built in this branch. The original KernelSU submodule path was unavailable to the build environment; a disabled Kconfig/Makefile stub keeps Kconfig parsing valid.

## Validation

The GitHub Actions workflow `.github/workflows/alioth-kernel-build.yml` builds the Alioth defconfig, kernel Image, and device trees. A successful build is required before treating this branch as flash-ready. No device flash or runtime validation has been performed yet.
