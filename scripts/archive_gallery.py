"""Validate and package the standalone Cycles gallery. Python 3.11+."""
import argparse
import hashlib
import json
import zipfile
from collections import Counter
from pathlib import Path


def digest(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def archive(base, out):
    entries = json.loads((base / "renders.json").read_text(encoding="utf-8"))
    expected = {"day": 67, "dusk": 67, "night": 22, "snow": 22, "hero": 3, "pano": 9}
    if Counter(row["path"].split("/")[0] for row in entries) != expected:
        raise ValueError("Incomplete lighting sets")
    if len({row["source"] for row in entries}) != 1:
        raise ValueError("The render sets use more than one Blender file")
    names = {"index.html", "360.html", "renders.json"}
    for row in entries:
        name = row["path"]
        src = base / name
        if src.resolve().parent.parent != base.resolve() or name in names or ".." in name:
            raise ValueError(name)
        if src.stat().st_size != row["size"] or digest(src) != row["sha256"]:
            raise ValueError(f"Corrupt render {name}")
        names.update((name, "thumb/" + row["view"] + ".webp"))
    if len(names) != 263:
        raise ValueError("Expected 70 cover thumbnails, 190 originals and 3 viewer files")
    root = Path(__file__).resolve().parents[1]
    for name in ("LICENSE", "SOURCES.md"):
        (base / name).write_bytes((root / name).read_bytes())
        names.add(name)
    (base / "README.txt").write_text(
        "东园光影 · 江西理工大学三江校区东园\n\n"
        "请先解压整个文件夹。用浏览器打开 index.html 即可离线观看、放大和对比各机位。\n"
        "双击 360.html 可直接看九处 6K 全景。进入漫游与外部资料链接需要联网。\n"
        "day / dusk / night / snow 是四种光照，hero 是三张实拍对位渲染，pano 是等距柱状投影原图。\n"
        "各图由 Blender Cycles 生成。相机、配置和文件校验值见 renders.json。\n"
        "这是一套非官方三维外景重建，建筑细节、绿化与天气含估算和艺术处理。\n\n"
        "https://github.com/ai-kunkun/jxust-sanjiang-east-3d\n"
        "地图数据 © OpenStreetMap contributors · ODbL 1.0\n"
        "https://www.openstreetmap.org/copyright\n"
        "素材许可与参考资料详见 SOURCES.md、LICENSE。\n", encoding="utf-8")
    names.add("README.txt")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".zip.part")
    with zipfile.ZipFile(tmp, "w") as z:
        for name in sorted(names):
            path = base / name
            if path.is_symlink() or not path.is_file():
                raise FileNotFoundError(name)
            method = zipfile.ZIP_STORED if path.suffix in (".jpg", ".webp", ".png") else zipfile.ZIP_DEFLATED
            z.write(path, name, compress_type=method)
    with zipfile.ZipFile(tmp) as z:
        if z.testzip() is not None:
            raise ValueError("Archive CRC error")
    tmp.replace(out)
    print(len(names), "files", out.stat().st_size, "bytes", digest(out), out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    archive(args.base, args.out)
