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

- the installer overwriting or deleting files it should not;
- the installer reading or writing outside the folders it is meant to use, or through a link in a project;
- the installer running anything from a file it reads;
- shipped skill or rule text that leads an agent to do something harmful.

How a model behaves when it reads hostile text is mostly outside what this project can control; see
[docs/SAFETY.md](docs/SAFETY.md). A report that the shipped instructions or installer make such a thing worse is
welcome.

## Versions

There are no long-term support branches. Fixes, if made, go to the latest code.
