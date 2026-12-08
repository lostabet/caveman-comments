# Website

## What
A GitHub Pages site in `site/` explains the benefits, usage and install steps for each agent, with a Plain English / Caveman switch.

Two files, `index.html` and `style.css`: no build step, no JavaScript and no external requests. The switch is a pair of
radio buttons read by a CSS `:has()` rule. Where `:has()` is missing, the switch is hidden and both voices are shown.

## Why
People deciding whether to use the skill need a page that is quicker to read than the repository docs.

## Verification
`tests/test_website.py`:
- The page loads only its own style sheet, has no script, and sets a content security policy that blocks the rest.
- Every plain paragraph in a pair has a caveman one, and the caveman ones pass the `strict` word check.
- Static accessibility checks: language, landmarks, skip link, heading order, link targets, labelled radio buttons,
  table headers, and colour contrast of the light and dark palettes.
- Each agent's shown install and uninstall commands run in a temporary home folder, and the listed paths appear.
- The example, config blocks, `status`, `check` and `restore` commands run against the real tool, and the variant
  table matches the README.

## Limitations
- The page has not been viewed in a browser or tried with a screen reader. Layout, the switch and keyboard use are
  untested there; the checks above read the source only.
- The site has not been published, and the existing Pages workflow has not been run.
- No repository address is recorded in the project, so the page does not link to the code or docs.
- The chosen voice is not remembered between visits.
- The page repeats facts from the README and docs. The tests catch only some kinds of drift.
