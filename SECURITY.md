# Security

## Reporting a vulnerability

Use GitHub private vulnerability reporting: open the repository's **Security** tab and choose **Report a
vulnerability**. Do not describe the problem in a public issue, pull request or discussion. No email address is
offered for reports.

If that button is not there, open a public issue that asks for a private channel and says nothing about the problem
itself.

Include what you did, what happened, the version or commit, your operating system and Python version, and a small
made-up example. Do not send secrets or private code.

There is no promise of a response time, a fix or a schedule, and there is no bug bounty.

## What counts

For example:

- code outside a comment changed, or code treated as a comment;
- reading or writing outside the project root, or through a link;
- running anything from a scanned file or from comment text;
- the installer overwriting or deleting files it should not;
- preservation records or hook state used to change anything other than comment text.

How a model behaves when it reads hostile text is mostly outside what this project can control; see
[docs/SAFETY.md](docs/SAFETY.md). A report that the shipped instructions or tools make such a thing worse is welcome.

## Versions

There are no long-term support branches. Fixes, if made, go to the latest code.
