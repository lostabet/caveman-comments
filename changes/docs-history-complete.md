# Complete the development and QA history

## What
DEVELOPMENT_HISTORY.md now lists all 18 owner roles (adds CFO & Sole Financier, Angel Investor, Legal Affairs Coordinator and AI Systems Architect), describes the three-AI structure (Claude, Antigravity, ChatGPT), and records rubber-stamping, probationary status and remedial QA training. The measured transcript tokens (4,310,261 input + 154,965 output = 4,465,226 uncached, plus 26,504,753 cache reads = 30,969,979 across 231 steps) are attributed to Antigravity, beside the observed Claude readings (44.2M -> 48.6M -> 50.5M) and the unavailable ChatGPT usage, with no combined total. docs/QA_HISTORY.md gains the four SKILL.md contradictions fixed in Phase 5 (old and new text), a section of verbatim comparison pairs, the split between generation and translation testing, and the inherited-inaccuracy check.

## Why
The history had lost four roles and attributed measured tokens to no one. The QA history held only condensed accounts of the fixes and comparisons.

## Verification
Added tests/test_docs_history_complete.py (roles, three AIs, probation, token attribution, QA pairs, four fixes, no private paths, emails or keys). The verify script passes.

## Limitations
Only the comparison pairs stored in this repository are quoted. The original text of all nine rate limiter comments and the 160 translated lines is not stored, so those are not reproduced. The probation details (length, what was reversed) are not recorded.
