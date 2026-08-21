# paper-film: design

Date: 2026-08-20. Status: approved by Tarik in conversation.

## What it is

A Claude Code skill that turns a short story into a handmade paper-cut stop-motion film with narration, music, and captions. The user answers five questions. Claude writes the narration script and fills a fixed JSON template (the "paper theater" look). The skill shows a beat table and the cost. On yes, it generates one clip per beat with Higgsfield `minimax_h3`, one narration file per beat with ElevenLabs, one music bed with Higgsfield `seed_audio`, and stitches everything with ffmpeg into `film.mp4`.

Name: `paper-film`. Location: `~/Projects/paper-film`, symlinked to `~/.claude/skills/paper-film`. Triggers: "make a paper-cut film", "stop-motion story", "paper theater video", "animate this story as paper cutouts".

## Decisions already made

| Question | Decision | Why |
|---|---|---|
| Output | One stitched film, 20 to 60 s | A storyboard with beats needs more than one clip; a single clip ignores the beats |
| Interview depth | Five questions, then Claude drafts | Enough to write a script; not twenty questions |
| Style | Paper-cut only; `visual_style` block locked | One look done well; a second style is a new template file later |
| Continuity | Beat N+1 gets beat N's last frame as `start_image` | Cheapest way to keep characters and sets consistent across cuts |
| Narration | ElevenLabs via the connected MCP tool | Best voice; already connected; voice id from local config, never in the skill |
| Music | One `seed_audio` bed, ducked under narration | One call; effects per beat are out of scope for v1 |
| Captions | Burned in, one per narration line, PNG overlays | This machine's ffmpeg has no text filter; PNG overlay works and was proven today |
| Timing | Narration drives the cut | The script is written first; clip length is derived from the spoken line |

## Flow

1. Interview. One question at a time: story in one line; who is in it; where; length (20/30/45/60 s); mood. Skip what the user already said.
2. Draft. Narration script first, one or two lines per beat, plain words, ~2.5 words per second. Beat count and clip lengths derive from the script via `scripts/plan.py`. Then characters, environments, props, beats in `template.json`.
3. Gate. Print the beat table (beat, seconds, action, narration line) and cost (video credits, music credits, ElevenLabs characters). Ask: generate, edit a beat, or stop. Nothing is spent before yes.
4. Narration. One ElevenLabs call per beat → `narration/NN.mp3`. Measure each with ffprobe. If a line exceeds its clip, step the clip up (re-run `plan.py`).
5. Video. One `minimax_h3` call per beat, sequential, `--wait`. Beat 1 text-to-video. Beat N+1 passes `--start-image` from `scripts/last_frame.sh beats/NN.mp4`. Prompt per beat = fixed style block (`references/style-block.md`, ~80 words) + beat description, character action, camera, visual focus. Never the whole template. Aspect ratio 16:9 default; `--aspect 9:16` flag exists but is untested in v1.
6. Drift check. Contact sheet of each clip's last frame shown to the user. User names any beat to regenerate. Only that beat is redone.
7. Music. One `seed_audio` call, prompt from the mood, duration = film length.
8. Assemble. `scripts/assemble.py`: trim each clip to its beat length, concat, narration at each beat start, music at −18 dB under narration, captions overlaid. Output `film.mp4`, 2K, 30 fps.
9. Deliver. Path, final beat table, credits spent. Work folder kept for single-beat regeneration.

## Files

```
SKILL.md
references/template.json       the user-supplied template with visual_style locked
references/style-block.md      compressed style text for every beat prompt
references/interview.md        the five questions; answer → script rules
references/prompt-rules.md     beat prompt shape, length cap (~150 words), what to omit
scripts/plan.py                script.json + template.json → plan.json (beats, seconds, cost). No network.
scripts/last_frame.sh          clip → png
scripts/captions.py            lines → PNG overlays
scripts/assemble.py            clips + narration + music + captions → film.mp4
tests/test_plan.py
tests/test_assemble.py
docs/decisions/001-beat-chaining.md
```

Work folder per film: `<scratchpad>/paper-film/<slug>/` with `template.json`, `script.json`, `plan.json`, `beats/`, `narration/`, `music.mp3`, `captions/`, `film.mp4`. Nothing is written into a user repo.

## Rules in code

- Clip length = ceil(narration_seconds + 1.5) rounded up to even; min 4; max 12. Over 12 → Claude splits the beat.
- Cost: video = 4 credits × seconds (verified 2026-08-20 via `higgsfield generate cost`); music ≈ per `seed_audio` cost query at run time; ElevenLabs = characters in script.
- `minimax_h3` forbids mixing `start_image` with reference media. The skill never passes references.
- Each beat is its own call. Failure at beat N keeps 1..N−1. One automatic retry, then ask.
- Assembler requires all beats. Missing music → assemble without, say so.

## Who does what

Claude: interview, script, template, beat prompts, the Higgsfield CLI and ElevenLabs MCP calls (following `higgsfield-generate` rules: `--wait`, no raw IDs in chat). Scripts: anything with numbers or files. The split keeps the creative part flexible and the mechanical part testable.

## Testing

- `test_plan.py`: length rounding, min/max, split signal, cost math.
- `test_assemble.py`: three synthetic color clips + silent audio + two captions → duration correct, file plays, caption pixels present.
- No network or credits in tests.
- One documented dry run: 12 s, 2 beats, ~60 credits, run by Claude before handover.

## Out of scope for v1

Per-beat sound effects; multiple styles; word-level caption timing; tested vertical output; re-scripting a beat after assembly; any web UI.

## How we will know it worked

A stranger's 30-second story, typed in five answers, comes out as a film whose characters look the same in beat 5 as in beat 1, with readable captions and audible narration, for about 130 credits, with no hand editing.
