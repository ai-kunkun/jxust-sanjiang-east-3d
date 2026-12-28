"""Build on-demand web renditions from a verified UHD movie. No frame rendering here.

Use Python 3.11+, FFmpeg with libx264, libvpx-vp9, libopus, AAC and FFprobe.
Each destination is atomically replaced after validation. The MP4 and WebM are
independent choices. No part of either movie is downloaded before playback.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

FF = os.environ.get("FFMPEG", "ffmpeg")
PROBE = os.environ.get("FFPROBE", "ffprobe")
FRAMES = {"flight": 1800, "ride": 3600, "lake": 1650}
# Full HD at 30 fps will fit below 50 MiB for both minutes of the long ride.
MODES = {"mp4": (1920, 1080, "h264", "aac"), "webm": (960, 540, "vp9", "opus")}


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def validate(path, mode, count):
    result = subprocess.run([PROBE, "-v", "error", "-count_packets", "-show_entries",
                             "stream=codec_name,codec_type,width,height,nb_read_packets,avg_frame_rate:"
                             "format=duration", "-of", "json", str(path)], check=True, capture_output=True)
    info = json.loads(result.stdout)
    v, = [s for s in info["streams"] if s["codec_type"] == "video"]
    a, = [s for s in info["streams"] if s["codec_type"] == "audio"]
    size = MODES[mode]
    if ((v["width"], v["height"], v["codec_name"], a["codec_name"]) != size
            or int(v["nb_read_packets"]) != count or v["avg_frame_rate"] != "30/1"
            or abs(float(info["format"]["duration"]) - count / 30) > .06
            or path.stat().st_size > 50 * 1024 * 1024):
        raise ValueError(f"Invalid {path.name} stream {info}")
    return {"width": v["width"], "height": v["height"], "video": v["codec_name"],
            "audio": a["codec_name"], "bytes": path.stat().st_size, "sha256": digest(path)}


def transcode(source, output, temp, mode, count, threads):
    width, height, _, _ = MODES[mode]
    common = [FF, "-hide_banner", "-loglevel", "error", "-nostdin", "-xerror", "-y",
              "-threads", "4", "-i", str(source), "-map", "0:v:0", "-filter_threads", "3",
              "-vf", f"scale={width}:{height}:flags=lanczos:in_range=tv:out_range=tv,format=yuv420p",
              "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
              "-threads", str(threads), "-g", "60", "-map_metadata", "-1"]
    if mode == "mp4":
        codec = ["-c:v", "libx264", "-profile:v", "high", "-level:v", "4.1", "-preset", "slow",
                 "-b:v", "2940k", "-maxrate", "4600k", "-bufsize", "6800k"]
        audio = ["-c:a", "aac", "-b:a", "144k", "-movflags", "+faststart"]
    else:
        codec = ["-c:v", "libvpx-vp9", "-row-mt", "1", "-tile-columns", "1", "-quality", "good",
                 "-b:v", "816k", "-maxrate", "1500k", "-bufsize", "1800k"]
        audio = ["-c:a", "libopus", "-b:a", "96k", "-vbr", "on"]
    cmd = common + codec + ["-passlogfile", str(temp / mode)]
    file = temp / (output.stem + "." + mode)
    first = ["-speed", "4"] if mode == "webm" else []
    second = ["-speed", "3"] if mode == "webm" else []
    subprocess.run(cmd + first + ["-pass", "1", "-an", "-f", "null", os.devnull], check=True)
    subprocess.run(cmd + second + ["-pass", "2", "-map", "0:a:0", *audio, str(file)], check=True)
    report = validate(file, mode, count)
    file.replace(output)
    return report


def main(args):
    data = json.loads(args.input.with_suffix(".json").read_text(encoding="utf-8"))
    name = data["route"]
    count = FRAMES[name]
    if (data["frames"] != count or data["fps"] != 30 or data["unique_file_hashes"] != count
            or data["width"] != 3840 or data["height"] != 2160 or data["sha256"] != digest(args.input)):
        raise ValueError("Use the complete, verified 4K movie with its own encode_film.py report")
    root = args.out
    root.mkdir(parents=True, exist_ok=True)
    report = {"route": name, "frames": count, "seconds": count // 30,
              "master": {"file": args.input.name, "sha256": data["sha256"], "bytes": data["bytes"]}}
    if args.threads < 1 or not 0 <= args.poster < report["seconds"]:
        raise ValueError("Invalid threads or poster timestamp")
    with tempfile.TemporaryDirectory(dir=root, prefix="." + name + "-") as folder:
        temp = Path(folder)
        for mode in MODES:
            dst = root / f"{name}.{mode}"
            if args.resume and dst.exists() and (root / (dst.name + ".source")).is_file() and (
                    root / (dst.name + ".source")).read_text().strip() == data["sha256"]:
                report[mode] = validate(dst, mode, count)
            else:
                print("Encoding", dst.name, flush=True)
                report[mode] = transcode(args.input, dst, temp, mode, count, args.threads)
                (root / (dst.name + ".source")).write_text(data["sha256"] + "\n")
            print("Verified", dst.name, report[mode], flush=True)
        # The cover represents the film. Chapter stills represent exact cue points.
        chapters = next(m for m in json.loads(args.markers.read_text(encoding="utf-8"))
                        if m["id"] == name)["chapters"]
        report["stills"] = []
        for i, (seconds, _label) in enumerate(chapters):
            if not 0 <= seconds < report["seconds"]:
                raise ValueError("Bad film cue")
            still = temp / f"{name}-{i:02}.webp"
            subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-nostdin", "-threads", "3",
                            "-ss", str(seconds), "-i", str(args.input), "-frames:v", "1",
                            "-filter_threads", "2", "-vf", "scale=1120:630:flags=lanczos",
                            "-c:v", "libwebp", "-quality", "83", str(still)], check=True)
            report["stills"].append({"time": seconds, "sha256": digest(still), "bytes": still.stat().st_size})
            still.replace(root / still.name)
        poster = temp / f"{name}.webp"
        subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-nostdin", "-threads", "3",
                        "-ss", str(args.poster), "-i", str(args.input), "-frames:v", "1",
                        "-filter_threads", "2", "-vf", "scale=1440:810:flags=lanczos",
                        "-c:v", "libwebp", "-quality", "87", str(poster)], check=True)
        report["poster"] = {"time": args.poster, "sha256": digest(poster), "bytes": poster.stat().st_size}
        poster.replace(root / poster.name)
        report_path = temp / f"{name}.json"
        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        report_path.replace(root / report_path.name)
    print("Ready", name, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="4K H.264 master with a matching .json")
    parser.add_argument("out", type=Path)
    parser.add_argument("--threads", type=int, default=10)
    parser.add_argument("--poster", type=float, required=True, help="Poster time in seconds")
    parser.add_argument("--markers", type=Path,
                        default=Path(__file__).resolve().parents[2] / "data/films.json")
    parser.add_argument("--resume", action="store_true")
    main(parser.parse_args())
