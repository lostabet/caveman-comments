// SPDX-License-Identifier: MIT
/*
 * app.js: small helper for index.html. Makes page nicer, never makes it work.
 *
 * Page must read whole with this file gone: all words, samples, install lines and links are in the HTML.
 * This file only adds, on top:
 *   1. Motion knob sync: html gets data-motion="on" or "paused", and the box is ticked at load when the
 *      computer asks for less motion.
 *   2. Slide-in: each main section fades up the first time it comes on screen.
 *   3. "You are here" mark: the side list link for the part on screen gets aria-current.
 *   4. Two tab sets: the scope explorer samples, and the eight agent install cards. Arrow keys, Home and End
 *      move between tabs, like the WAI-ARIA tabs pattern.
 *   5. Copy knob on each code box marked data-copy.
 *
 * Needs: a browser from the last few years (const, arrow functions, closest, IntersectionObserver).
 * Each part checks what it needs and quietly skips itself when that is missing, so an old browser gets the
 * plain page, not a broken one.
 *
 * Safe by build:
 *   - Loaded by <script src="app.js" defer> under the page law (CSP) script-src 'self'. No inline script, no eval.
 *   - No network at all: no request of any kind leaves the page. Nothing stored: no cookie, no browser storage.
 *     test_website.py hunts for the names of those browser calls in this file, so keep them out, even in notes.
 *   - New things are made with createElement and textContent only, never by gluing HTML strings.
 *
 * Tied to style.css by data-* and aria-* marks (it reads them to paint state) and to index.html by ids and
 * classes. Ug rename an id or class in the HTML? Rename it here too, or that part just stops showing up.
 */
