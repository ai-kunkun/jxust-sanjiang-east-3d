"""Remove the local file browser's stored home directory before distribution.

Runs on a matching local, seekable Zstd-compressed .blend saved by Blender.
Always use a new destination and verify the resulting project in Blender.
Does not remove custom metadata, replace file paths or pack linked assets.
"""
import argparse
import hashlib
from pathlib import Path
import struct
import subprocess


def zstd(data, *args):
    return subprocess.run(["zstd", "-q", "-c", *args], input=data, check=True,
                          stdout=subprocess.PIPE).stdout


def prepare(src, dst):
    if dst.exists() or dst.resolve() == src.resolve():
        raise FileExistsError(dst)
    raw = src.read_bytes()
    n, opt, magic = struct.unpack("<IBI", raw[-9:])
    if magic != 0x8F92EAB1 or opt != 0 or not 0 < n < 1000000:
        raise ValueError("Requires a seekable Zstd .blend without optional frame checksums")
    start = len(raw) - (n * 8 + 17)
    if struct.unpack_from("<II", raw, start) != (0x184D2A5E, n * 8 + 9):
        raise ValueError("Invalid seek table")
    home = bytes(Path.home()) + b"\0"
    if len(home) < 5:
        raise ValueError("Missing home path")
    new_home = b"//".ljust(len(home), b"\0")
    frames = []
    table = bytearray(raw[start:])
    offset = changes = 0
    for idx in range(n):
        compressed, size = struct.unpack_from("<II", table, 8 + idx * 8)
        frame = raw[offset:offset + compressed]
        offset += compressed
        # The workspace and file browser settings are in the initial blocks.
        if idx < 4:
            decoded = zstd(frame, "-d")
            if len(decoded) != size or idx == 0 and not decoded.startswith(b"BLENDER"):
                raise ValueError("Invalid frame")
            if home in decoded:
                if decoded.count(home) != 1 or changes or not (b"\0" * 12 + home) in decoded:
                    raise ValueError("Unrecognized home path usage. Inspect the source manually.")
                edited = decoded.replace(home, new_home)
                frame = zstd(edited, "-3", "--no-check", f"--stream-size={len(edited)}")
                if zstd(frame, "-d") != edited:
                    raise ValueError("Compressed data mismatch")
                struct.pack_into("<I", table, 8 + idx * 8, len(frame))
                changes += 1
        frames.append(frame)
    if offset != start:
        raise ValueError("Inconsistent frame lengths")
    result = b"".join(frames) + table
    before = zstd(raw, "-d")
    after = zstd(result, "-d")
    if before.count(home) != changes or before.replace(home, new_home) != after:
        raise ValueError("Unexpected changes")
    if bytes(Path.home()) in after:
        raise ValueError("Other file paths remain. Pack and remap linked assets in Blender.")
    with dst.open("xb") as f:
        f.write(result)
    print(changes, "file browser paths updated")
    print("source", hashlib.sha256(raw).hexdigest())
    print("public", hashlib.sha256(result).hexdigest())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    prepare(args.input, args.output)
