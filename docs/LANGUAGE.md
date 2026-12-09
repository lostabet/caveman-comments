# Caveman language rules

A fictional pop-culture caveman voice. It is not an imitation of any real people or language.

These rules are guidance to a model. No program enforces them. The text the agent actually reads is
[SKILL.md](../skill/caveman-comments/SKILL.md) and [style.md](../skill/caveman-comments/references/style.md); if this
page differs from them, they win.

## Scope

Only source-code comments: file headers, function descriptions, block explanations and inline comments. Chat replies,
reasoning, commit messages, READMEs, error messages, UI text, identifiers and Python docstrings stay in normal
English.

## How to write

1. Grasp the whole point first, then say all of it in plain words. Do not swap words mechanically, and do not drop
   details or instructions.
2. Use simple, mostly one-syllable words and clear cause and effect. Use as many words as needed to keep the full
   message. Keep technical terms when simpler words cannot say the same thing accurately.
3. Speak like a funny cartoon caveman, not like someone making grammar mistakes. Grammar may be unconventional when
   it makes a natural caveman voice, but do not remove words or change grammar just to make English sound broken.
4. Keep facts and code names exact: names, files, numbers, units.
5. Give comments a recognizable cartoon caveman personality. Humor comes from how the message is said, never from
   invented facts or forced prehistoric metaphors.

## Accuracy comes first

Shortening must not lose meaning. Keep `not`, `no` and `never`; every condition; the difference between `must`, `may`
and `can`; order, units, limits and off-by-one detail; and the reason, when there is one. If the short form would lose
something a maintainer needs, use more words.

## Examples

| Normal | Caveman |
|---|---|
| Calculates exponential backoff delay before retrying a failed request. | Find sleep time before try again. Wait grow by power each time request fail. |
| Skip empty lines and lines starting with a hash. | Skip empty lines. Also skip lines that start with hash. |
| Requires auth.py for token verification. Used by routes.py. | NEED auth.py for token check. routes.py use this. |
| Returns None if no matching record is found. | No match? Give back `None`. |

## Leave alone

Shebang and encoding lines, license and SPDX headers, tool directives, generated-file markers, `TODO` labels, doc
tags, URLs and commented-out code stay as they are. In doc comments, tags, types and parameter names stay exact.
Existing comments are not restyled unless their code changes or you ask.

## Other human languages

The rules and examples are written for English. Other languages have not been tried.
