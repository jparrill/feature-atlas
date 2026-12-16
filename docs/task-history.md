# Initial delivery record

The Factory supervisor retains the original queue, verification notes and
local gate paths. This English record maps its completed tasks to the
verified commits and the [acceptance criteria](../spec.md). Task completion
does not imply live integration acceptance.

| Task | Verified commit | Scope |
|---|---|---|
| TQ-0001 | `ad19d56` | Compare the eleven prototype sections and agenda against Jira metadata and GitHub evidence. Document workflow IDs, direction, branch conventions, the two links to #10612, permission gaps and provisional rules. See [domain validation](../decisions/validate-domain.md). |
| TQ-0002 | `3aa48da` | Create and recover releases, validate fields and URLs, persist the calendar and start discovery. Cover AC-01–06 and AC-30–31 with `test_release`, `test_release_http` and the `release` scenarios. |
| TQ-0003 | `eba6298` | Discover formal descendants from roots, retain related documentation and directional dependencies, deduplicate shared issues, compare targets and extend scope. Cover AC-05–12, AC-17 and AC-32–34 with `test_scope`, `test_jira_http` and `scope`. |
| TQ-0004 | `ed9b084` | Discover shared PRs from development links and exact text references. Retain per-issue provenance, unique identities, branch, status, review, CI and coverage. Cover AC-13–17 with `test_pr_associations`, `test_github_http` and `pull-requests`. |
| TQ-0005 | `59c3273` | Apply type-specific Jira workflows, count unique leaves, separate own completion and flag unknown classifications. Cover AC-18–21 and AC-29 with `test_progress`, `test_progress_http` and `progress`. |
| TQ-0006 | `5002e01` | Refresh automatically and manually, preserve source-specific snapshots on partial reads and serialize work. Cover AC-36–48 with `test_refresh`, `test_refresh_http` and `refresh`. |
| TQ-0007 | `4482e59` | Explain per-item delivery using explicit evidence. Filter missing targets, blockers and unmerged PRs with context. Cover AC-22–28 and AC-35 with `test_delivery`, `test_attention`, `test_delivery_http` and `mvp`. |
| TQ-0008 | `0d0b62b` | Review the real scenario, prototype, security boundaries, AC-01–50 and D-01–13. Record incomplete evidence and blockers in the [original assessment](../decisions/review-real-release.md). |
| TQ-0009 | `ec6ed87` | Accept Jira Cloud browser URLs alongside the legacy host. Preserve rejection of other sites, key normalization and deduplication. Exercise all eleven pasted references through unit tests and `checks.test_playwright_release`. |

The TQ-0009 regression uses `https://redhat.atlassian.net/browse/OCPSTRAT-`
with suffixes 4135, 3926, 3955, 2180, 3951, 4071, 4009, 3679, 3150, 3232
and 3968, pasted together as one multiline block. It must create eleven
distinct references.

For the implementation checks, run `python3 -m unittest tests.<module>` for
the indicated modules and the [offline commands](../README.md#verify-offline)
with the indicated scenario. Keep both Selenium and Playwright coverage. Use
isolated test data and verify AC-49–50 without printing credentials.
