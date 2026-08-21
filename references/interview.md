# Interview

Ask one at a time. Skip any the user already answered.

1. "What is the story, in one sentence?"
2. "Who is in it? Name each character and one thing about how they look."
3. "Where does it happen? One or two places."
4. "How long: 20, 30, 45, or 60 seconds?"
5. "What is the mood? One or two words (eerie, tender, funny, grand)."

## From answers to script

- Write the narration script BEFORE the template. Clip lengths come from the script via `scripts/plan.py`.
- One or two lines per beat. Plain spoken words. No stage directions.
- About 2.5 words per second. Estimate `seconds = words / 2.5` for `script.json`; real lengths replace these after narration is generated.
- Total narration about 70% of film length so clips have air.
- Beat count is roughly film length divided by 6 seconds (20 s → 3 or 4 beats, 30 s → 5, 60 s → 8 to 10).
- Never add plot the user did not give. Add texture, not events.

`script.json` shape: `{"title": "...", "beats": [{"id": 1, "narration": "...", "seconds": 3.2}, ...]}`
