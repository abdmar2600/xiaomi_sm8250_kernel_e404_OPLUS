# SPDX-License-Identifier: GPL-2.0
"""Package a verified Alioth Image with the Firefly recovery installer tools.

Besides the kernel Image, the flashable ZIP carries the DTB and DTBO
aligned to the Danda reference:

  * dtb      - concatenated kona-v2.1.dtb + kona.dtb + kona-v2.dtb
               (identical to the DTB payload of Danda's vendor_boot.img,
               SHA-256 9ef7ef100b5bd16ee25e02268a302cf813db1da5aaa446706996447ebeac8c14)
  * dtbo.img - big-endian DTBO table wrapping alioth-sm8250-overlay.dtbo
               (identical to Danda's dtbo.img,
               SHA-256 0aa5f3c07ba699e32305f30c56d54efdb2e8c997ab646d9aad6e3aadcc43e2b1)

AnyKernel3 flashes them the same way the Firefly tester does: the boot
image is repacked, vendor_boot is repacked with the bundled DTB, and the
bundled dtbo.img is written to the dtbo partition. vbmeta is never touched.
"""

import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

TEMPLATE_SHA256 = "26255dfa50c6d1300bdcf2c55b8c417b7edbc11ce8a39ce00a8486593d08ad21"
DANDA_DTB_SHA256 = "9ef7ef100b5bd16ee25e02268a302cf813db1da5aaa446706996447ebeac8c14"
DANDA_DTBO_IMG_SHA256 = "0aa5f3c07ba699e32305f30c56d54efdb2e8c997ab646d9aad6e3aadcc43e2b1"
INSTALLER_FILES = (
    "META-INF/com/google/android/update-binary",
    "META-INF/com/google/android/updater-script",
    "tools/ak3-core.sh",
    "tools/busybox",
    "tools/magiskboot",
)
INSTALLER = b"""# AnyKernel3 ramdisk mod script
properties() { '
kernel.string=E404 OxygenOS 16 for Alioth (Danda DTB/DTBO)
do.devicecheck=1
do.modules=0
do.systemless=1
do.cleanup=1
do.cleanuponabort=0
device.name1=alioth
device.name2=aliothin
supported.versions=16
'; }

block=/dev/block/bootdevice/by-name/boot
is_slot_device=1
ramdisk_compression=auto
patch_vbmeta_flag=0

. tools/ak3-core.sh
dump_boot
write_boot

## vendor_boot: replace the DTB with the Danda reference payload
block=/dev/block/bootdevice/by-name/vendor_boot
ramdisk_compression=auto
patch_vbmeta_flag=0
reset_ak
dump_boot
write_boot
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("template", type=Path)
    parser.add_argument("image", type=Path)
    parser.add_argument("btf_report", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--dtb", type=Path, required=True,
                        help="Danda-reference vendor DTB payload (dtb-vendor_boot.bin)")
    parser.add_argument("--dtbo", type=Path, required=True,
                        help="Danda-reference dtbo.img")
    args = parser.parse_args()

    image = args.image.read_bytes()
    report = json.loads(args.btf_report.read_text())
    image_sha = hashlib.sha256(image).hexdigest()
    if image[56:60] != b"ARM\x64" or image_sha != report.get("image_sha256"):
        parser.error("Image does not match the ARM64 BTF verification report")
    if not report.get("context_btf_id"):
        parser.error("BTF verification report has no resolved program context ID")
    if hashlib.sha256(args.template.read_bytes()).hexdigest() != TEMPLATE_SHA256:
        parser.error("expected the pinned Firefly Alioth BTF v4 recovery ZIP")
    dtb = args.dtb.read_bytes()
    dtbo = args.dtbo.read_bytes()
    if hashlib.sha256(dtb).hexdigest() != DANDA_DTB_SHA256:
        parser.error("dtb does not match the pinned Danda vendor DTB reference")
    if hashlib.sha256(dtbo).hexdigest() != DANDA_DTBO_IMG_SHA256:
        parser.error("dtbo.img does not match the pinned Danda reference")
    if args.output.exists():
        parser.error(f"refusing to overwrite {args.output}")

    allowed = {*INSTALLER_FILES, "anykernel.sh", "Image", "dtb", "dtbo.img"}
    with tempfile.TemporaryDirectory(dir=args.output.parent) as scratch:
        candidate = Path(scratch) / args.output.name
        with ZipFile(args.template) as template, ZipFile(candidate, "w", ZIP_DEFLATED) as result:
            for name in INSTALLER_FILES:
                entry = template.getinfo(name)
                result.writestr(entry, template.read(entry))
            result.writestr("anykernel.sh", INSTALLER)
            result.writestr("Image", image)
            result.writestr("dtb", dtb)
            result.writestr("dtbo.img", dtbo)
        with ZipFile(candidate) as check:
            if set(check.namelist()) != allowed or check.testzip() is not None:
                raise ValueError("recovery ZIP has unexpected or corrupt entries")
            if hashlib.sha256(check.read("Image")).hexdigest() != image_sha:
                raise ValueError("recovery ZIP Image does not match the build")
            if hashlib.sha256(check.read("dtb")).hexdigest() != DANDA_DTB_SHA256:
                raise ValueError("recovery ZIP dtb does not match the Danda reference")
            if hashlib.sha256(check.read("dtbo.img")).hexdigest() != DANDA_DTBO_IMG_SHA256:
                raise ValueError("recovery ZIP dtbo.img does not match the Danda reference")
        args.output.hardlink_to(candidate)
    print(hashlib.sha256(args.output.read_bytes()).hexdigest(), args.output)

if __name__ == "__main__":
    main()
