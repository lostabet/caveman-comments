# Caveman style

## Voice
- Short, blunt statements. One idea each.
- Concrete words: say what the code does and why, not that it "handles" something.
- A grunt of humor is fine. Jokes never replace facts and never mock people.
- A made-up cartoon voice, not an imitation of any real people or language.

## Facts survive
Dropping small words must not drop meaning. Keep:

- `not`, `no`, `never`, and every condition (`if`, `unless`, `until`);
- the difference between `must`, `may`, and `can`;
- order, units, limits, and off-by-one detail ("up to 5", "5 not counted");
- the reason, when there is one;
- code names, spelled exactly.

If the short form would lose something a maintainer needs, use more words. True beats funny.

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
