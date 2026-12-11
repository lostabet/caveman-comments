## Summary

The website in `site/` and its custom domain `caveman-comments.lostabet.dev` are not verified live. `site/CNAME` names the
domain, but the DNS records and the GitHub Pages custom-domain setting are outside this repository. No check of the live
site is recorded.

## What is in the repository

- `site/index.html`, `site/style.css` and `site/CNAME` (one line: `caveman-comments.lostabet.dev`).
- `docs/ARCHITECTURE.md`: "The DNS records and the Pages settings are managed outside this repository."
- `changes/docs-standard-distribution.md`, Limitations: `site/CNAME` is in the repository only, and the DNS records
  and the GitHub Pages custom-domain setting were not changed.
- `CONTRIBUTING.md`: `site/CNAME` must not be changed by contributors. DNS and the Pages domain setting belong to the
  owner.

## Steps to reproduce

1. Open `https://caveman-comments.lostabet.dev/` in a browser.
2. Check the repository's Pages settings (`gh api repos/lostabet/caveman-comments/pages`).
3. Look up the DNS record (`dig caveman-comments.lostabet.dev CNAME`).

## Expected

- The domain resolves to GitHub Pages, serves `site/index.html` over HTTPS with a valid certificate, and the page
  matches the `main` branch.
- The Pages source is set to publish `site/`.
- Links on the page land (the offline tests check only local links).

## Acceptance criteria

- The owner sets up DNS and the Pages custom domain. This is an owner action. Nobody else should change `site/CNAME`.
- A recorded check of the live URL (HTTP status, certificate and page content), stored under `docs/qa/`.
- `docs/ARCHITECTURE.md` and `docs/COMPATIBILITY.md` say whether the site is live, and from which date.

## Limits of this report

Nothing about the live site, DNS or Pages settings is claimed here: none of it has been checked.
