# Docs describe the skill, context hooks, plugin and installer; history records the alpha.2 direction

## What
The README, `docs/ARCHITECTURE.md`, `docs/PRIVACY.md` and `docs/COMPATIBILITY.md` no longer call the product "two text files" or say nothing runs: they describe the canonical skill, the optional Option 1 context-injection hooks (`SessionStart`, `SubagentStart`, `UserPromptSubmit`), the `.claude-plugin/` manifests and `install.py`, with `PostToolUse`/`Stop` checking hooks recorded as deferred. `DEVELOPMENT_HISTORY.md` and `docs/QA_HISTORY.md` record the `0.1.0-alpha.2` direction, the Phase 14 retest findings, and the end of the project's work with ChatGPT, while keeping all earlier history and roles 34 to 37.

- `README.md`: new "What the product is" list in Purpose and maturity; an "Optional context hooks" paragraph under Install; the Privacy row covers the hooks; the stale priority-order sentence now says the skill ranks neither requirement above the other.
- `docs/ARCHITECTURE.md`: four-part product statement; a new "Context hooks" section (events, one source of rules, never blocks, delivery, deferred checkers, status); plugin and history notes updated.
- `docs/PRIVACY.md`: what the hook script reads, prints and does not do; new rows for the hook script, `settings.json` entries and the plugin cache; a "public record" section on redacted evidence and the paths that stay in commit `9689938`.
- `docs/COMPATIBILITY.md`: new "Optional context injection" section with per-host status (Expected for Claude Code, Untested for Codex). It keeps the existing rule that this page does not use the word "hook".
- `DEVELOPMENT_HISTORY.md`: new "The `0.1.0-alpha.2` direction" section; new "Alpha 2: what Nate decided" list (mandatory documentation correction, five-year-old comprehension standard, Option 1 approval, creative voice clarifications), with no new titles (still 37); new "No longer working with ChatGPT" section; a link to the historical `0.1.0-alpha.1` release notes. The 14 contributions, the 8 lessons, all 37 roles and every earlier section are unchanged.
- `docs/QA_HISTORY.md`: new "Retest findings in detail" (Codex avoids `Ug`, `backup_rotate.py` deletes future-dated backups implicitly, the "mean squat" slang), a note that the owner approved Option 1 after the retest, and "Privacy of the published evidence".

## Why
After `0.1.0-alpha.1` the product gained context-injection hooks approved by the owner, and the skill gained the mandatory-documentation, equal-voice and five-year-old rules. The README, architecture, privacy and compatibility pages still described a two-file product with no hooks, and the history did not yet record the owner's alpha.2 corrections, the retest findings in detail, or why ChatGPT was removed from the project.

## Verification
- `verify.sh` ends with `VERIFY PASSED`.
- New `tests/test_docs_history_and_privacy_continuity.py` checks: the stale "two text files" lines are gone; README and ARCHITECTURE name the skill folder, `hooks/hooks.json`, `.claude-plugin/`, `install.py`, Option 1, the three events and the deferred `PostToolUse`/`Stop`; PRIVACY covers the hook script, its inputs and commit `9689938`; COMPATIBILITY lists the injection status with no "Verified" row and still without the word "hook"; the history still has exactly 37 role rows, the four alpha.2 decisions, the direction section and every ChatGPT reason; the alpha.1 release notes and Phases 10, 13 and 14 are kept; the three retest findings are named and each quote on the page appears in the stored session files; every tracked file is free of home-folder paths, token and private-key shapes, and agent login file names; and this record has its four parts.
- All existing tests pass unchanged, including the role, lesson, contribution, leak and token-figure checks on the history pages.

## Limitations
- No live session has run with the context hooks or against the `SKILL.md` text changed after Phase 14, and the docs say so. The `0.1.0-alpha.2` candidate result stays FAIL.
- The tracked-file scan covers the current files only. Commit `9689938` still holds local session paths in the repository history, which was deliberately not rewritten.
- The scan uses `git ls-files` when git works. Where it does not (as in the sandboxed test run), it walks the folder and skips top-level hidden entries other than `.github`, `.claude-plugin`, `.gitattributes` and `.gitignore`, because those hold local, untracked state; a new tracked top-level dot file would need adding to that list.
- The secret scan looks for common shapes (home paths, OpenAI, GitHub and AWS key formats, private-key blocks, known login file names). It cannot prove that no other kind of secret is present.
- The ChatGPT section records the owner's reasons as stated; no dates or transcripts of those exchanges are kept in this repository.
