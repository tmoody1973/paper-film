# paper-film Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Claude Code skill that turns five interview answers into a narrated, captioned, paper-cut stop-motion film made of beat-by-beat Higgsfield `minimax_h3` clips stitched with ffmpeg.

**Architecture:** Claude does the creative work (interview, script, template, beat prompts) and makes the Higgsfield CLI and ElevenLabs MCP calls. Python scripts do the math and the file work (beat plan and cost, last-frame grab, caption PNGs, ffmpeg assembly). The split keeps the creative side flexible and the mechanical side unit-tested without network or credits.

**Tech Stack:** Python 3.9+ stdlib + Pillow (already installed), ffmpeg/ffprobe (installed, no text filter), `higgsfield` CLI (installed, authenticated), ElevenLabs MCP tool `mcp__ElevenLabs__text_to_speech`.

**Spec:** `docs/superpowers/specs/2026-08-20-paper-film-design.md`

## Global Constraints

- Skill lives at `~/Projects/paper-film`, symlinked to `~/.claude/skills/paper-film`.
- Clip length = ceil(narration_seconds + 1.5), rounded up to even, min 4, max 12. Over 12 → split signal, never clamp.
- Video cost = 4 credits × seconds (verified 2026-08-20).
- `minimax_h3`: never pass `image_references`/`video_references`/`audio_references` when using `--start-image`.
- Work folder: `<scratchpad>/paper-film/<slug>/`. Never write into a user repo.
- No secrets, voice ids, or account names in any skill file.
- ffmpeg here has no `drawtext`; captions are PNG overlays.
- No em dashes in user-facing prose.

---

### Task 1: Beat plan and cost (`scripts/plan.py`)

**Files:**
- Create: `scripts/plan.py`
- Test: `tests/test_plan.py`

**Interfaces:**
- Produces: `clip_seconds(narration_seconds: float) -> int | None` (None = needs split), `plan(script: dict, price_per_second: int = 4) -> dict` where `script = {"beats": [{"id": 1, "narration": "...", "seconds": 4.2}, ...], "title": "..."}` and the result is `{"beats": [{"id", "narration", "narration_seconds", "clip_seconds", "start"}], "total_seconds", "video_credits", "characters", "needs_split": [ids]}`. CLI: `python3 scripts/plan.py script.json > plan.json`.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_plan.py
import json, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import plan as P

class ClipSeconds(unittest.TestCase):
    def test_rounds_up_to_even_with_air(self):
        self.assertEqual(P.clip_seconds(2.0), 4)   # 3.5 -> 4
        self.assertEqual(P.clip_seconds(4.2), 6)   # 5.7 -> 6
        self.assertEqual(P.clip_seconds(6.6), 10)  # 8.1 -> 9 -> 10
    def test_min_and_max(self):
        self.assertEqual(P.clip_seconds(0.5), 4)
        self.assertEqual(P.clip_seconds(10.4), 12)
        self.assertIsNone(P.clip_seconds(10.6))   # 12.1 -> needs split

