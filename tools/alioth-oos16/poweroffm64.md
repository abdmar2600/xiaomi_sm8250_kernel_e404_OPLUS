# Alioth OxygenOS vendor init repair

The boot tombstone identifies poweroffm64 as the child that aborted on
setexeccon. Its configured type is absent from the active SELinux policy.
The executable is a shutdown-reason diagnostic and expects /sys/bootinfo,
which the running Alioth kernel does not expose.

The offline script removes the explicit charger-mode start of poweroffm64
and its late_start service declaration from the known minidump.rc.
It preserves minidump64, the diag directory setup, charger services,
and the original file inode and SELinux label. The script checks the
source-image hash and read-only ext4 consistency before publishing a new
image. It preserves the original inode-bitmap padding warning only if the
original and candidate produce the same otherwise-clean e2fsck output. A candidate image still requires the normal ROM packaging and
verification for the target device before it can be installed.

    python3 tools/alioth-oos16/repair_poweroffm64.py \
        vendor.original.img vendor.poweroffm64-fixed.img \
        --source-sha256 SHA256_OF_ORIGINAL_IMAGE

After installation, verify boot in Enforcing, charger operation,
absence of a poweroffm64 init abort and continued presence of minidump64.
