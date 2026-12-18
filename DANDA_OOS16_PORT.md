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
- KernelSU's in-tree driver implementation is restored from Danda's branch. The broken external submodule pointer was removed so the build uses the in-tree source.

## Validation

The GitHub Actions workflow `.github/workflows/alioth-kernel-build.yml` builds the Alioth defconfig, kernel Image, and device trees. A successful build is required before treating this branch as flash-ready. No device flash or runtime validation has been performed yet.

## BTF and networking

The Alioth config enables DWARF 4 and vmlinux BTF. The link keeps DWARF
until pahole runs and the raw ARM64 Image contains the resulting BTF
section. IKCONFIG embeds the effective configuration used for the build.
CI builds the same pinned BTF ID resolver used by the boot-tested
Firefly v4 revision, [989da28fd](https://github.com/abdmar2600/kernel_xiaomi_sm8250-firefly/commit/989da28fd65a28e29806d10cb93607ad01b852f4).
The verifier checks the embedded configuration, the program-context BTF ID,
map types, and the network namespace cookie helper for cgroup socket options.

The E404 branch keeps Danda's existing 5.10 compatibility profile for the
loader. Its implementation still runs on the 4.19.404R E404 core. Keep the
existing optimization settings and LTO_NONE baseline when comparing results.
BPF_STREAM_PARSER stays at its E404 setting. The verifier checks the sockhash
type only in builds that compile the parser.

## Recovery ZIP

Download Image and btf.json from a successful Alioth build. Use the verified
Firefly BTF v4 ZIP as the source of the recovery installer tools.

    python3 tools/alioth-oos16/package.py \
      Firefly-alioth-ksu-oplus-2303-011126-btf-v4-test.zip \
      Image btf.json E404-Alioth-OxygenOS16.zip

The ZIP updates boot on the active Alioth slot. It carries only the verified
kernel Image and the installer tools. The installed DTB/DTBO, vendor_boot,
vbmeta and dynamic partitions are retained. CI builds device trees for
diagnosis. Bundling them requires a hardware test with the matching E404
Image and Danda vendor.

## Hardware checks pending

- Confirm Android boot completion, BTF readability and bpf.progs_loaded.
- Test Wi-Fi, tethering and suspend/resume, including the OPlus wakeup reason.
- Test the touch panel, camera, audio and sensors with the existing vendor.
- Confirm both 64-bit Android services and the ROM's 32-bit runtime start.
- Confirm rollback to the known working Firefly boot configuration.
