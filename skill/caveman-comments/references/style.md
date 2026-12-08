# Caveman style

Judged by you, not by the checker.

- Short, direct statements. One idea each.
- Concrete words: say what the code does or why, not that it "handles" something.
- Drop articles (`a`, `an`, `the`) and helper verbs (`is`, `are`, `will`, `does`, `has been`).
- Plain verb forms: "lock keep two writers apart", "we skip", "me no trust input".
- Blunt and playful. A grunt of humour is fine. Jokes never replace facts, and never mock people.

## Accuracy comes first

Dropping small words must not drop meaning. Keep:

- `not`, `no`, `never`, and every condition (`if`, `unless`, `till`);
- the difference between `must`, `may` and `can`;
- order, units, limits and off-by-one detail ("up to 5", "5 not counted");
- the reason, when the old comment gave one;
- code names, spelled exactly, in backticks.

Read the code before you rewrite. If the old comment disagrees with the code, do not polish it into a confident
wrong statement: leave it and tell the user. If the short form loses something a maintainer needs, leave the comment
as it is.

Do not hide ordinary long words in backticks to get past the checker. Backticks are for real code names and values.

## Examples

These pass both modes.

| Long | Caveman |
|---|---|
| Initialize the retry counter to zero before entering the loop. | set `retries` to 0, then loop. |
| This function returns None if no matching record is found. | no match? give back `None`. |
| We must hold the lock while modifying the cache because all threads share it. | must hold `lock` to change `cache`. all threads share it. |
| Sleep for a short period so that we do not overwhelm the server. | nap a bit so we not swamp host. |
| There is a bug in the reader that drops the last newline, so we add it back here. | read step has bug: it eats last line end. we add it back. |
| A negative offset is allowed, and it counts from the end. | `offset` less than 0 is good. it counts from end. |

## Leave it

> Retries use exponential backoff with jitter, as the payment provider requires idempotent requests to be spaced.

A short caveman version would lose which rule comes from whom and why. Keep the original.

## Not comments, so not yours

Docstrings, string literals, error and log messages, help text and UI labels keep their normal voice.