class Plan(unittest.TestCase):
    SCRIPT = {"title": "t", "beats": [
        {"id": 1, "narration": "A fox wakes.", "seconds": 2.0},
        {"id": 2, "narration": "It walks to the river and looks.", "seconds": 4.2},
    ]}
    def test_totals_and_cost(self):
        r = P.plan(self.SCRIPT)
        self.assertEqual([b["clip_seconds"] for b in r["beats"]], [4, 6])
        self.assertEqual([b["start"] for b in r["beats"]], [0, 4])
        self.assertEqual(r["total_seconds"], 10)
        self.assertEqual(r["video_credits"], 40)
        self.assertEqual(r["characters"], len("A fox wakes.") + len("It walks to the river and looks."))
        self.assertEqual(r["needs_split"], [])
    def test_split_signal(self):
        r = P.plan({"title": "t", "beats": [{"id": 1, "narration": "x", "seconds": 11.0}]})
        self.assertEqual(r["needs_split"], [1])

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd ~/Projects/paper-film && python3 -m unittest tests.test_plan -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'plan'`

- [ ] **Step 3: Write minimal implementation**

```python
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
    script = json.load(open(sys.argv[1]))
    print(json.dumps(plan(script), indent=2))
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m unittest tests.test_plan -v`
Expected: 4 tests OK

- [ ] **Step 5: Commit**

```bash
git add scripts/plan.py tests/test_plan.py && git commit -m "feat: beat plan and cost"
```

---

### Task 2: Last frame and captions (`scripts/last_frame.sh`, `scripts/captions.py`)

**Files:**
- Create: `scripts/last_frame.sh`, `scripts/captions.py`
- Test: `tests/test_captions.py`

**Interfaces:**
- Produces: `last_frame.sh <clip.mp4> <out.png>`; `captions.render(lines: list[str], out_dir: Path, size=(1920,1080)) -> list[Path]` writing `cap_01.png ...` transparent PNGs with a dark bar and white text; CLI `python3 scripts/captions.py plan.json captions/`.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_captions.py
import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import captions
from PIL import Image

class Captions(unittest.TestCase):
    def test_renders_one_png_per_line_with_text_pixels(self):
        out = Path(tempfile.mkdtemp())
        files = captions.render(["A fox wakes.", "It walks to the river."], out)
        self.assertEqual([f.name for f in files], ["cap_01.png", "cap_02.png"])
        im = Image.open(files[0]); self.assertEqual(im.size, (1920, 1080)); self.assertEqual(im.mode, "RGBA")
        # bar region has non-transparent pixels, top of frame is transparent
        self.assertGreater(im.getpixel((960, 1000))[3], 0)
        self.assertEqual(im.getpixel((960, 100))[3], 0)

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest tests.test_captions -v` → FAIL, no module `captions`.

- [ ] **Step 3: Write implementation**

```bash
#!/usr/bin/env bash
# scripts/last_frame.sh <clip.mp4> <out.png> : grab the final frame for start_image chaining
set -euo pipefail
ffmpeg -v error -y -sseof -0.1 -i "$1" -frames:v 1 -update 1 "$2"
```

```python
#!/usr/bin/env python3
"""Render caption PNG overlays (this ffmpeg has no text filter)."""
import json, sys, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

def render(lines, out_dir: Path, size=(1920, 1080)):
    out_dir.mkdir(parents=True, exist_ok=True)
    W, H = size
    font = ImageFont.truetype(FONT, int(H * 0.05))
    files = []
    for i, text in enumerate(lines, 1):
        im = Image.new("RGBA", size, (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        wrapped = textwrap.wrap(text, width=48)[:2]
        bar_h = int(H * 0.075) * (len(wrapped) + 1)
        d.rectangle([0, H - bar_h, W, H], fill=(0, 0, 0, 185))
        y = H - bar_h + int(H * 0.02)
        for line in wrapped:
            w = d.textlength(line, font=font)
            d.text(((W - w) / 2, y), line, font=font, fill="white"); y += int(H * 0.065)
        p = out_dir / f"cap_{i:02d}.png"; im.save(p); files.append(p)
    return files

if __name__ == "__main__":
    plan = json.load(open(sys.argv[1]))
    for p in render([b["narration"] for b in plan["beats"]], Path(sys.argv[2])):
        print(p)
```

- [ ] **Step 4: Run tests** → `python3 -m unittest tests.test_captions -v` → OK. Also `chmod +x scripts/last_frame.sh`.

- [ ] **Step 5: Commit** `git add scripts tests && git commit -m "feat: last frame grab and caption overlays"`

---

### Task 3: Assembler (`scripts/assemble.py`)

**Files:**
- Create: `scripts/assemble.py`
- Test: `tests/test_assemble.py`

**Interfaces:**
- Consumes: `plan.json` from Task 1, caption PNGs from Task 2.
- Produces: `assemble(work: Path) -> Path` reading `work/plan.json`, `work/beats/NN.mp4`, `work/narration/NN.mp3` (optional), `work/music.mp3` (optional), `work/captions/cap_NN.png`; writes `work/film.mp4`. CLI: `python3 scripts/assemble.py <work_dir> [--no-captions]`.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_assemble.py
import json, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import assemble, captions

def mk_clip(path, color, secs):
    subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i",f"color=c={color}:s=640x360:d={secs}:r=30",
                    "-c:v","libx264","-pix_fmt","yuv420p",str(path)], check=True)
