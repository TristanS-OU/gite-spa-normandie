#!/usr/bin/env python3
"""Génère images/opt/<nom>-<largeur>.webp (+ jpg de secours) et images/opt/sizes.json
à partir des originaux de images/src/. Les recadrages retirent un filigrane ou une personne au bord.

  python3 optimize_images.py
"""
import json
import pathlib
import subprocess

HERE = pathlib.Path(__file__).parent
SRC, OUT = HERE / "images" / "src", HERE / "images" / "opt"
OUT.mkdir(exist_ok=True)
WIDTHS = [480, 800, 1200, 1600, 2400]
CROPS = {
    "espace-bien-etre": "crop=iw*0.86:ih:0:0",          # bras d'une personne sur le bord droit
    "vue-aerienne": "crop=iw:ih*0.76:0:ih*0.02",        # filigrane du drone en bas
    "longere-jardin": "crop=iw:ih*0.80:0:ih*0.06",
    "salon-poele": "crop=iw*0.88:ih:iw*0.12:0",        # personne dans le miroir à gauche
}

sizes = {}
for f in sorted(SRC.glob("*.jpg")):
    crop = CROPS.get(f.stem, "")
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-of", "csv=p=0", "-f", "lavfi", f"movie={f}" + (f",{crop}" if crop else "")],
                           capture_output=True, text=True).stdout.strip().split(",")
    w, h = int(probe[0]), int(probe[1])
    w, h = w - w % 2, h - h % 2
    sizes[f.stem] = [w, h]
    pre = (crop + ",") if crop else ""
    for tw in sorted(set([x for x in WIDTHS if x <= w])):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-vf", f"{pre}scale={tw}:-2", "-c:v", "libwebp",
                        "-quality", "72", "-compression_level", "6", str(OUT / f"{f.stem}-{tw}.webp")], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-vf", f"{pre}scale={min(1200, w)}:-2", "-q:v", "5",
                    str(OUT / f"{f.stem}-fallback.jpg")], check=True)
(OUT / "sizes.json").write_text(json.dumps(sizes, indent=0))
print(len(sizes), "images")
