# Redesigned website with scope explorer and agent install switcher

## What
The website under `site/` has a new, original editorial-technical design: a dark hero band with slowly drifting rock-layer stripes, a bone-and-ochre palette for light screens and a night palette for dark screens, serif headings over a system sans body, a numbered side rail (01 to 10) that follows the reader, and a responsive layout that turns the rail into a sideways-scrolling strip on small screens. A new `site/app.js` adds a scope explorer (eight samples, each shown in Plain English and Caveman with a verdict: caveman voice, normal English, or left exactly as it is), an agent install switcher with keyboard-navigable tabs, copy buttons on every command, and scroll reveals. A new Releases section links the GitHub releases page and the changelog.

## Why
The previous page was a correct but plain single column. The project needed a more professionally crafted site that still meets the same honesty, privacy and accessibility bar, and that shows the skill's scope directly instead of only describing it. An external site was used only as a general quality benchmark; no layout, text, palette or artwork was copied from it.

Design and behaviour decisions:
- **Content stays complete without JavaScript.** Every word, example, command and table is in `index.html`. Without the script, all eight explorer samples and all eight agent cards are shown in full, and the Plain English / Caveman voice switch and the "Pause motion" toggle still work through CSS `:has()`. The only elements that start hidden are the three script-only controls (the two empty tab lists and the explorer's "Show" buttons).
- **Strict content security policy.** The policy now reads `default-src 'none'; script-src 'self'; style-src 'self'; img-src data:; base-uri 'none'; form-action 'none'`. There is one deferred same-origin script, no inline script, no event-handler attributes, and nothing from other sites. The script makes no network requests, uses no cookies or browser storage, and creates elements only with `createElement` and `textContent`.
- **Accessible motion.** There are four looping or one-shot animations (stripe drift, mark glow, caret blink, the caveman line carved in once) plus section reveals and small transitions. All of them stop when "Pause motion" is ticked or the system asks for reduced motion. The script ticks the box at load when reduced motion is requested, and an explicit untick turns motion back on. Stopping removes animations instead of pausing them, so the carved-in line can never stay hidden. Reveals only fade content when the script has confirmed `IntersectionObserver` support, and printing shows every section and every tab panel.
- **Genuine examples.** The caveman side of the first five explorer samples, and the hero card's caveman line, are copied from the skill's own style guide (`skills/caveman-comments/references/style.md`). The page says that the Plain English versions and the last three samples were written by hand. The `Styles.html` and `retry_cache.py` examples, the compatibility matrix, the install commands and the paths are unchanged and still match the README, `docs/COMPATIBILITY.md` and `install.py`.
- **Stale claims removed.** Two sentences said that `npx skills add` and the Claude Code plugin had not yet been tried live. They contradicted the page's own early-alpha section and the recorded live tests, so they were removed.
- **Releases.** The page names `0.1.0-alpha.1` as the latest version (taken from the skill's front matter) and says that `0.1.0-alpha.2` is in progress and not released yet.

## Verification
`verify.sh` passed with 291 tests.

- `tests/test_website.py` now expects the four files `CNAME`, `app.js`, `index.html` and `style.css`, an SPDX line in `app.js`, the exact new policy (with no `unsafe`, no host, no wildcard and nothing after `'self'` in `script-src`), and exactly one `<script src="app.js" defer>` with an empty body. A new check fails if `app.js` contains any network, storage or HTML-string API name. All earlier checks still run unchanged: tags nest, ids are unique, in-page jumps land, links to repository files exist, there are no dead CSS class rules, every plain paragraph has a caveman twin, and text contrast is at least 4.5:1 in both color schemes. The only new allowed outside link is the repository's releases page.
- `tests/test_website_alpha.py` now also checks `app.js` for private data and for the old engine's vocabulary.
- The new `tests/test_website_alpha2_redesign.py` (37 tests) checks the following:
  - The rail is the first navigation, links to every main section in order, and its numbers come from CSS counters.
  - The motion toggle, the reduced-motion and paused rules, and every keyframe are defined and used.
  - Only keyframes and the script-gated reveal rule can set opacity to 0.
  - No-JS fallback: only the script-only controls start hidden, tab lists start empty, and all cards and samples show.
  - Every id and class the script looks up exists in the page.
  - Every command block has a copy label.
  - Explorer samples have two voices and a verdict that matches the scope card headings. Lines marked as from the style guide really appear in `references/style.md`, and Ug appears only in the sample that instructs the reader.
  - The agent tabs, links and cards line up.
  - The release version matches the skill's front matter.
  - There are no percentages, benchmark claims or invented `npx`, `/plugin` or `git` commands.
  - The page states what the script does.
  - `app.js` has notes above every named function and balanced brackets.
  - Hero and status colors have at least 4.5:1 contrast.
  - Responsive breakpoints exist.

## Limitations
- The page was not opened in a real browser, and no screenshot or device test was made. Layout, animation, tab behaviour, keyboard navigation, clipboard copying and screen-reader output are checked only as markup, style rules and script text. `app.js` was not run: there is no JavaScript engine in the offline test environment, so only its text, structure and bracket balance are tested.
- The voice switch and the no-script motion toggle need CSS `:has()`. Browsers without it show both voices and hide both toggles. Reduced motion is still honoured through the media query.
- Copying uses the asynchronous Clipboard API, which needs a secure context (HTTPS or localhost). Elsewhere the button selects the text and asks the visitor to press Ctrl+C or Command+C.
- Fonts come from the visitor's system (no web fonts, so nothing is fetched). Headings fall back to Georgia or another serif where Iowan Old Style and Palatino are missing, so typography varies by platform.
- Links to files on the `main` branch and to the releases page were checked against this working copy, not fetched.
