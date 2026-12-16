# Feature Atlas — MVP design

## 1. Purpose

From a release and a list of Jira references, answer three questions: what
is in scope, what needs attention and why, and how current is the evidence?
The portal is an internal read-only view of Jira and GitHub. All discovery,
aggregation and rendering must be programmatic and independent of LLMs.

## 2. Interaction model

The [planning board](http://127.0.0.1:8452/ocp52-juanma-planning-board.html#lb)
is a visual reference, not a runtime dependency. Preserve its section index,
compact progress indicators, hierarchy, PR context and separate source states.
Generate sections from real references rather than copying editorial groupings,
people or planning assumptions. See the [prototype review](../decisions/validate-domain.md).

## 3. Main flow

Start with a cached release picker. Use the release ID in map links, activity
queries, refresh requests and manual additions so tabs operate independently.

The user explicitly supplies the release name, Branch Cut, optional freeze
dates and one or more OCPSTRAT references. Normalize supported keys and URLs,
deduplicate by key, show field-level errors and persist valid configuration
before querying the sources. Display the work in progress during first sync.

```text
Release
└── OCPSTRAT
    ├── Epic
    │   ├── Story
    │   │   ├── Pull request
    │   │   └── Backport
    │   └── Bug
    └── Related documentation
```

Extend a project with an initiative, epic, bug or explicit inclusion of a
related issue. Trigger discovery without losing manual membership, previous
associations or additional references submitted while the worker is busy.

## 4. Scope and evidence

Roots, explicit additions and formal Jira descendants count towards scope.
Documentation, generic links, splits, external dependencies and a matching
release alone do not. Keep link direction and show incoming dependencies
on the affected item. A ticket can be both a dependency and independently
in scope. Preserve all valid paths, prevent cycles on each path and deduplicate
aggregates by issue key or repository and PR number.

Prefer formal hierarchy, then explicit issue links, Jira development links and
finally exact textual references in PR titles and bodies. Merge evidence for
the same association. Preserve its source and distinguish unqueried, confirmed
absent, unavailable and verified results.

## 5. Work map

The overview lists every root with its own status and descendant progress.
Open an initiative directly by URL fragment. Keep desktop navigation visible
and offer a section selector on small screens. Allow individual branches to
expand or collapse independently of links to Jira and GitHub. Preserve the
selected section and open branches while refreshing data.

Show key, title, status, assignee when available, release targets, blockers
and PR associations at the relevant node. Distinguish shared PRs and show
repository, number, destination, state, provenance and available participants,
reviews, CI and conflicts. Keep backports separate.

## 6. Progress and delivery

Apply the workflow table in the [user guide](user-guide.md#interpret-progress-and-delivery).
Use Jira only for progress. Report completed, total and percentage, and show
unknown classifications for review. Provisionally count unique leaf stories
and tasks, report epic and initiative completion separately and avoid artificial
percentages when there are no eligible tasks. Cancellation exclusions require
a validated rule.

Delivery is a separate per-item condition. Require Jira completion and all
necessary PRs merged into valid destinations. Distinguish pending Jira work,
pending PRs, incompatible branches, unmerged closures and pending backports.
An item proven to require no PR can finish through Jira alone. Do not infer
necessity from a text match or exemption from an empty search. Explain missing
evidence rather than asserting delivery. There is no global delivery percentage.

## 7. Calendar and targets

Branch Cut is the initial deadline. Show days remaining or overdue, the next
future milestone if any, all configured dates and their manual origin.
Compare Jira targets independently with the configured release. Distinguish
compatible, absent, mismatched, multiple and unverified values. Reflect target
changes without updating the project or Jira.

## 8. Attention

Filter for confirmed missing targets, known blockers and unmerged PRs. Keep
the path to each result and explain the evidence: dependencies, draft status,
review requests, changes requested, CI, conflicts, backports, destination
mismatches or stale data. Missing information is not a confirmed blocker.

## 9. Synchronization

At startup and on open, enqueue never-synced or stale projects. Serve cached
data immediately. Refresh on a configurable interval (initially 20–30 minutes),
on request and after scope changes. Administrators can set separate Jira and
PR intervals and pause GitHub for individual releases. Keep paused PRs visible
as cached evidence. Serialize refreshes per project and retain
late additions. Report the real Jira, GitHub and map steps. Update the open
view when work finishes.

Recheck records and relationships. Track successful timestamps, freshness,
coverage and errors independently. Retain prior evidence on incomplete reads,
permissions failures, source outages or rate limits. Remove a relationship
only after a complete successful query confirms its removal; retain alternative
paths and manual membership. Permit partial additions without claiming freshness.

## 10. Technical responsibilities

| Responsibility | Boundary |
|---|---|
| Configuration | Release validation, reference normalization and calendar |
| Connectors | Server-side read-only Jira and GitHub requests |
| Discovery | Hierarchy traversal, scope, provenance and shared identity |
| Synchronization | Per-release coordination, SQLite snapshots and source state |
| Presentation | Python HTTP service, native JS, CSS, filters and progress |

## 11. Security and operation

Use authorized sources and repositories. Never include secrets in logs or
browser responses. Keep the application and its persistent volume in an
authorized environment. Respect source limits and use controlled retries.
See [operations](operations.md).

## 12. Reference scenario

Verify OCPSTRAT-4135 → CNTRLPLANE-5197 → six tasks, related OSDOCS-24798
and the shared PR `openshift/hypershift#10612`. These are test observations,
not discovery rules. Document drift and any unavailable evidence.

## 13–16. Acceptance, open decisions, sequence and exclusions

The [specification](../spec.md) defines AC-01 through AC-50 and D-01 through
D-13. Validate the domain, configure releases, discover Jira scope, add GitHub
evidence, persist and refresh the map, present progress and attention, and
verify the full flow. Portfolio comparisons, notifications, source writes,
sprint planning, calendar imports and unverified delivery automation are out
of scope. The prototype's editorial content is not a deliverable.
