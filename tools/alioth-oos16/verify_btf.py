# SPDX-License-Identifier: GPL-2.0
"""Verify the backported BTF types and the linked program-context ID."""

from pathlib import Path
from subprocess import check_output
import hashlib
import json
import mmap
import struct
import zlib


def read_section(elf, wanted):
    if elf[:6] != b"\x7fELF\x02\x01" or struct.unpack_from("<H", elf, 18)[0] != 183:
        raise ValueError("Expected a little-endian ARM64 vmlinux")
    section_offset = struct.unpack_from("<Q", elf, 40)[0]
    entry_size, count, strings_index = struct.unpack_from("<HHH", elf, 58)
    entries = [struct.unpack_from("<II4QII2Q", elf, section_offset + i * entry_size) for i in range(count)]
    strings = entries[strings_index]
    names = elf[strings[4]:strings[4] + strings[5]]
    for entry in entries:
        if names[entry[0]:].split(b"\0", 1)[0] == wanted:
            return entry[3], elf[entry[4]:entry[4] + entry[5]]
    raise ValueError(f"Missing ELF section {wanted!r}")

def verify_btf(btf, ident, required_structs=()):
    magic, version, flags, header, type_start, type_size, string_start, string_size = struct.unpack_from("<HBB5I", btf)
    if (magic, version, flags) != (0xEB9F, 1, 0) or not ident:
        raise ValueError("Invalid BTF header or unresolved kernel context ID")
    cursor = header + type_start
    limit = cursor + type_size
    strings = btf[header + string_start:header + string_start + string_size]
    matched = False
    struct_counts = dict.fromkeys(required_structs, 0)
    index = 1
    while cursor < limit:
        name, info, type_size = struct.unpack_from("<3I", btf, cursor)
        kind, length = (info >> 24) & 31, info & 65535
        if not 1 <= kind <= 15 or name >= len(strings):
            raise ValueError(f"Unsupported BTF type at ID {index}")
        if kind == 4 and struct_counts:
            end = strings.find(b"\0", name)
            struct_name = strings[name:end]
            if struct_name in struct_counts:
                struct_counts[struct_name] += 1
        if index == ident:
            matched = kind == 4 and strings[name:].split(b"\0", 1)[0] == b"bpf_ctx_convert"
        if kind == 15:
            end_of_variable = 0
            for entry in range(length):
                var_id, offset, size = struct.unpack_from("<3I", btf, cursor + 12 + 12 * entry)
                if not var_id or not size or offset < end_of_variable or offset + size > type_size:
                    section = strings[name:].split(b"\0", 1)[0].decode(errors="replace")
                    raise ValueError(f"{section}: invalid BTF variable ID {var_id}, offset {offset}, size {size}")
                end_of_variable = offset + size
        cursor += 12 + {1: 4, 3: 12, 4: 12 * length, 5: 12 * length, 6: 8 * length,
                        13: 8 * length, 14: 4, 15: 12 * length}.get(kind, 0)
        index += 1
    if cursor != limit or not matched:
        raise ValueError("The kernel BTF ID does not resolve to struct bpf_ctx_convert")
    invalid = [f"{name.decode()} ({count})" for name, count in struct_counts.items() if count != 1]
    if invalid:
        raise ValueError("Missing or ambiguous map BTF structs: " + ", ".join(invalid))


if __name__ == "__main__":
    import sys

    vmlinux, image_path = map(Path, sys.argv[1:])
    image = image_path.read_bytes()
    if image[56:60] != b"ARM\x64":
        raise ValueError("Invalid ARM64 Image header")
    config_at = image.index(b"IKCFG_ST") + 8
    config = zlib.decompress(image[config_at:], 31).splitlines()
    for setting in (b"CONFIG_DEBUG_INFO_BTF=y", b"CONFIG_COMPAT=y", b"CONFIG_CGROUP_BPF=y",
                    b"CONFIG_OPLUS_NWPOWER=y", b"CONFIG_EROFS_FS=y",
                    b"# CONFIG_OPLUS_NANDSWAP is not set"):
        if setting not in config:
            raise ValueError(f"Missing {setting!r} in Image")
    symbols = check_output(["llvm-nm", "--defined-only", str(vmlinux)], text=True)
    if not any(line.endswith(" bpf_get_netns_cookie_sockopt") for line in symbols.splitlines()):
        raise ValueError("Missing cgroup sockopt network namespace helper")
    rows = [line.split() for line in symbols.splitlines() if line.endswith(" bpf_ctx_convert_btf_id")]
    if len(rows) != 1:
        raise ValueError("Missing or ambiguous bpf_ctx_convert_btf_id")
    address = int(rows[0][0], 16)
    with vmlinux.open("rb") as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as elf:
        _, btf = read_section(elf, b".BTF")
        base, ids = read_section(elf, b".BTF_ids")
    offset = address - base
    if not 0 <= offset <= len(ids) - 4:
        raise ValueError("Kernel context ID lies outside .BTF_ids")
    ident = struct.unpack_from("<I", ids, offset)[0]
    map_structs = (b"bpf_htab",)
    if b"CONFIG_BPF_STREAM_PARSER=y" in config:
        map_structs += (b"bpf_shtab",)
    verify_btf(btf, ident, required_structs=map_structs)
    if image.find(btf) < 0:
        raise ValueError("The candidate Image does not contain its linked vmlinux BTF")
    print(json.dumps({"btf_bytes": len(btf), "context_btf_id": ident,
                      "image_sha256": hashlib.sha256(image).hexdigest()}, indent=2))
