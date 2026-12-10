<!-- generated from the records in changes/: do not edit -->
# Feature inventory

Implemented means merged with passing offline unit tests.

| Feature | Area | Status | Description | Record |
|---|---|---|---|---|
| `skill-minimal` | feature | implemented | Replace SKILL.md and references/ with the minimal experimental skill; archive v1 Python engine off main | [change](../changes/skill-minimal.md) |
| `installer-simple` | feature | implemented | Simplify install.py for automatic activation on install, cross-agent support, and reversible uninstall | [change](../changes/installer-simple.md) |
| `live-agent-acceptance` | test | implemented | Verify clean-env live-agent acceptance (install -> ordinary prompt -> caveman comments + normal chat) | [change](../changes/live-agent-acceptance.md) |
| `docs-alpha` | docs | implemented | Update README.md, docs/, and licensing notices for simplified v0.1.0-alpha.1 product | [change](../changes/docs-alpha.md) |
| `dev-history` | docs | implemented | Create DEVELOPMENT_HISTORY.md documenting the v1 engine, lessons learned, and transition to minimal skill | [change](../changes/dev-history.md) |
| `website-alpha` | feature | implemented | Update site/ GitHub Pages landing page for simplified v0.1.0-alpha.1 product | [change](../changes/website-alpha.md) |
| `skill-clarity-recalibration` | feature | implemented | Recalibrate SKILL.md and references/style.md: simplify language without changing the message | [change](../changes/skill-clarity-recalibration.md) |
| `live-agent-recalibration-check` | test | implemented | Re-verify clean-env live-agent comments against the recalibrated clarity-first standard | [change](../changes/live-agent-recalibration-check.md) |
| `qa-history` | docs | implemented | Publish public-safe QA and testing history in docs/QA_HISTORY.md | [change](../changes/qa-history.md) |
| `token-history-update` | docs | implemented | Update DEVELOPMENT_HISTORY.md and docs/QA_HISTORY.md with QA recalibration, redacted cost note, and AI Training and Development Manager role | [change](../changes/token-history-update.md) |
| `skill-preservation-polish` | feature | implemented | Strengthen SKILL.md and style.md so comments never drop why-explanations, caveats, or purpose for brevity | [change](../changes/skill-preservation-polish.md) |
| `skill-example-fixes` | feature | implemented | Fix contradictory instructions and examples in SKILL.md without adding extra rules | [change](../changes/skill-example-fixes.md) |
| `qa-methodology-and-controlled-test` | test | implemented | Run and document both automatic generation and controlled translation QA tests | [change](../changes/qa-methodology-and-controlled-test.md) |
| `docs-history-complete` | docs | implemented | Complete DEVELOPMENT_HISTORY.md (18 roles, 3-AI structure, editorial cost note) and full verbatim docs/QA_HISTORY.md | [change](../changes/docs-history-complete.md) |
| `skill-voice-corrections` | feature | implemented | Replace SKILL.md instructions #2, #3, #5 and add Examples A-D; remove mechanical grammar stripping from style.md | [change](../changes/skill-voice-corrections.md) |
| `qa-history-complete-table` | docs | implemented | Repair malformed table in docs/QA_HISTORY.md and add complete a0b21c2 verbatim comparisons and lesson | [change](../changes/qa-history-complete-table.md) |
| `voice-reverify-live` | test | implemented | Repeat automatic-generation and controlled-translation tests after voice fixes and preserve complete outputs | [change](../changes/voice-reverify-live.md) |
| `skill-creative-reset` | skill | implemented | Replace SKILL.md and references/style.md creative instructions with the approved 3-paragraph set and remove all superseded constraints and examples | [change](../changes/skill-creative-reset.md) |
| `docs-ug-convention` | docs | implemented | Document the Creative Director-approved Ug reader convention in user-facing docs and align docs/LANGUAGE.md with the reset creative instructions | [change](../changes/docs-ug-convention.md) |
| `docs-diagnostic-history` | docs | implemented | Record diagnostic fault-isolation findings from Tests 1-11, Option F selection, and Ug convention in QA_HISTORY.md and DEVELOPMENT_HISTORY.md |  |
| `unfamiliar-live-acceptance` | test | implemented | Test installed skill in a fresh Claude session on unfamiliar programming tasks without mentioning caveman comments or Ug |  |
| `docs-roles-and-attribution` | docs | implemented | Update DEVELOPMENT_HISTORY.md and historical records with all 28 owner roles, Nate's explicit contributions, and accurate team separation of responsibilities | [change](../changes/docs-roles-and-attribution.md) |
| `skill-documentation-first` | skill | implemented | Add documentation-first engineering standard, coverage expectations, priority order, and purpose-based scope (including docstrings and doc-comment prose) to skill and activation rule |  |
| `docs-documentation-first` | docs | implemented | Align README.md, docs/LANGUAGE.md, site/index.html with documentation-first purpose-based scope and record prior docstring exclusion as an AI requirements interpretation failure | [change](../changes/docs-documentation-first.md) |
| `docs-token-redaction` | docs | implemented | Redact numerical AI token consumption statistics from current documentation, change records, release materials, and tests | [change](../changes/docs-token-redaction.md) |
| `community-feedback-setup` | repo | implemented | Add native GitHub issue templates, config.yml links to Discussions and Security, and update CONTRIBUTING.md for alpha feedback | [change](../changes/community-feedback-setup.md) |
| `alpha-expectations-and-links` | docs | implemented | Document early-alpha limitations (including creative variance and occasional incorrect Ug usage) and add feedback/security links to README.md and site/index.html | [change](../changes/alpha-expectations-and-links.md) |
| `skills-standard-packaging` | skill | implemented | Move canonical skill to skills/caveman-comments/, optimize SKILL.md frontmatter for Agent Skills auto-activation, and add Claude Code plugin/marketplace manifests | [change](../changes/skills-standard-packaging.md) |
| `installer-legacy-migration` | installer | implemented | Update install.py to reference skills/caveman-comments/, position it as an optional alternative (not obsolete), and verify clean coexistence/uninstall migration | [change](../changes/installer-legacy-migration.md) |
| `docs-standard-distribution` | docs | implemented | Update website (caveman-comments.lostabet.dev), README, compatibility matrix, and DEVELOPMENT_HISTORY.md (33 roles, distribution attribution) | [change](../changes/docs-standard-distribution.md) |
| `skills-cli-live-acceptance` | test | alpha-waived | Test npx skills CLI (add/list/update/remove, project & user scope), native Claude plugin, and automatic activation on Claude, Codex, and Gemini where accessible | [change](../changes/skills-cli-live-acceptance.md) |
| `alpha2-github-issues-milestone` | operational | implemented | Create v0.1.0-alpha.2 milestone and actionable public GitHub issues with reproducible evidence for established defects and QA process correction | [change](../changes/alpha2-github-issues-milestone.md) |
| `skill-alpha2-consistency-fix` | feature | implemented | Fix root causes of thin Codex docs, Ug end-user misuse, voice variance, and recurring props in SKILL.md and references/style.md | [change](../changes/skill-alpha2-consistency-fix.md) |
| `distribution-public-and-plugin-fix` | feature | implemented | Preserve working distribution paths, improve plugin packaging, and verify/document public no-credentials install and compatibility status | [change](../changes/distribution-public-and-plugin-fix.md) |
| `website-alpha2-redesign` | feature | implemented | Design and build an original, professionally crafted Caveman Comments website under site/ informed by ponytail.dev quality benchmark without copying its design | [change](../changes/website-alpha2-redesign.md) |
| `custom-domain-dns-gate` | operational | planned | Subject to owner authorization, configure Cloudflare DNS and GitHub Pages custom domain for https://caveman-comments.lostabet.dev |  |
| `alpha2-live-acceptance` | test | failed QA (FAIL) | Run fresh-session multi-agent acceptance verification for v0.1.0-alpha.2 on ordinary programming tasks and record per-requirement verdicts |  |
| `skill-alpha2-codex-voice-fix` | feature | implemented | Establish mandatory documentation completion contract and self-sufficient caveman voice, Ug, and substantive multi-language examples in SKILL.md and style.md | [change](../changes/skill-alpha2-codex-voice-fix.md) |
| `host-enforcement-design-gate` | operational | implemented | Owner decision gate: review verified host hook capabilities (Claude Stop hook, Codex hooks.json vs removed plugin_hooks, Gemini AfterAgent) before any optional native enforcement implementation | [change](../changes/host-enforcement-design-gate.md) |
| `docs-alpha2-purpose-and-maturity` | documentation | implemented | Clarify project purpose, dual mandatory goals (thorough docs + caveman voice), agent variance, and alpha maturity in README, website, docs, and release notes | [change](../changes/docs-alpha2-purpose-and-maturity.md) |
| `docs-history-roles-34-to-37` | documentation | implemented | Preserve development history, add owner appointments roles 34-37 in DEVELOPMENT_HISTORY.md, and redact /home paths from docs/qa/alpha-2 transcripts without rewriting public history | [change](../changes/docs-history-roles-34-to-37.md) |
| `website-alpha2-preview` | operational | implemented | Provide an accessible local preview of the redesigned site/ so Nate can personally experience and evaluate it before deployment | [change](../changes/website-alpha2-preview.md) |
| `alpha2-codex-and-consistency-retest` | test | unverified | Independent fresh-session acceptance verification for documentation enforcement, depth, semantic correctness, caveman voice, Ug usage, auto-activation, and cross-session consistency with negative controls |  |
| `alpha2-release-prep` | operational | planned | Finalize v0.1.0-alpha.2 docs, close resolved GitHub issues, verify green CI, and prepare prerelease subject to owner authorization |  |

39 implemented, 5 planned.
