# 001: One clip per beat, each started from the last frame of the one before

**Decision.** A film is made of several short clips, one per storyboard beat. Each clip after the first is generated with the previous clip's final frame as its starting image. The narration script is written first, and clip lengths are derived from it.

**Why this came up.** The video model makes one clip of 4 to 12 seconds per call. A storyboard with five beats and a 30-second story does not fit in one call. If we sent the whole template as one prompt, the beats would become suggestions the model mostly ignores. If we generated beats independently, the fox in beat 5 would not look like the fox in beat 1.

**Options.**
1. One clip, whole template as prompt. Cheapest and fastest. The storyboard is decoration. Rejected by Tarik.
2. A style anchor image passed as a reference on every beat. Locks the look well. But the model will not accept a reference image together with a start frame, so motion continuity between beats is lost.
3. Chain the last frame of each clip into the next as the start image. Cheapest way to carry characters and sets across cuts. Style can still drift over five beats, so a human checks a contact sheet of last frames before assembly.

**What we chose and why.** Option 3. Joint call. Continuity of characters across cuts is what makes it a film instead of a slideshow, and the last-frame chain is the cheapest way to get it. Option 2 is the fallback if drift turns out to be bad in practice; switching is one flag and a new test.

**Narration first.** The spoken line sets how long a beat must be. Writing the script before the template means clip lengths are real numbers (line length plus 1.5 seconds of air, rounded to an even count), not guesses.

**What we gave up.** Style can drift across beats. A human has to look at the contact sheet. Regenerating beat 3 after beat 4 exists breaks the chain for 4 and 5, so redo work cascades forward.

**How we'll know if this was right.** On a 30-second, five-beat film, a stranger cannot tell which beat boundary is which without the captions, and the main character's silhouette and color are the same in beat 5 as in beat 1.

**What actually happened.**
(Tarik fills this in.)
