#!/usr/bin/env python3
"""Raise boot2deb's ext4 inode density for Aither's expanded desktop rootfs."""
import pathlib
import re
import sys

source = pathlib.Path(sys.argv[1])
text = source.read_text(encoding="utf-8")
pattern = r"const BYTES_PER_INODE: u64 = (\d+);"
match = re.search(pattern, text)
if not match:
    raise SystemExit("Could not find boot2deb's pinned ext4 inode-density setting.")
value = int(match.group(1))
if value == 16384:
    text = re.sub(pattern, "const BYTES_PER_INODE: u64 = 8192;", text, count=1)
    text = text.replace(
        "One inode per this many bytes of filesystem — the ext4 default, pinned so the",
        "One inode per 8 KiB of filesystem — a denser allocation for desktop rootfs trees;"
    )
    source.write_text(text, encoding="utf-8")
    print("Set ext4 density to one inode per 8192 bytes (twice the default inode capacity).")
elif value == 8192:
    print("Ext4 inode density is already set to one inode per 8192 bytes.")
else:
    raise SystemExit(f"Unexpected boot2deb inode density ({value}); refusing to patch blindly.")
