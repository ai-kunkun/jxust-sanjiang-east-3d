"""Generate the nine batches for the East Garden still and panorama gallery.

Print commands by default, with no Blender dependency. Use --run to execute.
"""
import argparse
import json
from pathlib import Path
import shlex
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def batches(conf):
    extra = ",".join(conf["extra"])
    yield "day", "all", 3840, 96, "original"
    yield "dusk", "all", 3840, 96, "dusk"
    yield "night", extra, 3840, 96, "night"
    yield "snow", extra, 3840, 96, "snow"
    yield "hero", "sunset", 5840, 256, "original"
    yield "hero", "lawn", 4608, 192, "original"
    yield "hero", "plaza", 4608, 192, "original"
    yield "pano", ",".join(conf["panoramaDay"]), 6144, 96, "original"
    yield "pano", ",".join(conf["panoramaDusk"]), 6144, 96, "dusk"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file", type=Path)
    cli.add_argument("out", type=Path)
    cli.add_argument("--device", default="CPU",
                     choices=("CPU", "METAL", "CUDA", "OPTIX", "HIP", "ONEAPI"))
    cli.add_argument("--gpu", default=0, type=int)
    cli.add_argument("--threads", default=4, type=int)
    cli.add_argument("--shard", default="1/1", help="One-based worker index/worker count")
    cli.add_argument("--group", choices=("day", "dusk", "night", "snow", "hero", "pano"))
    cli.add_argument("--run", action="store_true")
    opt = cli.parse_args()
    conf = json.loads((ROOT / "data/exhibition.json").read_text(encoding="utf-8"))
    part, workers = map(int, opt.shard.split("/"))
    if not 1 <= part <= workers:
        cli.error("Invalid shard")
    written = 0
    for group, ids, width, samples, weather in batches(conf):
        if opt.group and group != opt.group:
            continue
        # Offset small batches to distribute the three portraits over workers.
        count = 67 if ids == "all" else len(ids.split(","))
        first = (part - 1 - written) % workers
        written += count
        if first >= count:
            continue
        cmd = [sys.executable, str(HERE / "render_batch.py"), str(opt.file),
               "--out", str(opt.out / group), "--shots", ids, "--profile", "studio",
               "--width", str(width), "--samples", str(samples), "--weather", weather,
               "--shard", f"{first + 1}/{workers}", "--device", opt.device,
               "--threads", str(opt.threads), "--gpu", str(opt.gpu),
               "--format", "PNG" if group == "hero" else "JPEG"]
        if group == "pano":
            cmd.append("--panorama")
        print(shlex.join(cmd), flush=True)
        if opt.run:
            subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