(function () {
  "use strict";

  const root = document.documentElement;

  // Less-motion wish from the computer. Can be null in very old browsers, so each use checks first.
  const lessMotion = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : null;

  // Hidden talk box in index.html (role=status). Screen readers say what is put here, sighted folk see nothing.
  const status = document.getElementById("live-status");

  /*
   * Tell screen reader users a short news line, like "Copied".
   * Box is emptied first, then filled after 50 ms: some screen readers stay quiet if the same words come twice,
   * and the empty step makes them speak again. text: plain English line the user hears.
   */
  function announce(text) {
    if (!status) {
      return;
    }
    status.textContent = "";
    window.setTimeout(function () {
      status.textContent = text;
    }, 50);
  }

  /*
   * Part 1. Motion knob (#motion-off check box).
   * Ticked = motion off. At load the box copies the computer less-motion wish, then the user is boss.
   * data-motion on html is what style.css reads; "on" also beats the computer wish in the sheet, so a user
   * who unticks the box gets motion back. Gives back nothing. No box in page? Skip.
   */
  function setUpMotion() {
    const box = document.getElementById("motion-off");
    if (!box) {
      return;
    }
    if (lessMotion && lessMotion.matches) {
      box.checked = true;
    }
    const sync = function () {
      root.setAttribute("data-motion", box.checked ? "paused" : "on");
    };
    box.addEventListener("change", sync);
    sync();
  }

  /*
   * Part 2. Slide-in for each main section.
   * data-reveal on html turns the faded start look on (style.css). Each section gets data-seen once at least
   * a sliver of it is on screen, then is never watched again, so it never fades back out.
   * Bottom margin -8% means a section starts to rise a bit after its top edge comes up, not right at the edge.
   * No IntersectionObserver? data-reveal is never set, so nothing is ever faded. Nothing hides for good.
   */
  function setUpReveal() {
    if (!("IntersectionObserver" in window)) {
      return;
    }
    const sections = document.querySelectorAll("main > section");
    const watcher = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.setAttribute("data-seen", "");
          watcher.unobserve(entry.target);
        }
      });
    }, { rootMargin: "0px 0px -8% 0px" });
    sections.forEach(function (section) {
      watcher.observe(section);
    });
    root.setAttribute("data-reveal", "");
  }

  /*
   * Part 3. "You are here" mark in the side list.
   * Watches a thin band from 35% to 40% of screen height. The section crossing that band is the one being read,
   * and its rail link gets aria-current="location" (style.css paints it, screen readers say "current location").
   * Rail link href "#what" matches section aria-labelledby "what", because the id sits on the section h2.
   */
  function setUpRail() {
    if (!("IntersectionObserver" in window)) {
      return;
    }
    const links = Array.from(document.querySelectorAll(".rail a[href^='#']"));
    const linkFor = new Map(links.map(function (link) {
      return [link.getAttribute("href").slice(1), link];
    }));
    const watcher = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        const link = linkFor.get(entry.target.getAttribute("aria-labelledby"));
        if (!entry.isIntersecting || !link) {
          return;
        }
        links.forEach(function (other) {
          other.removeAttribute("aria-current");
        });
        link.setAttribute("aria-current", "location");
      });
    }, { rootMargin: "-35% 0px -60% 0px" });
    document.querySelectorAll("main > section[aria-labelledby]").forEach(function (section) {
      watcher.observe(section);
    });
  }

  /*
   * Build one tab set, WAI-ARIA style, and give back a small handle.
   *
   * list:    empty element with role=tablist that waits, hidden, in index.html. It is shown here.
   * panels:  array of elements, each with an id. Each becomes one tab panel; only one shows at a time.
   * nameOf:  function(panel) -> short text for that panel's tab button.
   *
   * Gives back { pick(index, moveFocus), panels }. pick shows panel at index, hides the rest, and sets
   * aria-selected and the roving tabindex (only the picked tab is in the Tab key order).
   * Keys on a tab: Left/Right go to the side tab (wraps round at the ends), Home and End go to first and last.
   * Picking with keys picks at once (automatic mode), fine here since panels are already in the page.
   */
  function makeTabs(list, panels, nameOf) {
    const tabs = panels.map(function (panel) {
      const tab = document.createElement("button");
      tab.type = "button";
      tab.id = panel.id + "-tab";
      tab.setAttribute("role", "tab");
      tab.setAttribute("aria-controls", panel.id);
      tab.textContent = nameOf(panel);
      panel.setAttribute("role", "tabpanel");
      panel.setAttribute("aria-labelledby", tab.id);
      list.appendChild(tab);
      return tab;
    });

    // Show panel at index, hide the rest. moveFocus true (key use) also puts focus on the new tab.
    function pick(index, moveFocus) {
      tabs.forEach(function (tab, at) {
        const on = at === index;
        tab.setAttribute("aria-selected", on ? "true" : "false");
        tab.tabIndex = on ? 0 : -1;
        panels[at].hidden = !on;
      });
      if (moveFocus) {
        tabs[index].focus();
      }
    }

    list.addEventListener("click", function (event) {
      const tab = event.target.closest("[role='tab']");
      if (tab) {
        pick(tabs.indexOf(tab), false);
      }
    });

    list.addEventListener("keydown", function (event) {
      const at = tabs.indexOf(document.activeElement);
      if (at < 0) {
        return;
      }
      const last = tabs.length - 1;
      const goTo = {
        ArrowRight: at === last ? 0 : at + 1,
        ArrowLeft: at === 0 ? last : at - 1,
        Home: 0,
        End: last
      }[event.key];
      if (goTo === undefined) {
        return;
      }
      event.preventDefault();
      pick(goTo, true);
    });

    list.hidden = false;
    pick(0, false);
    return { pick: pick, panels: panels };
  }

  /*
   * Part 4a. Scope explorer: one tab per sample (article.specimen), plus the "Show" knob
   * (Both / Plain English / Caveman). Knob sets data-mode on the explorer box; style.css hides one voice by it.
   * aria-pressed on the three knob buttons says which one is on. No explorer in page? Skip.
   */
  function setUpExplorer() {
    const explorer = document.getElementById("explorer");
    if (!explorer) {
      return;
    }
    const list = explorer.querySelector(".explorer-tabs");
    const panels = Array.from(explorer.querySelectorAll(".specimen"));
    if (!list || panels.length === 0) {
      return;
    }
    makeTabs(list, panels, function (panel) {
      return panel.querySelector("h4").textContent;
    });

    const modeBox = explorer.querySelector(".explorer-mode");
    const buttons = Array.from(modeBox ? modeBox.querySelectorAll("[data-mode-pick]") : []);
    buttons.forEach(function (button) {
      button.addEventListener("click", function () {
        explorer.setAttribute("data-mode", button.getAttribute("data-mode-pick"));
        buttons.forEach(function (other) {
          other.setAttribute("aria-pressed", other === button ? "true" : "false");
        });
      });
    });
    explorer.setAttribute("data-mode", "both");
    if (modeBox) {
      modeBox.hidden = false;
    }
  }

  /*
   * Part 4b. Agent switcher: one tab per install card (article.agent), named by the card h3.
   * The plain link list (nav.agent-links) is hidden, since tabs now do its job.
   *
   * Jump links still work: when the page address ends in an id that sits inside a card (like #cursor),
   * that card's tab is picked and the head is scrolled into view. This runs at load and on every hashchange.
   * Without that, a jump link to a hidden card would go nowhere.
   */
  function setUpAgents() {
    const list = document.querySelector(".agent-tabs");
    const panels = Array.from(document.querySelectorAll("article.agent"));
    if (!list || panels.length === 0) {
      return;
    }
    const tabs = makeTabs(list, panels, function (panel) {
      return panel.querySelector("h3").textContent;
    });
    const links = document.querySelector(".agent-links");
    if (links) {
      links.hidden = true;
    }

    const openFromAddress = function () {
      const id = decodeURIComponent(window.location.hash.slice(1));
      const target = id ? document.getElementById(id) : null;
      const panel = target ? target.closest("article.agent") : null;
      if (!panel) {
        return;
      }
      tabs.pick(tabs.panels.indexOf(panel), false);
      target.scrollIntoView();
    };
    window.addEventListener("hashchange", openFromAddress);
    openFromAddress();
  }

  /*
   * Select all text in one element, so the user can press Ctrl+C (Command+C on a Mac) by hand.
   * Used when the browser says no to the clipboard (page not on https, or permission said no).
   */
  function selectAllIn(element) {
    const range = document.createRange();
    range.selectNodeContents(element);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
  }

  /*
   * Part 5. Copy knobs.
   * Each <pre data-copy="what it is"> gets wrapped in a div[data-copy-wrap] with a "Copy" button inside.
   * The data-copy words go in the button label, so screen readers hear "Copy the npx install command",
   * not eight times just "Copy".
   * Click: copy the code text with the async Clipboard API. Works only in a secure context (https or localhost).
   *   - Worked: button says "Copied" for 2 s, and the status box says so out loud.
   *   - Failed or no API: select the text instead and tell the user to press the copy keys. No old
   *     execCommand("copy") path: it is deprecated, and selecting is enough.
   */
  function setUpCopy() {
    document.querySelectorAll("pre[data-copy]").forEach(function (pre) {
      const wrap = document.createElement("div");
      wrap.setAttribute("data-copy-wrap", "");
      pre.parentNode.insertBefore(wrap, pre);
      wrap.appendChild(pre);

      const button = document.createElement("button");
      button.type = "button";
      button.setAttribute("data-copy-button", "");
      button.setAttribute("aria-label", "Copy " + pre.getAttribute("data-copy"));
      button.textContent = "Copy";
      wrap.appendChild(button);

      let resetTimer = 0;
      const show = function (label) {
        button.textContent = label;
        window.clearTimeout(resetTimer);
        resetTimer = window.setTimeout(function () {
          button.textContent = "Copy";
        }, 2000);
      };
      const fallBack = function () {
        selectAllIn(pre);
        show("Press Ctrl+C");
        announce("Copying was blocked by the browser. The text is selected: press Ctrl+C, or Command+C on a Mac.");
      };

      button.addEventListener("click", function () {
        const text = pre.textContent;
        if (!navigator.clipboard || !window.isSecureContext) {
          fallBack();
          return;
        }
        navigator.clipboard.writeText(text).then(function () {
          show("Copied");
          announce("Copied to the clipboard.");
        }, fallBack);
      });
    });
  }

  // Run each part on its own: if one throws in some odd browser, the parts after it still run.
  [setUpMotion, setUpReveal, setUpRail, setUpExplorer, setUpAgents, setUpCopy].forEach(function (part) {
    try {
      part();
    } catch (error) {
      // Page still reads fine without this part, so tell the dev console and go on.
      window.console.error(error);
    }
  });
}());
