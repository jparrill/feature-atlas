# Feature Atlas — functional specification

## 1. Problem

Planning an OpenShift release requires reconstructing Jira hierarchies,
following GitHub development work and checking how recently each record
was verified. Jira completion, code merge and delivery are different facts.

## 2. Solution

Provide an internal, persistent work map generated from a user-defined
release and Jira references. Use read-only server-side connectors and
deterministic rules. Preserve the navigation, hierarchy, source links,
compact progress, PR signals, calendar and refresh controls of the
[reference board](http://127.0.0.1:8452/ocp52-juanma-planning-board.html#lb).
The reference board and any language model must be unnecessary at runtime.

## 3. User stories

The following groups retain the numbering of the original user journeys.

| Stories | As a release owner or developer, I need to… |
|---|---|
| 1–8 | Set the version, deadline and optional freezes; supply keys or URLs, correct input, recover saved projects and extend scope with issues or explicit inclusions. |
| 9–17 | Discover formal descendants, separate documentation and external dependencies, retain manual additions, trace shared bugs, inspect association provenance and tell unverified links from confirmed absence. |
| 18–24 | Expand branches, link directly to an initiative, open canonical records, compare epic targets, inspect task dependencies, locate bugs and identify shared PRs. |
| 25–35 | Discover explicit and textual PRs, distinguish their evidence, inspect states, branches, reviews and CI, identify backports, require correct destinations and avoid unsupported delivery claims. |
| 36–40 | Track Jira-only completion by workflow, see counts and percentages, review unknown classifications and distinguish completion from delivery. |
| 41–48 | See the deadline, countdown, next and overdue milestones, manual date provenance and target discrepancies. Filter attention items while preserving their context. |
| 49–60 | See initial progress, open cached work immediately, refresh automatically or manually, receive results in place, check independent timestamps, retain data during outages and protect credentials. |

## 4. Functional contracts

### 4.1–4.2. Project configuration

Save a release name or OCP version, required Branch Cut date, optional Feature
Freeze and Code Freeze dates, and at least one initial OCPSTRAT. Normalize
equivalent keys and supported Jira URLs. Persist valid input before discovery.
An inaccessible issue is not a format error. Later additions can be initiatives,
epics, bugs or explicitly included related issues. Each addition triggers
discovery in the existing project.

### 4.3–4.5. Identity, scope and discovery

Model releases, milestones, scope references, Jira issues, PRs, directed
relationships and per-source sync results independently. A tree is a projection
of a graph. Keep all valid paths without infinite recursion. Deduplicate issues
by key and PRs by repository and number in each aggregate.

| Evidence | Display | Counts towards issue scope |
|---|---|---|
| Initial reference | Root | Yes |
| Formal Jira descendant | Child | Yes |
| Explicit addition | Manual member | Yes |
| Documentation, split or generic link | Related issue | Only through independent membership |
| Directed dependency | Dependency on affected issue | Not through that link |
| Matching release | Target information | No |

Do not reverse dependencies. Prioritize formal hierarchy, explicit Jira links,
development references and exact title/body matches, in that order. Merge
evidence without losing provenance. A link can be verified, not checked,
confirmed absent after a covered search, or unverifiable. Text matches do
not establish that a PR is required.

### 4.6. Reference evidence

The first scenario is **OCPSTRAT-4135 — Deterministic LB IP, Day 1**.
CNTRLPLANE-5197 is the development epic. CNTRLPLANE-5198, CNTRLPLANE-5199,
CNTRLPLANE-5200, CNTRLPLANE-5201 and CNTRLPLANE-5202 are stories;
CNTRLPLANE-5276 is a task. OSDOCS-24798 is related documentation by default.
The prototype also contains a parent reference for it; verify the actual
Jira relationship rather than treating the prototype as conclusive.

`openshift/hypershift#10612` is referenced by text for CNTRLPLANE-5200 and
by link for CNTRLPLANE-5276. Include `openshift/release` in cross-repository
verification. Never hardcode the example in the application. Record differences
and unresolved permissions in the [domain review](decisions/validate-domain.md).

### 4.7. Navigation

Show release → initiative → epic → story, task or bug → PR, with additional
roots and related links. Separate expansion from opening the source. Provide
key, title, issue type, Jira status, available assignee, targets, dependencies
and PR context. Distinguish draft, open, merged and closed unmerged PRs,
their target branches and available reviews, checks, conflicts and blockers.
Show backports independently and never report unavailable signals as passing.

### 4.8. Jira progress

| Workflow | Completion states |
|---|---|
| Story or Task | Closed |
| Epic | Dev Complete, Testing, Release Pending, Closed |
| OCPSTRAT Feature | Release Pending, Closed |
| OCPBUGS Bug | Done, Verified |

Check type and status identifiers against the applicable workflow. A generic
status category cannot substitute for these rules. Flag unrecognized types and
statuses for review. Report completed, total and percentage. Separate epic
and initiative status from descendant progress. See D-01 through D-03.

### 4.9. Delivery

For development work, require Jira completion and every necessary PR merged
to a valid release destination. Apply the bug workflow to OCPBUGS. An item
proven to require no PR needs no manual exemption. Explain outstanding PRs,
Jira work, missing backports, unmerged closures, wrong branches and incomplete
evidence. Neither a failed query nor an empty search proves an exemption.
No second global percentage is required.

### 4.10–4.11. Calendar, targets and attention

Display the configured release, Branch Cut deadline, remaining or overdue
days, next future milestone when available, overdue dates and manual origin.
Keep Jira targets separate. Distinguish compatible, confirmed missing,
mismatched, multiple and unreadable targets. Show all values and compatibility.
Filter missing targets, blocked work and unmerged PRs without changing scope.
Keep issue paths and explain evidence, including dependencies, drafts, reviews,
CI, conflicts, backports, branch mismatches and stale information.

### 4.12–4.14. Synchronization, reconciliation and recovery

List releases from saved data before opening a map. Scope every map, deep
link, manual addition, activity feed and refresh to the chosen release.
Administrators can change Jira and GitHub intervals independently and pause
or resume PR updates per release. A pause applies to manual and automatic
updates, preserves cached PRs and does not interrupt Jira.

Refresh never-synced or stale releases on startup and on open; return prior
data immediately. Refresh periodically (initially every 20–30 minutes), on
request and after additions. Configure cadence and freshness independently.
Allow one refresh per release at a time; include late additions in the current
or next pass. Show real activity and update the open view without reimport.

Recheck descendants, removed and new links, Jira states and targets, blockers,
PRs, branches, reviews, CI and backports. Keep successful timestamps, errors,
coverage and stale indicators by source. Remove relationships only after
complete successful enumeration. Preserve other paths and manual membership.
Partial reads may contribute verified additions without claiming complete
coverage. During outages use the last valid graph or PR snapshot; allow the
other source to refresh. Never report overall freshness if a relevant source
is stale or unverified. On recovery clear resolved errors and update timestamps.

### 4.15. Security

Read external sources from the server with read-only credentials. Accept
identifiers for supported sources only. Keep secrets out of logs and responses,
restrict access to work data, respect rate limits and use controlled retries.
Write configuration and membership locally only.

## 5. Observable acceptance criteria

### 5.1. Configuration

| ID | Expected behavior |
|---|---|
| AC-01 | Valid release, Branch Cut and OCPSTRAT input persists and starts discovery. |
| AC-02 | Equivalent Jira keys and URLs identify one issue. |
| AC-03 | Missing or invalid fields produce specific errors and no invalid project. |
| AC-04 | When Jira is unavailable, the configuration survives and verification can be retried. |
| AC-05 | Add an initiative, epic and bug to the same project without losing earlier work. |
| AC-06 | Restart restores release, dates, explicit references and the last valid graph. |

### 5.2. Discovery

| ID | Expected behavior |
|---|---|
| AC-07 | The reference root alone discovers the epic, six tasks and verifiable PRs. |
| AC-08 | Related OSDOCS-24798 does not increase default scope. |
| AC-09 | Explicitly adding that documentation epic persists across refreshes and counts once. |
| AC-10 | A bug reached directly and under an epic retains both paths and one identity. |
| AC-11 | An external blocker is visible without increasing scope. |
| AC-12 | Sharing a release alone never includes an external issue. |
| AC-13 | A title or body match is labeled as text discovery. |
| AC-14 | A shared PR can be inspected from both stories and counts once in the common aggregate. |
| AC-15 | Preserve both references to `openshift/hypershift#10612` and their distinct evidence. |
| AC-16 | Distinguish confirmed absence, pending verification and unavailable evidence. |
| AC-17 | Expand the map and open canonical links while retaining context. |

### 5.3. Progress and delivery

| ID | Expected behavior |
|---|---|
| AC-18 | Apply the validated completion workflow for each type. |
| AC-19 | Done and Verified do not complete a story. |
| AC-20 | Testing completes an epic; Release Pending completes an OCPSTRAT. |
| AC-21 | PR, review and CI changes alone never affect Jira progress. |
| AC-22 | A closed story with one of two required PRs open shows the pending PR. |
| AC-23 | An open story with all required PRs merged still awaits Jira. |
| AC-24 | A closed story with all required PRs merged into valid destinations is delivered. |
| AC-25 | A Verified OCPBUGS issue with all required PRs correctly merged is delivered. |
| AC-26 | A legitimate no-PR task finishes on closure without an extra manual flag. |
| AC-27 | Explain why a wrong destination or missing required backport prevents delivery. |
| AC-28 | Missing PR or necessity evidence cannot establish delivery; retain Jira status. |
| AC-29 | Flag an unknown issue type or status rather than silently counting it complete. |

### 5.4. Calendar and attention

| ID | Expected behavior |
|---|---|
| AC-30 | Show Branch Cut, next applicable milestone, day counts and manual origin. |
| AC-31 | Mark overdue milestones and delays without inventing a next date. |
| AC-32 | Differentiate absent, mismatched and multiple targets with real values and compatibility. |
| AC-33 | An unreadable target is not a confirmed absence. |
| AC-34 | Jira target changes appear on refresh without changing the configured release. |
| AC-35 | All three filters return the right items with reasons and hierarchy. |

### 5.5. Refresh and recovery

| ID | Expected behavior |
|---|---|
| AC-36 | Startup queues never-synced and stale projects according to the freshness window. |
| AC-37 | First open during discovery shows activity rather than a final empty map. |
| AC-38 | Opening stale data returns the cached graph before slow sources finish. |
| AC-39 | The configured periodic interval triggers automatic refresh. |
| AC-40 | Repeated manual requests do not create concurrent jobs for the same project. |
| AC-41 | An addition made during a refresh is included in that pass or the next. |
| AC-42 | Target, PR, review and CI changes reach an open view without reimport or redeployment. |
| AC-43 | A GitHub outage preserves prior PRs and timestamps with a warning while Jira updates. |
| AC-44 | A Jira outage preserves the graph while GitHub updates verifiable PRs. |
| AC-45 | Incomplete pages, permission errors and rate limits preserve evidence and flag coverage. |
| AC-46 | Confirmed removal preserves alternative paths and explicit membership. |
| AC-47 | Recovery updates the successful timestamp and clears the corresponding warning. |
| AC-48 | Both sources failing initially leaves a saved configuration and a retry action. |

### 5.6. Security

| ID | Expected behavior |
|---|---|
| AC-49 | Neither successful nor failed requests expose credentials in responses or logs. |
| AC-50 | Creating, extending and refreshing projects makes only read requests to external sources. |

## 6. Verification

Test through public release behavior, with controlled HTTP fixtures and time.
Exercise the reference scenario and unrelated identifiers, multiple paths,
shared PRs, all PR states, backports, legitimate exemptions, unknown workflows,
target variations, permission failures, incomplete pages and recovery. Compare
successive observations for synchronization and persistence. Automated checks
must neither write to live sources nor assume that live tickets remain static.

In an authorized environment, verify the real hierarchy, target and development
fields, workflows, documentation relationship, PR evidence and branches. Compare
the browser experience with the reference. Record drift and unavailable evidence.
Passing fixtures cannot establish live access or validate a business assumption.

## 7. Exclusions

No portfolio comparison, external notifications, source writes, PR reviews or
merges from the portal, sprint planning, automatic calendar import, public work
data, global delivery percentage, generic extract import or reproduction of all
editorial sections of the reference board.

## 8. Decisions and terminology

| ID | Decision or open question |
|---|---|
| D-01 | Provisionally count unique leaf Story/Task issues; keep epic and initiative completion separate. |
| D-02 | Exclude canceled or discarded work only under a validated, approved rule. |
| D-03 | Show “No eligible tasks” rather than a fabricated percentage. |
| D-04 | Validate evidence for work requiring no PR; never infer it from a failed search. |
| D-05 | Distinguish required, superseded, rehearsal and unrelated PRs before crediting delivery. |
| D-06 | Validate release branches and backports per repository. |
| D-07 | Verify hierarchy, target and development fields and workflow IDs in context. |
| D-08 | Flag additional work types until their rules are validated. |
| D-09 | Document actual GitHub repository access and search coverage. |
| D-10 | Use Branch Cut as the initial deadline; defer alternative deadlines. |
| D-11 | Require explicit version and dates; never default to the sample project. |
| D-12 | Compare structure, navigation and density with the prototype. |
| D-13 | Use the simplest stack supporting persistence, background work and the browser UI. |

**Scope** is the set of unique included issues. A **manual addition** is
explicit membership independent of discovered links. **Provenance** explains
how an association was found. **Freshness** describes the age of the last
successful query; **coverage** describes which records and relationships it
could verify. The **last valid graph** is the persisted evidence retained
when a subsequent query cannot establish a replacement.
