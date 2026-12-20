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

## DTB and DTBO (Danda reference, byte-identical)

The device trees under `arch/arm64/boot/dts/vendor/qcom` were synced with
the Danda `bpf` branch (commit `01cbd21`) so the built images match the Danda
reference byte-for-byte:

- `kona-v2.1.dtb` (474,979 B, `f8798360...`), `kona.dtb` (467,217 B,
  `e7460684...`) and `kona-v2.dtb` (474,975 B, `d3016c15...`) concatenated
  reproduce Danda's vendor DTB payload exactly:
  SHA-256 `9ef7ef100b5bd16ee25e02268a302cf813db1da5aaa446706996447ebeac8c14`.
- `alioth-sm8250-overlay.dtbo` (470,500 B, `52e16bc9...`) wrapped in the
  big-endian DTBO table reproduces Danda's `dtbo.img` byte-for-byte:
  SHA-256 `0aa5f3c07ba699e32305f30c56d54efdb2e8c997ab646d9aad6e3aadcc43e2b1`.

CI builds all of these (`make dtbs dtbo.img`), verifies both pinned hashes
and uploads them in the `alioth-oos16-kernel` artifact: `dtb` (the
concatenated payload) and `alioth-dtbo.img` (byte-identical to Danda's
dtbo.img). If the DTS changes on purpose, update the pinned hashes in
`.github/workflows/alioth-kernel-build.yml` and the constants in
`tools/alioth-oos16/package.py`.

## Recovery ZIP

Download Image, dtb, dtbo.img and btf.json from a successful Alioth build.
Use the verified Firefly BTF v4 ZIP as the source of the recovery installer
tools. The `dtb` and `dtbo.img` from the artifact are pinned to the Danda
reference above; `package.py` refuses mismatched inputs.

    python3 tools/alioth-oos16/package.py \
      Firefly-alioth-ksu-oplus-2303-011126-btf-v4-test.zip \
      Image btf.json E404-Alioth-OxygenOS16.zip \
      --dtb dtb --dtbo dtbo.img

The ZIP updates the active Alioth slot. It writes boot with the new kernel,
repacks vendor_boot with the Danda DTB, and flashes the Danda dtbo.img to
the dtbo partition; vbmeta and the dynamic partitions are untouched. This
matches how the Firefly tester was applied on this device.

## Hardware checks pending

- Confirm Android boot completion, BTF readability and bpf.progs_loaded.
- Test Wi-Fi, tethering and suspend/resume, including the OPlus wakeup reason.
- Test the touch panel, camera, audio and sensors with the existing vendor.
- Confirm both 64-bit Android services and the ROM's 32-bit runtime start.
- Confirm rollback to the known working Firefly boot configuration.
