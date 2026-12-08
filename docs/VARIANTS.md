# Variants

Three settings decide how the skill behaves.

| Key | Values | Default | Decides |
|---|---|---|---|
| `mode` | `practical`, `strict` | `practical` | Which words a comment may use |
| `existing` | `leave`, `convert`, `preserve` | `leave` | What happens to comments that were already there |
| `enforcement` | `off`, `warn`, `strict` | `warn` | What hooks do about a comment that breaks the word rules |

`mode` and `existing` together make the six variants. New comments are caveman in all of them.

## Setting them

At install, for every project:

    python3 install.py --agent claude --variant strict+preserve --enforcement warn

This writes `variant.json` beside the installed `SKILL.md`. For one project, `.caveman.json` at its root wins over it:

```json
{"enabled": true, "mode": "practical", "existing": "preserve", "enforcement": "warn"}
```

Every key is optional. `"enabled": false` turns the skill off in that project. A file with an unknown key or value is
refused. To see the rules in force and where each came from, run `caveman.py status`.

## Mode

- **`practical`**: ordinary words must be one syllable. Listed technical terms and acronyms of two to five capitals
  pass. Add real terms to `.caveman-terms` at the project root, one word per line.
- **`strict`**: every word of prose must be one syllable. No term list. Names that are code go in backticks.

Code-like tokens are skipped in both. The exact rules are in [LANGUAGE.md](LANGUAGE.md).

## Existing

- **`leave`**: old comments are not restyled. The tool's `apply` command refuses.
- **`convert`**: old comments may be rewritten when you ask. **No record is kept**; only version control can bring the
  old text back.
- **`preserve`**: old comments may be rewritten when you ask, and each original is recorded in
  `.caveman/originals.json`. `restore` puts originals back, but reports a conflict and changes nothing if the comment
  or the code near it no longer matches. It is not a substitute for version control. `restore`, `retire` and `purge`
  exit 2 and change nothing if you name an `--id` that no record has, or a path that has no records and does not exist.

Changing the setting converts nothing by itself.

## Enforcement

- **`off`**: hooks do nothing.
- **`warn`**: a new or changed comment that breaks the word rules is reported once, with its place.
- **`strict`**: on hosts that support it, the hook also asks the agent to stop and fix it. The edit has already
  happened; nothing is undone.

What each host really gets is in [HOOKS.md](HOOKS.md). Enforcement does not change what the commands do. It is not the
same thing as `mode: strict`.

## Examples

These pass both modes:

| Long | Caveman |
|---|---|
| This function returns None if no matching record is found. | no match? give back `None`. |
| We must hold the lock while modifying the cache because all threads share it. | must hold `lock` to change `cache`. all threads share it. |
| A negative offset is allowed, and it counts from the end. | `offset` less than 0 is good. it counts from end. |

These pass `practical` but not `strict`, because they use technical terms:

| Long | Caveman |
|---|---|
| Deserialize the JSON payload and validate it before we touch the database. | deserialize JSON, check it first, then touch store. |
| This callback is invoked whenever the websocket connection closes unexpectedly. | websocket drops by shock? this callback runs. |

Some comments should not be shortened:

> Retries use exponential backoff with jitter, as the payment provider requires idempotent requests to be spaced.

A short version would lose which rule comes from whom and why, so the original stays.
