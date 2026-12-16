# Original MVP acceptance review

TQ-0008 · `review-real-release` · December 16, 2026

Reviewed snapshot: `c4fdefb3ecd30eb394f4804c42e709224a99848a`

Domain baseline: [December 15 validation](validate-domain.md).

## Verdict

The review was complete; acceptance of **the reviewed snapshot** was blocked.
This report records historical results, not a verdict on subsequent fixes.
The controlled journey showed scope, attention and freshness, but could not
establish real Jira access, safe reconciliation or reliable delivery claims.

## Evidence and reproduction

| ID | Evidence |
|---|---|
| E1 | Eleven prototype panels and the agenda inspected in Chromium. |
| E2 | Nine ambiguous Jira 404 responses; some catalogs and workflows accessible. |
| E3 | Six GitHub searches, nine unique PRs across two repositories and an independent backport. |
| E4 | `python3 -B -m unittest discover -s tests -q`: 172 passed in 52.389 s with resource warnings. |
| E5 | Playwright and Chromium with the real local server, temporary SQLite and local Jira/GitHub HTTP doubles. |
| E6 | Fault injection using `GithubHttpTestBase`: descendant loss and no GitHub refresh during a Jira outage. |
| E7 | Review of application, checks, tests and operations documentation. |

E5 opened `/portal/` with an empty database. Opening **New release** left the
count at zero. Creating OCP 4.19 with Branch Cut 2026-12-31 and OCPSTRAT-4135
showed 15 days remaining, CNTRLPLANE-5197, five stories, one task, eight
in-scope issues and one related item. Jira progress was 0/6, with own epic
and initiative status separate. All three attention filters appeared.
Unmerged PRs had five occurrences with hierarchy and reasons. The fixture
showed `openshift/hypershift#10612` under CNTRLPLANE-5200 and CNTRLPLANE-5276.
Adding OSDOCS-24798 as an epic returned 201, increased scope to nine and
reduced external related items to zero. Changing the Jira double to Release
Pending and using `POST /portal/api/retry` updated the view. Each source
showed a separate successful timestamp.

Fixture PR counts and states do not establish drift from E3. The Jira origin
of the second link and the formal parent of OSDOCS-24798 remained unverified.
The tested UI offered a tree, calendar and filters but lacked the prototype's
direct section navigation and compact context for long branches. Preserve
hierarchy, source links, shared identity and the agenda without importing sprints.

## Acceptance blockers at the reviewed revision

1. **B1 — partial hierarchy loss (AC-07, 45, 46).** Create the reference
   fixture in `tests/test_github_http.py`, confirm the epic, patch
   `JiraClient.list_children` to raise `TimeoutError` during retry and compare
   the map and `sync.sources.jira`. The epic disappeared while Jira reported
   `ok` and a new successful timestamp. Require complete enumeration before removal.
2. **B2 — source coupling (AC-44).** Set `jira.fail=True` after a successful
   pass. GitHub state did not change. Use persisted keys and verify an actual
   PR change while Jira is offline.
3. **B3 — slow open and stale browser (AC-37–39, 42).** The open path waited
   on refresh and the browser did not pick up autonomous results. Distinguish
   the 1,500-second interval from the 3,600-second freshness window and verify
   both with a slow source.
4. **B4 — delivery evidence (AC-22–28).** Treating every association as required
   and empty search as exemption conflicted with E3. `openshift/release#90520`
   was a rehearsal. Preserve uncertainty when destination, necessity or exemption
   cannot be verified.
5. **B5 — GitHub coverage (AC-16, 28, 45, 50).** Searches were bounded at 30
   results per repository. Check totals, `incomplete_results`, permissions,
   explicit title/body scope, detail coverage, rate limits and recovery.
6. **B6 — real integration (AC-07, 08, 15, 18).** Catalog names cannot confirm
   the nine issue payloads. Treat 404 as an evidence gap, not confirmed removal.

## Traceability

These are the original E1–E7 classifications for all [50 criteria](../spec.md).
An offline pass is not proof of live field access. Run individual modules with
`python3 -B -m unittest tests.test_<module> -v`.

| Area and modules | Verified offline | Partial evidence | Failed |
|---|---|---|---|
| Configuration: `release`, `release_http`, `jira_http`, `refresh_http` | AC-01–06 | — | — |
| Discovery: `scope`, `jira_http`, `pr_associations`, `github_http` | AC-09–14 | AC-07–08, 15–17 | — |
| Progress and delivery: `progress`, `progress_http`, `delivery`, `delivery_http` | AC-19–21, 23, 29 | AC-18, 22, 24–27 | AC-28 |
| Calendar and attention: `release`, `scope`, `attention`, E5 | AC-30–33 | AC-34–35 | — |
| Refresh and recovery: `refresh`, `refresh_http`, E6–E7 | AC-36, 40–41, 43, 47–48 | AC-37, 39, 46 | AC-38, 42, 44–45 |
| Security: HTTP tests and E7 | — | AC-49–50 | — |

## Decisions and follow-up

D-01 and D-03 were provisional implementations (unique leaf stories/tasks and
no artificial percentage). D-02 had no validated cancellation policy.
D-04 and D-05 lacked evidence of exemption and necessity. D-06 and D-07 had
partial branch and catalog evidence; configuration is not validation. D-08
retained conservative treatment for unknown types. D-09 had limited repository
coverage. D-10 and D-11 confirmed Branch Cut and manual configuration. D-12
remained partial for navigation and density. D-13 selected standard-library
Python, SQLite and JavaScript with autonomous browser updates still outstanding.

The isolated journey used synthetic credentials and made no external writes.
GET requests for an old project can still trigger cache writes. Use an
isolated instance or a passive status check for shared-service smoke tests.
The review did not certify production secret custody, deployed permissions,
all logs or production smoke checks. Repeat with an isolated database and
authorized read-only credentials, record UTC time and revision, compare
the nine issue payloads and shared PR evidence, then retest each blocker
against successive snapshots. Do not equate inaccessible evidence with success.
