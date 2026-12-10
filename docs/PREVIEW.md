# Previewing the website locally

The website is the static page in `site/` (`index.html`, `style.css`, `app.js`, `CNAME`). It needs no build step, so
any static file server can show it. This page gives one way that needs only Python 3.9 or newer, which the project
already requires. Nothing here deploys the site, touches GitHub Pages, or changes DNS.

## Start the preview

From the repository root:

```
python3 -m http.server 8000 --bind 127.0.0.1 --directory site
```

On Windows without WSL, use `py` in place of `python3`.

Then open:

**<http://127.0.0.1:8000/>**

The terminal prints `Serving HTTP on 127.0.0.1 port 8000 (http://127.0.0.1:8000/) ...` and then one line per
request. Press Ctrl+C in that terminal to stop the server.

- **Port in use?** Python stops with `OSError: [Errno 98] Address already in use` (or a similar message). Pick another
  port, for example `8080`, in the command and in the URL.
- **WSL.** A server started inside WSL on `127.0.0.1` can normally be opened from a Windows browser at the same URL,
  because WSL forwards localhost by default.
- **Only `site/` is served.** `--directory site` makes `site/` the root, so the rest of the repository is not
  reachable through the server. `--bind 127.0.0.1` keeps the server off the network: only this computer can open it.
- **Not for production.** Python's `http.server` is a simple development server. The real site is served by GitHub
  Pages from `site/`, and `site/CNAME` (`caveman-comments.lostabet.dev`) must not change.

## Review an updated site

Use these steps when `site/` has changed, for example on a website pull request, and you want to see the new
version before it is merged or deployed.

1. **Check out the branch** that holds the change, in your local clone (for example `git fetch origin` and then
   `git switch <branch>`, or `gh pr checkout <number>` with the GitHub CLI). The preview shows whatever `site/`
   holds in the folder the server is started from, so the wrong branch or the wrong clone shows the wrong page.
2. **Stop any preview server** still running from an earlier review: press Ctrl+C in its terminal. If an old server
   still holds port 8000, the new one fails with `Address already in use`; if you started the new one on another
   port instead, the old URL still shows the old files.
3. From the repository root of that checkout, run the command under [Start the preview](#start-the-preview).
4. Open <http://127.0.0.1:8000/> and force a full reload: Ctrl+Shift+R (Command+Shift+R on macOS), or open the URL
   in a new private window. Python's server sends no caching rules, so a browser that saw the page before may reuse
   its old copy of `style.css` or `app.js` and show a mix of old and new.
5. Confirm you are looking at the new version: the **Version** line in the top band and the changed text should
   match the branch. Then go through [What to check](#what-to-check).
6. Press Ctrl+C in the terminal when you are done.

Previewing does not merge the pull request, deploy to GitHub Pages, or change DNS. Merging and deploying are a
separate decision for the repository owner, made after this review.

## What to check

The automated test `tests/test_website_alpha2_preview.py` runs the exact command above (on a free port) and checks
that the server answers, that every file the page loads comes back unchanged with the right content type, and that
nothing outside `site/` is served. It does not open a browser. The points below need a person and a real browser.

### Desktop

At a window wider than about 960 px (60rem):

1. The dark hero band shows drifting rock-layer stripes, and the numbered side rail (01 to 10) stays at the left
   while you scroll. The rail marks the section you are reading.
2. Every rail link jumps to its section.
3. The **Plain English / Caveman** voice switch changes the text in every section.
4. The **scope explorer** has a tab for each of the eight samples, and the **Show** buttons switch between both
   voices, Plain English only and Caveman only. Each sample's verdict matches the three scope cards above it.
5. The **agent install switcher** has a tab per agent. With a tab focused, the Left and Right arrow keys, Home and End
   move between tabs. The agent links under the tabs open the right card.
6. Each command block has a **Copy** button. On `127.0.0.1` the browser treats the page as a secure context, so the
   command goes to the clipboard and the button says it was copied.
7. **Pause motion** stops every animation, and unticking it starts them again.
8. Switch the system or browser to dark mode: the night palette is used and all text stays readable.

### Mobile

Use the browser's device mode (for example, the device toolbar in Chrome or Edge developer tools, or Responsive
Design Mode in Firefox and Safari) at a phone width such as 375 px:

1. The side rail becomes a strip across the top that scrolls sideways.
2. No section is wider than the screen, and there is no sideways scrolling of the page itself.
3. Tabs, the voice switch, Show buttons and Copy buttons can all be tapped.

To try a real phone on the same network, start the server with `--bind 0.0.0.0` instead and open
`http://<computer's LAN address>:8000/` on the phone. This makes the preview reachable by every device on that
network, so stop it when you are done. Inside WSL the phone usually cannot reach the server without extra port
forwarding on Windows. Over a plain `http://` LAN address the page is not a secure context, so the Copy button selects
the command and asks you to press Ctrl+C or Command+C instead of copying it.

### Accessibility and fallbacks

1. Turn on the system's reduced-motion setting and reload: the page starts with motion paused.
2. Navigate the whole page with the keyboard only (Tab, Shift+Tab, Enter, arrow keys): focus is always visible.
3. Turn JavaScript off and reload: every word, sample and command is still on the page, all eight samples and agent
   cards are shown in full, and the voice switch and Pause motion still work (they need CSS `:has()`).
4. Print preview shows every section and every agent card.

## Reporting what you find

Website problems use the "Documentation problem" issue form; see [CONTRIBUTING.md](../CONTRIBUTING.md). Note the
browser, its version, the operating system and the window width.
