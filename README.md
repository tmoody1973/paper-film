# paper-film

A Claude Code skill that turns a short story into a handmade paper-cut stop-motion film with narration, music, and captions.

You answer five questions. Claude writes a narration script, fills a fixed paper-theater template, and shows you a beat table with the cost. On yes, it makes one clip per beat with Higgsfield MiniMax H3 (each started from the previous clip's last frame so characters carry over), one narration file per beat with ElevenLabs, one music bed with Higgsfield Seed Audio, and stitches it all with ffmpeg into `film.mp4`.

## Install

```bash
git clone https://github.com/tmoody1973/paper-film ~/Projects/paper-film
ln -sfn ~/Projects/paper-film ~/.claude/skills/paper-film
```

Needs: the `higgsfield` CLI logged in, the ElevenLabs MCP server connected to Claude Code, `ffmpeg`, Python 3.9+ with Pillow.

## The five questions

1. What is the story, in one sentence?
2. Who is in it? Name each character and one thing about how they look.
3. Where does it happen?
4. How long: 20, 30, 45, or 60 seconds?
5. What is the mood?

Then say "make a paper-cut film" in Claude Code.

## Cost

Video is 4 Higgsfield credits per second of film (checked 2026-08-20). A 30-second film is about 120 credits for video plus a small music charge and about 1,000 ElevenLabs characters. The skill shows the number before it spends anything.

## Dry run, 2026-08-20

"A paper fox finds a lantern in a dark forest and carries it home." Two beats, 14 seconds. Video 56 credits, music 0.1 credits, 137 ElevenLabs characters. Each clip took 3 to 6 minutes. Beat 2 started from beat 1's last frame and kept the same fox, set, and lighting; the fox picked up the lantern and exited as written. Style held: cardboard trees, torn-paper moon, jointed paper fox.

## Limits in v1

No per-beat sound effects. One visual style (paper-cut). Captions are timed per line, not per word. Vertical output is one flag away but untested. Regenerating an early beat means redoing the beats after it, because each one starts from the previous frame.

## Tests

```bash
python3 -m unittest discover tests
```

They run without network or credits: beat math, caption rendering, and a stitched film from synthetic clips.

## Decisions

`docs/decisions/001-beat-chaining.md` explains why beats are chained by last frame and why the narration is written first.

MIT.
