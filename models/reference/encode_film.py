"""Verify a Cycles frame sequence and encode the flights. Python 3.11+, FFmpeg.

Render-only hosts can omit --music. Pass an already encoded movie to --mux on
another machine to add the score without re-encoding the picture.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import time

FPS = 30
ROUTES = {"flight": ("F", 1800), "ride": ("R", 3600), "lake": ("R", 1650)}


def sha256(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def verify(folder, route, count, source):
    prefix, _ = ROUTES[route]
    times = []
    shots = []
    unique = set()
    common = None
    digest = hashlib.sha256()
    duplicates = []
    previous = None
    for f in range(1, count + 1):
        key = f"{prefix}{f:04}"
        jpg = folder / (key + ".jpg")
        info = json.loads((folder / (key + ".json")).read_text(encoding="utf-8"))
        fixed = {k: info[k] for k in ("scene", "width", "height", "samples", "profile",
                                      "panorama", "weather", "engine", "blender", "source", "format")}
        if common is None:
            common = fixed
        if (fixed != common or info["view"] != key or info["frame"] != f
                or info["profile"] != "motion" or info["panorama"]
                or info["engine"] != "CYCLES" or info["format"] != "JPEG"
                or info["width"] * 9 != info["height"] * 16
                or (source and source != info["source"])):
            raise ValueError("Inconsistent render at " + key)
        if info["size"] != jpg.stat().st_size or sha256(jpg) != info["sha256"]:
            raise ValueError("SHA-256 or size mismatch at " + key)
        if previous == info["sha256"]:
            duplicates.append(f)
        previous = info["sha256"]
        unique.add(previous)
        digest.update(bytes.fromhex(previous))
        times.append(info["seconds"])
        if not shots or shots[-1]["camera"] != info["camera"]:
            shots.append({"frame": f, "camera": info["camera"]})
    return {**common, "route": route, "frames": count, "fps": FPS, "duration": count / FPS,
            "camera_changes": shots, "render_worker_seconds": round(sum(times), 3),
            "median_frame_seconds": statistics.median(times), "unique_file_hashes": len(unique),
            "adjacent_file_duplicates": duplicates, "frame_digest": digest.hexdigest()}


def probe(movie, fps, count, with_audio):
    binary = os.environ.get("FFPROBE", "ffprobe")
    if not shutil.which(binary):
        return None
    r = subprocess.run([binary, "-v", "error", "-show_entries",
                        "stream=codec_name,codec_type,width,height,r_frame_rate,pix_fmt,nb_frames,duration",
                        "-of", "json", str(movie)], check=True, capture_output=True)
    tracks = json.loads(r.stdout)["streams"]
    video, = (t for t in tracks if t["codec_type"] == "video")
    if (video["codec_name"] != "h264" or video["pix_fmt"] != "yuv420p" or
            int(video["nb_frames"]) != count or video["r_frame_rate"] != str(fps) + "/1"
            or abs(float(video["duration"]) - count / fps) > .01):
        raise ValueError(f"Invalid video stream {video}")
    if with_audio:
        audio, = (t for t in tracks if t["codec_type"] == "audio")
        if audio["codec_name"] != "aac" or abs(float(audio["duration"]) - count / fps) > .07:
            raise ValueError(f"Music duration mismatch {audio}")
    return tracks


def encode(opt):
    prefix, total = ROUTES[opt.route]
    count = opt.frames or total
    if not 0 < count <= total or not 0 <= opt.crf <= 35 or opt.threads < 1:
        raise ValueError("Invalid frame range, quality or thread count")
    if opt.mux and not opt.music:
        raise ValueError("--mux expects --music")
    if opt.output.exists() or opt.output.suffix.lower() != ".mp4":
        raise ValueError("Use a new .mp4 output path")
    opt.output.parent.mkdir(parents=True, exist_ok=True)
    temp = opt.output.with_name("." + opt.output.stem + f"-{os.getpid()}.mp4")
    cmd = [os.environ.get("FFMPEG", "ffmpeg"), "-hide_banner", "-v", "warning",
           "-nostdin", "-xerror", "-n"]
    if opt.mux:
        source = opt.input
        report = {"route": opt.route, "frames": count, "duration": count / FPS,
                  "fps": FPS, "video_sha256": sha256(source)}
        probe(source, FPS, count, False)
        cmd += ["-i", str(source)]
        video = ["-c:v", "copy"]
    else:
        report = verify(opt.input, opt.route, count, opt.source)
        print("Verified", count, "frames", report["frame_digest"], flush=True)
        # Cycles JPEG is full-range. Decode that matrix before writing TV-range Rec.709.
        cmd += ["-framerate", str(FPS), "-start_number", "1", "-threads", "4",
                "-i", str(opt.input / (prefix + "%04d.jpg"))]
        video = ["-filter_threads", "4", "-vf",
                 "scale=in_range=full:out_color_matrix=bt709:out_range=tv,format=yuv420p",
                 "-c:v", "libx264", "-threads", str(opt.threads), "-preset", opt.preset,
                 "-crf", str(opt.crf), "-maxrate", "82M", "-bufsize", "120M",
                 "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                 "-g", str(2 * FPS)]
        report.update(crf=opt.crf, preset=opt.preset)
    audio = ["-an"]
    duration = count / FPS
    if opt.music:
        report["music_sha256"] = sha256(opt.music)
        cmd += ["-i", str(opt.music)]
        fade = min(3, duration / 3)
        audio = ["-map", "1:a:0", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                 "-af", f"afade=t=in:d={min(1, fade)},afade=t=out:st={duration-fade}:d={fade}"]
    cmd += ["-map", "0:v:0", *video, *audio, "-map_metadata", "-1",
            "-t", f"{duration:.8f}", "-movflags", "+faststart", str(temp)]
    start = time.perf_counter()
    subprocess.run(cmd, check=True)
    report["encode_seconds"] = round(time.perf_counter() - start, 3)
    report["streams"] = probe(temp, FPS, count, bool(opt.music))
    report["sha256"] = sha256(temp)
    report["bytes"] = temp.stat().st_size
    temp.replace(opt.output)
    opt.output.with_suffix(".json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                                                encoding="utf-8")
    print("Encoded", opt.output.name, count, "frames", report["bytes"], "bytes", report["sha256"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("route", choices=ROUTES)
    cli.add_argument("input", type=Path, help="Directory of renders, or a movie with --mux")
    cli.add_argument("output", type=Path)
    cli.add_argument("--music", type=Path)
    cli.add_argument("--mux", action="store_true", help="Keep the video stream, add the score")
    cli.add_argument("--source", help="Expected SHA-256 of the rendered .blend")
    cli.add_argument("--frames", type=int, help="Short test from the first frame")
    cli.add_argument("--crf", type=int, default=17)
    cli.add_argument("--preset", default="medium", choices=("fast", "medium", "slow"))
    cli.add_argument("--threads", type=int, default=14)
    encode(cli.parse_args())
