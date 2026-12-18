# SPDX-License-Identifier: GPL-2.0
"""Package a verified Alioth Image with the Firefly recovery installer tools."""

import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

TEMPLATE_SHA256 = "26255dfa50c6d1300bdcf2c55b8c417b7edbc11ce8a39ce00a8486593d08ad21"
INSTALLER_FILES = (
    "META-INF/com/google/android/update-binary",
    "META-INF/com/google/android/updater-script",
    "tools/ak3-core.sh",
    "tools/busybox",
    "tools/magiskboot",
)
INSTALLER = b"""# AnyKernel3 ramdisk mod script
properties() { '
kernel.string=E404 OxygenOS 16 for Alioth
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
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("template", type=Path)
    parser.add_argument("image", type=Path)
    parser.add_argument("btf_report", type=Path)
    parser.add_argument("output", type=Path)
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
    if args.output.exists():
        parser.error(f"refusing to replace {args.output}")

    allowed = {*INSTALLER_FILES, "anykernel.sh", "Image"}
    with tempfile.TemporaryDirectory(dir=args.output.parent) as scratch:
        candidate = Path(scratch) / args.output.name
        with ZipFile(args.template) as template, ZipFile(candidate, "w", ZIP_DEFLATED) as result:
            for name in INSTALLER_FILES:
                entry = template.getinfo(name)
                result.writestr(entry, template.read(entry))
            result.writestr("anykernel.sh", INSTALLER)
            result.writestr("Image", image)
        with ZipFile(candidate) as check:
            if set(check.namelist()) != allowed or check.testzip() is not None:
                raise ValueError("recovery ZIP has unexpected or corrupt entries")
            if hashlib.sha256(check.read("Image")).hexdigest() != image_sha:
                raise ValueError("recovery ZIP Image does not match the build")
        args.output.hardlink_to(candidate)
    print(hashlib.sha256(args.output.read_bytes()).hexdigest(), args.output)


if __name__ == "__main__":
    main()