def mk_tone(path, secs):
    subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i",f"sine=frequency=440:duration={secs}",
                    "-c:a","libmp3lame",str(path)], check=True)
def duration(path):
    return float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(path)],
                                capture_output=True,text=True).stdout.strip())

class Assemble(unittest.TestCase):
    def test_stitches_beats_with_audio_and_captions(self):
        work = Path(tempfile.mkdtemp())
        (work/"beats").mkdir(); (work/"narration").mkdir()
        plan = {"beats":[{"id":1,"narration":"one","clip_seconds":4,"start":0},
                         {"id":2,"narration":"two","clip_seconds":4,"start":4}],"total_seconds":8}
        json.dump(plan, open(work/"plan.json","w"))
        mk_clip(work/"beats/01.mp4","red",5); mk_clip(work/"beats/02.mp4","blue",4)  # 01 is over-long, must be trimmed
        mk_tone(work/"narration/01.mp3",2); mk_tone(work/"narration/02.mp3",2); mk_tone(work/"music.mp3",8)
        captions.render(["one","two"], work/"captions", size=(640,360))
        out = assemble.assemble(work, size=(640,360))
        self.assertTrue(out.exists())
        self.assertAlmostEqual(duration(out), 8.0, delta=0.3)
        streams = subprocess.run(["ffprobe","-v","error","-show_entries","stream=codec_type","-of","csv=p=0",str(out)],
                                 capture_output=True,text=True).stdout
        self.assertIn("video", streams); self.assertIn("audio", streams)

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run** → FAIL, no module `assemble`.

- [ ] **Step 3: Write implementation**

```python
#!/usr/bin/env python3
"""Stitch beat clips + narration + music + caption overlays into film.mp4."""
import json, subprocess, sys
from pathlib import Path

def _run(args): subprocess.run(args, check=True)

def assemble(work: Path, size=(1920, 1080), captions_on=True) -> Path:
    plan = json.load(open(work / "plan.json"))
    W, H = size
    n = len(plan["beats"])
    inputs, fc = [], []
    # video: trim each beat to its planned length, scale, concat
    for i, b in enumerate(plan["beats"]):
        inputs += ["-i", str(work / f"beats/{b['id']:02d}.mp4")]
        fc.append(f"[{i}:v]trim=0:{b['clip_seconds']},setpts=PTS-STARTPTS,scale={W}:{H}:force_original_aspect_ratio=decrease,"
                  f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,fps=30[v{i}]")
    fc.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[vcat]")
    vlabel = "vcat"
    # captions: overlay each PNG during its beat
    idx = n
    if captions_on:
        for i, b in enumerate(plan["beats"]):
            p = work / f"captions/cap_{b['id']:02d}.png"
            if not p.exists(): continue
            inputs += ["-i", str(p)]
            end = b["start"] + b["clip_seconds"]
            fc.append(f"[{vlabel}][{idx}:v]overlay=0:0:enable='between(t,{b['start']},{end})'[vo{i}]")
            vlabel = f"vo{i}"; idx += 1
    # audio: narration delayed to beat start, music ducked, all mixed
    alabels = []
    for i, b in enumerate(plan["beats"]):
        p = work / f"narration/{b['id']:02d}.mp3"
        if not p.exists(): continue
        inputs += ["-i", str(p)]
        fc.append(f"[{idx}:a]adelay={int(b['start']*1000)}|{int(b['start']*1000)}[na{i}]"); alabels.append(f"[na{i}]"); idx += 1
    music = work / "music.mp3"
    if music.exists():
        inputs += ["-i", str(music)]
        fc.append(f"[{idx}:a]atrim=0:{plan['total_seconds']},volume=-18dB[mu]"); alabels.append("[mu]"); idx += 1
    if alabels:
        fc.append("".join(alabels) + f"amix=inputs={len(alabels)}:normalize=0,atrim=0:{plan['total_seconds']}[aout]")
        amap = ["-map", "[aout]"]
    else:
        amap = []
    out = work / "film.mp4"
    _run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc),
          "-map", f"[{vlabel}]", *amap, "-t", str(plan["total_seconds"]),
          "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
          *(["-c:a", "aac", "-b:a", "192k"] if amap else []), str(out)])
    return out

if __name__ == "__main__":
    work = Path(sys.argv[1]); print(assemble(work, captions_on="--no-captions" not in sys.argv))
```

