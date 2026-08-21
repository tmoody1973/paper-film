#!/usr/bin/env python3
"""Turn a narration script into a beat plan with clip lengths and cost. No network."""
import json, math, sys
from typing import Optional

AIR = 1.5
MIN_CLIP, MAX_CLIP = 4, 12

def clip_seconds(narration_seconds: float) -> Optional[int]:
    raw = math.ceil(narration_seconds + AIR)
    even = raw if raw % 2 == 0 else raw + 1
    if even > MAX_CLIP:
        return None
    return max(MIN_CLIP, even)

def plan(script: dict, price_per_second: int = 4) -> dict:
    beats, start, needs_split = [], 0, []
    for b in script["beats"]:
        secs = clip_seconds(float(b["seconds"]))
        if secs is None:
            needs_split.append(b["id"])
            secs = MAX_CLIP
        beats.append({"id": b["id"], "narration": b["narration"],
                      "narration_seconds": float(b["seconds"]), "clip_seconds": secs, "start": start})
        start += secs
    return {"title": script.get("title", ""), "beats": beats, "total_seconds": start,
            "video_credits": start * price_per_second,
            "characters": sum(len(b["narration"]) for b in script["beats"]),
            "needs_split": needs_split}

if __name__ == "__main__":
    print(json.dumps(plan(json.load(open(sys.argv[1]))), indent=2))
