# Refreshed local preview of the updated website

## What
The website text was updated after the first local preview was written, so the preview was checked again against the
current `site/`. `docs/PREVIEW.md` now has a **Review an updated site** section with exact steps for the owner to
review a changed `site/` (for example on the website pull request) before it is merged or deployed:

1. Check out the branch that holds the change.
2. Stop any preview server left over from an earlier review.
3. From the repository root, run `python3 -m http.server 8000 --bind 127.0.0.1 --directory site`.
4. Open <http://127.0.0.1:8000/> and force a full reload (Ctrl+Shift+R, or Command+Shift+R on macOS) or use a private
   window, so the browser does not reuse an old `style.css` or `app.js`.
5. Confirm that the Version line and the changed text match the branch, then go through the existing checklist.
6. Press Ctrl+C to stop the server.

The section also says that previewing does not merge, deploy to GitHub Pages, or change DNS, and that merging and
deploying are a separate decision for the owner.

The new `tests/test_website_alpha2_preview_refresh.py` checks that the page the preview server delivers renders
cleanly and that the doc still matches the page.

## Why
The owner wants to look at the updated site in a real browser before any website pull request is merged or deployed.
The earlier preview test proved that the server delivers the right files byte for byte. It did not check that those
files work together: whether the page declares its encoding early enough, whether `app.js` finds every element it
hooks into, whether the stylesheet is structurally sound, or whether the checklist numbers still match the page.
When a script hook is missing, `app.js` skips that part without any error and the tabs never appear. That kind of
failure is easy to mistake for a design problem during review.

The refresh steps target problems that come up when reviewing a second time. A server still running from an earlier
review keeps the port busy or serves an old folder. Python's `http.server` sends no caching rules, so a browser can
mix the old `style.css` or `app.js` with the new page.

Decisions:
- The documented command, URL and port stay exactly as before (`127.0.0.1:8000`, `site/` only), so existing
  instructions remain valid. The review steps reuse the single fenced command instead of adding a second one.
- The doc names no pull request number or branch, because those change. It describes how to check out "the branch
  that holds the change".
- Nothing was merged, pushed, deployed, or changed in DNS or `site/CNAME`. No file in `site/` was changed.

## Verification
`verify.sh` passed with 513 tests (501 before this change). The new test file has 12 tests.

`ServedPageCase` starts the documented command for real as a child process (this Python, `-I -u`, port 0 so the OS
picks a free port), fetches `/`, `/style.css` and `/app.js` over loopback with no proxy, stops the server, and
checks that:
- All three files return 200.
- The page is valid UTF-8, is served as `text/html`, and has `<meta charset="utf-8">` within its first 1024 bytes.
  That is the range browsers scan for the charset, and the page contains non-ASCII characters such as curly quotes.
- `style.css` and `app.js` are valid UTF-8, and the braces in `style.css` balance once comments and strings are
  removed.
- The served page parses into a strictly nested tree.
- Every element `app.js` hooks into is present: `#main`, `#live-status`, `#motion-off`, `#explorer`,
  `#explorer-head`, one `.explorer-tabs` and one `.explorer-mode` (with `both`, `plain` and `cave` buttons) inside
  the explorer, one `.agent-tabs`, and one `nav.agent-links`. Every `pre[data-copy]` has a label and exactly one
  `<code>`.
- Every sample has exactly one non-empty `h4` and every agent card exactly one non-empty `h3`, which `app.js` uses as
  tab names.
- The side rail links match the `main > section` parts one for one and in order, so the 01 to 10 numbering lines up.
- Every agent link points to an element inside an agent card, and there is one link per card.

`ChecklistCase` checks that the numbers in the manual checklist match the current page: 10 rail entries ("01 to
10"), eight samples, and eight agent cards.

`ReviewStepsCase` checks that the new section sits between "Start the preview" and "What to check", that it covers
each step above (including the hard-reload keys, the private window and the no-merge, no-deploy, no-DNS statement),
and that the doc still has exactly one fenced command.

## Limitations
- No browser was run. Visual rendering on desktop and mobile, animations, the voice switch, tabs, keyboard
  navigation, copying and the no-JavaScript fallback were **not** verified here. They remain on the manual
  checklist in `docs/PREVIEW.md` for the owner.
- No long-running preview server was left running for the owner. This session could only run git and the test
  suite, and a server would stop when the session ended anyway. The server ran only inside the test, on a random
  port. The owner starts it with the documented command.
- The pull request's branch was not checked out or previewed. The test ran against this branch's `site/`, which this
  change left untouched. If the pull request changes `site/` further, run the review steps on its branch.
- The hard-reload keys and the browser caching explanation describe standard browser behaviour and were not tried in
  a browser. The tests ran on Linux only.
- Observation, not changed: the page's Version line still says `0.1.0-alpha.1`, while the target release is
  `0.1.0-alpha.2`. Whether to change it before release is the owner's call.
