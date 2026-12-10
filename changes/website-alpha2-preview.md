# Local preview of the redesigned website

## What
New `docs/PREVIEW.md` explains how to preview the redesigned `site/` locally before deployment. The command is `python3 -m http.server 8000 --bind 127.0.0.1 --directory site`, run from the repository root, and the page opens at <http://127.0.0.1:8000/>. The doc also gives a desktop, mobile and accessibility checklist for evaluating the page by hand. A new test starts that exact command and checks that it serves the page correctly.

## Why
The owner wants to try the alpha-2 redesign in a real browser before it is deployed. The site is four static files with no build step, so Python's built-in `http.server` is enough. It needs only Python 3.9+, which the project already requires, and it adds no new script or dependency to the repository.

Decisions:
- **Loopback only by default.** `--bind 127.0.0.1` keeps the preview off the network. `127.0.0.1` also counts as a secure context, so the Copy buttons can use the Clipboard API during the preview. To test on a real phone, the doc shows how to use `--bind 0.0.0.0` instead and explains what that exposes and why copying falls back to selecting the text in that case.
- **Only `site/` is served.** `--directory site` makes `site/` the server root, so files elsewhere in the repository (such as `install.py` or the skill) cannot be fetched.
- **No deployment.** Nothing touches GitHub Pages, DNS or `site/CNAME`. The doc says that `http.server` is a development server and is not meant for production.
- `docs/ARCHITECTURE.md` and `CONTRIBUTING.md` now link to the preview doc.

## Verification
`verify.sh` passed with 399 tests. The new `tests/test_website_alpha2_preview.py` has 9 tests in two groups.

`DocCase` checks the doc itself:
- The doc's only fenced command is the expected one.
- The URL matches the command's host and port.
- The doc says how to stop the server and what the preview does not do.
- The checklist has Desktop, Mobile, and Accessibility and fallbacks sections.
- `docs/ARCHITECTURE.md` and `CONTRIBUTING.md` link to it.

`ServeCase` runs the documented command for real as a child process. It uses the current Python and port 0, so the OS picks a free port, and it reads the actual port from the server's startup line. It then fetches over loopback, bypassing any proxy, and checks:
- `/` and `/index.html` return `index.html` byte for byte as `text/html`.
- The only same-origin files the page loads are `style.css` and `app.js`. Both come back byte for byte, as `text/css` and a JavaScript type, so the page's `script-src 'self'` / `style-src 'self'` policy lets them run in the preview.
- `/install.py`, `/README.md`, the skill file, and `..` / `%2e%2e` / `..%2f` path tricks all return 404.
- A missing page returns 404.
- The child server is always stopped after the tests.

## Limitations
- No browser was run. Desktop and mobile rendering, animations, the voice switch, tabs, keyboard navigation, copying and the no-JavaScript fallback were **not** visually or interactively verified here. The automated test only proves that the preview server delivers the exact files correctly. Those visual and interactive checks are the manual checklist in `docs/PREVIEW.md`, and they are still for the owner to do.
- The test was run on Linux only. The `py` command for Windows and the WSL localhost forwarding note come from the standard behaviour of those tools and were not tried.
- The real-phone instructions (`--bind 0.0.0.0`) were not tried. Inside WSL a phone usually cannot reach the server without extra Windows port forwarding.
- The server was started only by the test, on a random port. No long-running preview server was left running, because it would stop when this session ended. The owner starts it with the documented command.
