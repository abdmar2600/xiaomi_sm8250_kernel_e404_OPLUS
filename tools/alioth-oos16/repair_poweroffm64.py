#!/usr/bin/env python3
"""Offline repair of a matching Alioth OxygenOS vendor ext4 image."""

import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

RC = "/etc/init/minidump.rc"
RC_SHA256 = "8b723af366d67859182831d0f841f7349cfa6de2495748ee0ef4953d55d8a171"
CHARGER_START = b"on charger\n  start poweroffm64\n\n"
LEGACY_SERVICE = (
    b"\n#poweroff monitor service\n"
    b"service poweroffm64 /vendor/bin/poweroffm64\n"
    b"    class late_start\n"
    b"    oneshot\n"
    b"    seclabel u:r:poweroffm64:s0\n"
)


def image_sha256(path):
    with path.open("rb") as image:
        return hashlib.file_digest(image, "sha256").hexdigest()


def debugfs(path, command):
    return subprocess.check_output(
        ["debugfs", "-R", command, str(path)], stderr=subprocess.DEVNULL
    )


def check_ext4(source, candidate):
    def check(path):
        return subprocess.run(
            ["e2fsck", "-f", "-n", str(path)], capture_output=True, text=True
        )

    result = check(candidate)
    if result.returncode == 0:
        print(result.stdout, end="")
        return

    # This vendor was shipped with unused inode-bitmap padding clear.
    # Preserve it only when the original has the exact same result.
    known_warning = "Padding at end of inode bitmap is not set."
    if result.returncode == 4 and known_warning in result.stdout:
        baseline = check(source)
        normalize = lambda proc, path: (proc.stdout + proc.stderr).replace(
            str(path), "<vendor>"
        )
        diag = normalize(result, candidate)
        # Other e2fsck errors should never be accepted as a baseline.
        lines = [line for line in diag.splitlines() if line.strip()]
        if (
            baseline.returncode == 4
            and diag == normalize(baseline, source)
            and all(
                line.startswith(("Pass ", "e2fsck ", known_warning))
                or "WARNING: Filesystem still has errors" in line
                or re.search(r"\d+/\d+ files .*\d+/\d+ blocks$", line)
                for line in lines
            )
        ):
            print("Existing ext4 inode-bitmap padding warning reproduced unchanged.")
            print(result.stdout, end="")
            return

    raise ValueError(f"Unexpected e2fsck result ({result.returncode}):\n"
                     + result.stdout + result.stderr)


def repair(source, output, expected_sha):
    if output.exists():
        raise ValueError(f"Output already exists: {output}")
    if image_sha256(source) != expected_sha:
        raise ValueError("Vendor image does not match the expected SHA-256")
    original = debugfs(source, f"cat {RC}")
    if hashlib.sha256(original).hexdigest() != RC_SHA256:
        raise ValueError("Unexpected minidump.rc layout")

    patched = original.replace(CHARGER_START, b"", 1).replace(LEGACY_SERVICE, b"", 1)
    if patched == original or b"poweroffm64" in patched:
        raise ValueError("Could not remove both legacy service entry points")

    stat_command = f"stat {RC}"
    original_stat = debugfs(source, stat_command)
    stats = debugfs(source, "stats")
    if re.search(rb"^Filesystem features:.*\bshared_blocks\b", stats, re.M):
        raise ValueError("Shared ext4 blocks are not supported by this repair")
    match = re.search(rb"^Block size:\s+(\d+)", stats, re.M)
    blocks = debugfs(source, f"blocks {RC}").split()
    if not match or len(blocks) != 1 or not blocks[0].isdigit():
        raise ValueError("minidump.rc must occupy one ext4 data block")
    block_size = int(match[1])
    offset = block_size * int(blocks[0])
    if len(original) > block_size or offset + len(original) > source.stat().st_size:
        raise ValueError("minidump.rc lies outside the expected ext4 extent")

    # Leave the inode, file length, mode, owner and SELinux xattrs untouched.
    padded = patched.ljust(len(original), b"\n")
    with tempfile.TemporaryDirectory(dir=output.parent) as work:
        candidate = Path(work) / "vendor.img"
        shutil.copyfile(source, candidate)
        with candidate.open("r+b") as image:
            image.seek(offset)
            if image.read(len(original)) != original:
                raise ValueError("The located extent does not contain minidump.rc")
            image.seek(offset)
            image.write(padded)

        if debugfs(candidate, f"cat {RC}") != padded:
            raise ValueError("Patched file could not be read from the candidate")
        if debugfs(candidate, stat_command) != original_stat:
            raise ValueError("minidump.rc metadata changed")
        check_ext4(source, candidate)
        digest = image_sha256(candidate)
        os.link(candidate, output)
    return digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source-sha256", required=True)
    args = parser.parse_args()
    digest = repair(args.source, args.output, args.source_sha256.lower())
    print(f"{digest}  {args.output}")


if __name__ == "__main__":
    main()