- [ ] **Step 4: Run** → `python3 -m unittest tests.test_assemble -v` → OK (≈10 s).

- [ ] **Step 5: Commit** `git add scripts/assemble.py tests/test_assemble.py && git commit -m "feat: ffmpeg assembler"`

---

### Task 4: References (template, style block, interview, prompt rules)

**Files:**
- Create: `references/template.json`, `references/style-block.md`, `references/interview.md`, `references/prompt-rules.md`

**Interfaces:**
- Produces: the locked `visual_style` block (verbatim from the user's template) in `template.json`; an ~80-word `style-block.md` used as the prefix of every beat prompt; interview questions; beat-prompt shape.

- [ ] **Step 1: Write `references/template.json`** — the user-supplied template verbatim (archetype, duration, prompt.concept, camera_direction, visual_style, characters, environments, props, storyboard). Keep `visual_style` exactly as given; it is the locked part.

- [ ] **Step 2: Write `references/style-block.md`**

```
Handmade paper-cut stop-motion, a miniature paper theater photographed on a real set. Layered corrugated cardboard and craft paper cut-outs, visible fibers, torn edges, rough scissor cuts, glue marks, matte surfaces. Stepped frame-by-frame movement with visible jumps; rigid articulated paper characters; limited animation. Hard theatrical lighting with hard-edged shadows between layers. Flat layered diorama: foreground, middle ground, background planes. Locked or very restrained camera. Not CGI, not photoreal, not smooth.
```

- [ ] **Step 3: Write `references/interview.md`**

```
Ask one at a time. Skip any the user already answered.
1. "What is the story, in one sentence?"
2. "Who is in it? Name each character and one thing about how they look."
3. "Where does it happen? One or two places."
4. "How long: 20, 30, 45, or 60 seconds?"
5. "What is the mood? One or two words (eerie, tender, funny, grand)."

Script rules: one or two lines per beat; plain spoken words; about 2.5 words per second; estimate seconds = words / 2.5; total narration about 70% of film length so clips have air. Beat count = film length / ~6 s. Write the script BEFORE the template; clip lengths come from the script via scripts/plan.py.
```

- [ ] **Step 4: Write `references/prompt-rules.md`**

```
Beat prompt = style block (verbatim) + blank line + this beat only:
- "Scene:" environment name and 1 sentence of the diorama
- "Characters:" who is on stage, 1 clause each (silhouette, color)
- "Action:" the stepped stop-motion movement in this beat
- "Camera:" the locked/framed shot from the template
- "Focus:" the one element that should dominate
Cap ~150 words after the style block. Never paste the whole template. No dialogue text. No on-screen words. For beat 2+, say "continues from the previous frame" and do not re-describe what the start image already shows.
```

- [ ] **Step 5: Commit** `git add references && git commit -m "docs: template, style block, interview, prompt rules"`

---

### Task 5: SKILL.md

**Files:**
- Create: `SKILL.md`

**Interfaces:**
- Consumes: every script and reference above by path. Calls `higgsfield generate create minimax_h3 ... --wait`, `higgsfield generate create seed_audio ... --wait`, MCP `mcp__ElevenLabs__text_to_speech`.

- [ ] **Step 1: Write SKILL.md**

```markdown
---
name: paper-film
description: "Turn a short story into a handmade paper-cut stop-motion film with narration, music, and burned-in captions. Five-question interview, then beat-by-beat Higgsfield MiniMax H3 clips chained by last frame, ElevenLabs narration, a Seed Audio music bed, stitched with ffmpeg. Use when the user says make a paper-cut film, stop-motion story, paper theater video, or animate this story as paper cutouts. Shows cost and waits for yes before spending anything."
---

# paper-film

Follow `higgsfield-generate` rules for every Higgsfield call: `--wait`, no raw IDs or JSON in chat, one question at a time.

## 0. Bootstrap
- `higgsfield account status`; if not authenticated, ask the user to run `higgsfield auth login`.
- Work folder: `<scratchpad>/paper-film/<slug>/`. Create `beats/ narration/ captions/`. Never write into a user repo.
- Tools: `python3 scripts/plan.py`, `scripts/last_frame.sh`, `scripts/captions.py`, `scripts/assemble.py` (paths relative to this skill folder).

## 1. Interview
Use `references/interview.md`. One question per message. Stop when all five are answered.

## 2. Script, then template
Write `script.json`: `{"title", "beats":[{"id","narration","seconds"}]}` per the script rules. Run `plan.py script.json > plan.json`. If `needs_split` is non-empty, split those beats and re-run. Then fill `template.json` from `references/template.json`: concept, characters, environments, props, storyboard beats matching plan ids and times. Keep `visual_style` verbatim.

## 3. Gate (nothing spent before yes)
Print a table: beat, seconds, one-line action, narration line. Then cost: `video_credits` from plan.json, music cost from `higgsfield generate cost seed_audio --prompt x --duration <total>`, ElevenLabs characters. Ask: generate, edit a beat, or stop.

## 4. Narration
For each beat, call the ElevenLabs MCP `text_to_speech` with the narration line and the user's default voice from local config; save to `narration/NN.mp3`. Measure with `ffprobe -show_entries format=duration`. Update `script.json` seconds with real values and re-run `plan.py`. If a clip length changed, say so in one line.

## 5. Video, one beat at a time
For beat 1: `higgsfield generate create minimax_h3 --prompt "<style block + beat prompt>" --duration <clip_seconds> --aspect_ratio 16:9 --wait --json` then download the result to `beats/01.mp4`.
For beat N>1: `scripts/last_frame.sh beats/(N-1).mp4 beats/(N-1)_last.png`, then the same call with `--start-image beats/(N-1)_last.png`. Never pass `--image`/`--video`/`--audio` references together with `--start-image`.
Prompt shape: `references/prompt-rules.md`. On failure: retry once, then ask.

## 6. Drift check
Grab the last frame of every beat into one contact sheet (PIL, one row). Show it. "Any beat to redo?" Redo only named beats (same command, same start image).

## 7. Music
`higgsfield generate create seed_audio --prompt "<mood> music box, soft paper rustle, theatrical, no vocals" --duration <total_seconds> --wait --json` → `music.mp3`. If it fails, continue without music and say so.

## 8. Assemble and deliver
`python3 scripts/captions.py plan.json captions/` then `python3 scripts/assemble.py <work>` (add `--no-captions` if asked). Deliver: path to `film.mp4`, the final beat table, credits spent. Keep the work folder; offer single-beat regeneration.

## Rules
- Cost before spending. One beat per call. Retry once, then ask.
- No secrets, voice ids, or account names in this skill. Voice comes from the user's local ElevenLabs config.
- The audited story text is the user's; never add plot the user did not give.
```

- [ ] **Step 2: Symlink and verify listing**

```bash
ln -sfn ~/Projects/paper-film ~/.claude/skills/paper-film
head -3 ~/.claude/skills/paper-film/SKILL.md
```

- [ ] **Step 3: Commit** `git add SKILL.md && git commit -m "feat: paper-film SKILL.md"`

---

### Task 6: Decision record, README, dry run

**Files:**
- Create: `docs/decisions/001-beat-chaining.md`, `README.md`
- Run: 2-beat, 12 s dry run (~60 credits) per spec

- [ ] **Step 1: Write `docs/decisions/001-beat-chaining.md`** with Decision / Why this came up / Options (single clip, style-reference image, last-frame chaining) / What we chose and why (joint) / What we gave up (style can drift; references cannot be mixed with start_image) / How we'll know (beat 5 matches beat 1) / What actually happened (blank).

- [ ] **Step 2: Write `README.md`**: what it makes, install (symlink), the five questions, cost rule (4 credits/s video), limits (v1 no sound effects, no vertical tested), how to run tests: `python3 -m unittest discover tests`.

- [ ] **Step 3: Run all tests** → `python3 -m unittest discover tests -v` → all OK.

- [ ] **Step 4: Dry run.** In a fresh Claude Code session: "make a paper-cut film" with a 12-second, 2-beat story (e.g. "a paper fox finds a lantern in a dark forest"). Confirm: gate shows ≈48 video credits; narration files exist; beat 2 used beat 1's last frame; `film.mp4` plays with audio and captions. Record credits spent in README.

- [ ] **Step 5: Commit** `git add -A && git commit -m "docs: decision 001, README, dry-run notes"`
