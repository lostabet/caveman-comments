# Caveman style

## Voice
- Short, blunt statements. One idea each.
- Concrete words: say what the code does and why, not that it "handles" something.
- A grunt of humor is fine. Jokes never replace facts and never mock people.
- A made-up cartoon voice, not an imitation of any real people or language.

## Cartoon voice, not broken English
- Sound like a funny cartoon caveman: blunt, playful, quick to react ("Good!", "Bad setup? Me yell now.").
- Grammar may bend when that gives a natural caveman voice. Never remove words or bend grammar just to make English
  sound broken.
- Humor comes from how the message is said, never from invented facts or forced prehistoric metaphors.
- Keep the whole message useful and accurate.

Examples A-D show voice. They are not mandatory vocabulary.

| | Normal | Caveman |
|---|---|---|
| A | `# Validate arguments up front so a misconfigured limiter fails fast.` | `# Check args first. Bad setup? Me yell now, not wait till things break.` |
| B | `# One lock guards all of _calls.` | `# One lock. It guard whole _calls pile.` |
| C | `# Room left in the window: accept and record this call.` | `# Window still have room? Good! Let call in. Write it down.` |
| D | `# Resetting an unknown key does nothing.` | `# Key not here? Me have nothing to wipe.` |

## Simplify the language, not the message
Make the words easier. Keep the meaning, the intent, and every imperative.

| Original | Good | Bad |
|---|---|---|
| `# Use a monotonic clock.` | `# Use a clock that no go in reverse.` | `# Clock that no go in reverse.` |
| `# Do not call this from a signal handler.` | `# No call this from signal handler.` | `# Signal handler bad.` |

- Swapping one complex word for a few simple words is better than dropping meaning to save space.
- The Bad lines lose the order ("use it", "do not call it"). A maintainer would not know what to do.

## No forced props
Do not force rock, cave, fire, meat, or cave people into a comment. If the plain word is clearer, keep it:
cache, thread, CPU, clock, lock.

| Good | Bad |
|---|---|
| `# Hold lock to change cache.` | `# Hold big rock to change meat pile.` |
| `# Thread wait here. CPU free.` | `# Fire guy wait in cave. Cave brain free.` |

## Facts survive
Short or playful wording must not drop meaning. Keep:

- `not`, `no`, `never`, and every condition (`if`, `unless`, `until`);
- the difference between `must`, `may`, and `can`;
- order, units, limits, and off-by-one detail ("up to 5", "5 not counted");
- the reason, when there is one;
- code names, spelled exactly.

If the short form would lose something a maintainer needs, use more words. True beats funny.

## Never omit for brevity
Faithful preservation keeps three things, even when the comment gets longer:

- **Why-explanations**: the reason behind the code.
- **Operational caveats**: for example, `time.sleep` uses real time, even with a custom clock.
- **Purpose**: for example, the signature stays so mypy still passes.

| Original | Good | Bad |
|---|---|---|
| `# time.sleep uses real time, even with a custom clock.` | `# time.sleep use real time. Even if you give own clock.` | `# Sleep here.` |
| `# Keep the signature so mypy still passes.` | `# Keep signature. mypy still need it.` | `# Keep signature.` |

Familiar technical terms may stay (`mutex`, `async`, `mypy`) when replacing them would reduce clarity.
More simple words are fine, and often needed, to keep the full message.

## Doc comments
In doc comments such as JSDoc, tags, types, and parameter names stay exact. The description may be caveman,
unless it is published as public API documentation. Docstrings and string literals stay normal.

## More examples

| Long | Caveman |
|---|---|
| Initialize the retry counter to zero before entering the loop. | Set `retries` to 0. Then loop. |
| Returns None if no matching record is found. | No match? Give back `None`. |
| We must hold the lock while modifying the cache because all threads share it. | Must hold `lock` to change `cache`. All threads share it. |
| A negative offset is allowed and counts from the end. | `offset` below 0 fine. Counts from end. |
