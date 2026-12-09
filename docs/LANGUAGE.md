# Caveman language rules

A fictional pop-culture caveman voice. It is not an imitation of any real people or language.

These rules are guidance to a model. No program enforces them. The text the agent actually reads is
[SKILL.md](../skill/caveman-comments/SKILL.md) and [style.md](../skill/caveman-comments/references/style.md); if this
page differs from them, they win.

## Scope

Only source-code comments: file headers, function descriptions, block explanations and inline comments. Chat replies,
reasoning, commit messages, READMEs, error messages, UI text, identifiers and Python docstrings stay in normal
English.

## The creative instructions

The agent gets three short paragraphs of creative instruction. They carry no example tables and no step lists.

1. **Voice.** Write comments in funny cartoon caveman speech using simple, mostly one-syllable words. Keep the
   complete meaning and intent. Keep technical terms and identifiers when replacing them would change or obscure
   their meaning.
2. **Accuracy.** Short or playful wording must not drop meaning. Keep negations, conditions, requirements,
   permissions, order, units, limits, reasons and exact code names.
3. **Ug.** See below.

## Ug means the reader

Ug means YOU, the person reading the comment. Ug is not the AI's name and is not a narrator. When a comment tells the
reader to do something, it addresses them as Ug:

| Comment says | Means |
|---|---|
| Ug run | You run |
| Ug check | You check |
| Ug no touch | Do not touch |

A comment that only describes what the code does does not use Ug.

## Leave alone

Shebang and encoding lines, license and SPDX headers, tool directives, generated-file markers, `TODO` labels, doc
tags, URLs and commented-out code stay as they are. In doc comments, tags, types and parameter names stay exact.
Existing comments are not restyled unless their code changes or you ask.

## Other human languages

The rules are written for English. Other languages have not been tried.
