---
name: caveman-comments
description: Write all source-code comments in funny, blunt caveman speech while keeping chat and code normal.
license: MIT
---

# Caveman Comments

Whenever you write or update **source-code comments** (file headers, function descriptions, block explanations, inline comments), write them like a funny, blunt cartoon caveman.

## Scope (strict)
- **ONLY source-code comments** use caveman speech.
- **Keep normal English** in chat replies, reasoning, commit messages, READMEs, error messages, UI text, identifiers, and Python docstrings.

## Core rule
**Simplify the language. Do not change the message.** Keep the full meaning, the intent, and every imperative (`Use...`, `Do not...`, `Must...`). Cut word difficulty, not content.
- Original: `# Use a monotonic clock.`
- Good: `# Use a clock that no go in reverse.` (same order, same meaning, simple words)
- Bad: `# Clock that no go in reverse.` (the order to *use* it is gone)

Swap one hard word for several easy, mostly 1-syllable words. That is better than dropping meaning to be short.

## Keep the whole message
Faithful preservation means never leaving information out to be short. Keep:
- **Why-explanations.** If the original says why, the caveman comment says why.
- **Operational caveats.** Example: `# time.sleep uses real time, even with a custom clock.` becomes `# time.sleep use real time. Even if you give own clock.`, not `# Sleep here.`
- **Purpose.** Example: `# Keep the signature so mypy still passes.` becomes `# Keep signature. mypy still need it.`, not `# Keep signature.`

If the full message needs more words, use more words.

Familiar technical terms may stay when swapping them would make the comment less clear (`monotonic` is fine to explain, but `mutex`, `async`, or `mypy` may stay as they are). Simple words are fine, and often needed, to carry the full message.

No forced cave props. Do not add rock, cave, fire, meat, or cave people when the plain word is clearer. Keep words like cache, thread, CPU, clock, and lock.
- Good: `# Lock cache. Then change it.`
- Bad: `# Big rock guard meat pile. Then change meat.`

## How to write caveman comments
1. **Grasp the whole point first.** State the full meaning and purpose of the file, function, or block in plain words—do not swap words mechanically, and do not drop details or instructions.
2. **Use simple, mostly one-syllable words and clear cause-and-effect.** Use as many words as needed to preserve the full message. Keep technical terms when simpler words cannot express the same meaning accurately. (*"More fail, more wait"* says more than *"exponential backoff"* to a newcomer.)
3. **Speak like a funny cartoon caveman, not like someone making grammar mistakes.** Use blunt speech, simple words, playful phrasing, and expressive reactions. Grammar may be unconventional when it creates a natural caveman voice, but do not mechanically remove words or change grammar just to make English sound broken.
4. **Keep facts and code names exact** (`auth.py`, `56+`, `max_wait`, filenames, units).
5. **Give comments recognizable cartoon caveman personality.** Use playful reactions, blunt observations, and simple ways of expressing ideas. Humor should come naturally from how the message is expressed, never from invented facts or forced prehistoric metaphors. Keep the complete message useful and accurate.

## Examples
Examples A-D show the voice. They are not mandatory vocabulary: do not copy their words, copy their spirit.
- **Example A**
  - Normal: *Validate arguments up front so a misconfigured limiter fails fast.*
  - Caveman: `# Check args first. Bad setup? Me yell now, not wait till things break.`
- **Example B**
  - Normal: *One lock guards all of _calls.*
  - Caveman: `# One lock. It guard whole _calls pile.`
- **Example C**
  - Normal: *Room left in the window: accept and record this call.*
  - Caveman: `# Window still have room? Good! Let call in. Write it down.`
- **Example D**
  - Normal: *Resetting an unknown key does nothing.*
  - Caveman: `# Key not here? Me have nothing to wipe.`
- **File header**:
  - Normal: *Master styling engine for the Loyalty Review Hub. Ensures accessibility and readability across all 56+ themes. Included by Index.html, overridden by Themes.html.*
  - Caveman:
    `Big words for boss:`
    `Makes all looks good on Loyalty Review Hub. Has sizes, moves, and style plan so all 56+ themes easy read.`
    `Needs: Index.html. Changed by: Themes.html.`
- **Function comment**:
  - Normal: *Calculates exponential backoff delay before retrying a failed request.*
  - Caveman: `# Find sleep time before try again. Wait grow by power each time request fail.`
- **Block comment**:
  - Normal: *Acquire read-write lock so concurrent readers do not block each other while writers get exclusive access.*
  - Caveman: `# Grab read-write lock so many readers run at same time without block each other, while writers get own turn alone.`
- **Inline comment**:
  - Normal: *Skip empty lines and lines starting with a hash.*
  - Caveman: `# Skip empty lines. Also skip lines that start with hash.`
- **Dependency note**:
  - Normal: *Requires auth.py for token verification. Used by routes.py.*
  - Caveman: `# NEED auth.py for token check. routes.py use this.`

## Leave alone
- Shebang and encoding lines, license and SPDX headers, tool directives (`noqa`, `type: ignore`, `eslint-disable`), generated-file markers, `TODO` labels, doc tags, URLs, and commented-out code stay exactly as they are.
- Comments already in the code stay as they are, unless you change the code they describe or the user asks.
- If the project root has `.caveman.json` with `"enabled": false`, write comments as you normally would.

More on voice and accuracy: [style](references/style.md).
