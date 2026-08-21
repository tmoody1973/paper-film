#!/usr/bin/env python3
"""Stitch beat clips + narration + music + caption overlays into film.mp4."""
import json, subprocess, sys
from pathlib import Path

def _run(args): subprocess.run(args, check=True)

LEAD = 1.5  # seconds of picture before the voice and caption start in each beat

def assemble(work: Path, size=(1920, 1080), captions_on=True, lead: float = LEAD) -> Path:
    plan = json.load(open(work / "plan.json"))
    W, H = size
    n = len(plan["beats"])
    inputs, fc = [], []
    for i, b in enumerate(plan["beats"]):
        inputs += ["-i", str(work / f"beats/{b['id']:02d}.mp4")]
        fc.append(f"[{i}:v]trim=0:{b['clip_seconds']},setpts=PTS-STARTPTS,scale={W}:{H}:force_original_aspect_ratio=decrease,"
                  f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,fps=30[v{i}]")
    fc.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[vcat]")
    vlabel, idx = "vcat", n
    if captions_on:
        for i, b in enumerate(plan["beats"]):
            p = work / f"captions/cap_{b['id']:02d}.png"
            if not p.exists():
                continue
            inputs += ["-i", str(p)]
            cap_start = b["start"] + lead
            end = b["start"] + b["clip_seconds"]
            fc.append(f"[{vlabel}][{idx}:v]overlay=0:0:enable='between(t,{cap_start},{end})'[vo{i}]")
            vlabel = f"vo{i}"; idx += 1
    alabels = []
    for i, b in enumerate(plan["beats"]):
        p = work / f"narration/{b['id']:02d}.mp3"
        if not p.exists():
            continue
        inputs += ["-i", str(p)]
        ms = int((b["start"] + lead) * 1000)
        fc.append(f"[{idx}:a]adelay={ms}|{ms}[na{i}]"); alabels.append(f"[na{i}]"); idx += 1
    music = work / "music.mp3"
    if music.exists():
        inputs += ["-i", str(music)]
        fc.append(f"[{idx}:a]atrim=0:{plan['total_seconds']},volume=-18dB[mu]"); alabels.append("[mu]"); idx += 1
    if alabels:
        fc.append("".join(alabels) + f"amix=inputs={len(alabels)}:normalize=0,atrim=0:{plan['total_seconds']}[aout]")
        amap = ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k"]
    else:
        amap = []
    out = work / "film.mp4"
    _run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc),
          "-map", f"[{vlabel}]", *amap, "-t", str(plan["total_seconds"]),
          "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", str(out)])
    return out

if __name__ == "__main__":
    print(assemble(Path(sys.argv[1]), captions_on="--no-captions" not in sys.argv))
