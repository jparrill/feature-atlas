# Domain and prototype validation

TQ-0001 · `validate-domain` · December 15, 2026

Design and specification snapshot: `b15a2f9172e582af721a83dd727008258cbdc14c`.

## 1. Evidence

The prototype, Jira metadata, GitHub responses and business assumptions
are separate sources of evidence. A missing response does not prove absence.
This historical assessment inspected the prototype, not an MVP build.
No refresh or external write was requested.

## 2. Prototype

Chromium and Playwright followed every section in the [prototype](http://100.108.82.122:8452/#lb)
using only GET requests. The figures below are historical observations, not
expected live values. PR links are occurrences, not unique PR counts.

| Section | Fragment | Progress | PR links | Pattern |
|---|---|---:|---:|---|
| Map | `#overview` | 52% | 0 | Navigable overview and calendar |
| Deterministic LB IP | `#lb` | 7% | 21 | Day 1 and Day 2, shared PR on both paths |
| AWS v1 → v2 | `#OCPSTRAT-3955` | — | 2 | Direct access without a percentage |
| DR | `#dr` | 76% | 25 | Two distinct restore trees |
| Autoscaler 4.20.z | `#OCPSTRAT-3951` | — | 1 | Backport and PR access |
| ROSA/HCP and Seaplane | `#OCPSTRAT-4071` | 20% | 5 | Review context next to work |
| QE migration | `#OCPSTRAT-4009` | 61% | 54 | Compact indicators on long trees |
| Event TTL | `#OCPSTRAT-3679` | 29% | 30 | Individual signals for multiple PRs |
| etcd sharding | `#OCPSTRAT-3150` | 67% | 12 | Hierarchy alongside development |
| AWS EFA | `#OCPSTRAT-3232` | — | 2 | Development without a denominator |
| CSR metrics | `#OCPSTRAT-3968` | — | 2 | Compact small initiatives |

Keep the sidebar, mobile selector, section URLs, return path, compact counts,
direct links, review and CI details, separate timestamps and refresh action.
The `#lb` grouping of OCPSTRAT-4135 and OCPSTRAT-3926 and `#dr` grouping of
OCPSTRAT-2180 and OCPSTRAT-2181 are editorial, not Jira parent relationships.
Use manually configured milestones and a countdown, not the sample dates or sprints.

## 3. Day 1 evidence

The prototype's Jira and GitHub checks were dated 2026-12-15 21:21:04 and
21:21:28 UTC, respectively, both with zero reported warnings. All nine direct
Jira reads returned HTTP 404. This does not distinguish missing access from
missing issues. The following observations are therefore prototype evidence.

| Issue | Type and status | Relationship |
|---|---|---|
| OCPSTRAT-4135 | Feature · In Progress | Day 1 root |
| CNTRLPLANE-5197 | Epic · In Progress | Child of OCPSTRAT-4135 |
| CNTRLPLANE-5198 | Story · In Progress | Child of CNTRLPLANE-5197 |
| CNTRLPLANE-5199 | Story · In Progress | Child of CNTRLPLANE-5197 |
| CNTRLPLANE-5200 | Story · In Progress | Child of CNTRLPLANE-5197 |
| CNTRLPLANE-5201 | Story · To Do | Child of CNTRLPLANE-5197 |
| CNTRLPLANE-5202 | Story · To Do | Child of CNTRLPLANE-5197 |
| CNTRLPLANE-5276 | Task · In Progress | Child of CNTRLPLANE-5197 |
| OSDOCS-24798 | Epic · New | Documentation link and parent reference to OCPSTRAT-4135 |

## 4. Jira catalogs

The REST v3 `issuetype`, `status` and `project/{projectKey}/statuses`
catalogs exposed the following IDs. OSDOCS workflows were inaccessible.

| Project and type | Type ID | Completion states and status IDs |
|---|---:|---|
| CNTRLPLANE Story | 10009 | Closed `6` |
| CNTRLPLANE Task | 10014 | Closed `6` |
| CNTRLPLANE Epic | 10000 | Dev Complete `10155`, Testing `10156`, Release Pending `10158`, Closed `6` |
| OCPSTRAT Feature | 10142 | Release Pending `10158`, Closed `6` |
| OCPBUGS Bug | 10016 | Done `10014` (global only), Verified `10157` |

Other statuses were New `10142`, To Do `10017` and In Progress `3`.
Type and status IDs are distinct namespaces. OCPBUGS listed POST, Closed,
MODIFIED, Verified, ON_QA, ASSIGNED, Release Pending and New, not Done.
Keep the approved Done/Verified rule pending confirmation; do not substitute
Closed. CNTRLPLANE has a different Bug workflow.

| Field | Observed catalog name or use |
|---|---|
| `issuetype`, `status` | Issue Type and Status |
| `parent`, `customfield_10014`, `customfield_10018` | Parent, Epic Link and Parent Link |
| `issuelinks` | Linked Issues |
| `customfield_10855`, `customfield_10886` | Target Version (array), Target Release (version) |
| `customfield_10776`, `customfield_10495` | Internal Target Release and Milestone, BZ Target Release |
| `fixVersions` | Fix versions, not necessarily release targets |
| `customfield_10000` | Development; the actual payload and access were not verified |

The catalog does not establish which fields each project uses. A missing
field is not an empty list. `GET /rest/api/3/issueLinkType` exposed these
outward/inward pairs: Blocks `10000` (blocks / is blocked by), Document
`10079` (documents / is documented by), Related `10077` (relates to / is
related to) and Work item split `10120` (split to / split from). Only the
directed blocking relation establishes a dependency.

## 5. GitHub evidence

### 5.1. Search coverage

Six `is:pr in:title,body` searches restricted to `openshift/hypershift` and
`openshift/release` returned 2, 2, 5, 0, 0 and 0 matches in task order.
All matched `total_count` with `incomplete_results=false`. Individual PRs
were checked via `GET /repos/{owner}/{repo}/pulls/{number}`. Other repos,
comments, Jira-only links, hidden records and unindexed work were not covered.

### 5.2. Observed PRs

All nine were non-draft and targeted `main`. Seven were open.

| Title key | PR | State |
|---|---|---|
| CNTRLPLANE-5198 | [openshift/hypershift#10562](https://github.com/openshift/hypershift/pull/10562) | Open |
| CNTRLPLANE-5198 | [openshift/release#90168](https://github.com/openshift/release/pull/90168) | Open |
| CNTRLPLANE-5199 | [openshift/hypershift#10573](https://github.com/openshift/hypershift/pull/10573) | Open |
| CNTRLPLANE-5199 | [openshift/release#90231](https://github.com/openshift/release/pull/90231) | Open |
| CNTRLPLANE-5200 | [openshift/hypershift#10612](https://github.com/openshift/hypershift/pull/10612) | Open |
| CNTRLPLANE-5200 | [openshift/hypershift#10624](https://github.com/openshift/hypershift/pull/10624) | Open |
| CNTRLPLANE-5200 | [openshift/hypershift#10561](https://github.com/openshift/hypershift/pull/10561) | Merged |
| CNTRLPLANE-5200 | [openshift/release#90159](https://github.com/openshift/release/pull/90159) | Open |
| CNTRLPLANE-5200 | [openshift/release#90520](https://github.com/openshift/release/pull/90520) | Closed without merging |

### 5.3. Shared identity

`hypershift#10612` mentions CNTRLPLANE-5200 in both title and body. The
prototype lists the same URL under `jira.issues[CNTRLPLANE-5276].links`
with `linked` provenance. The second key is absent from the PR text.
Keep both associations and one identity. The precise Jira origin is unverified;
links in descriptions or comments are not necessarily Development panel links.

### 5.4. Branches and backports

[HyperShift #10510](https://github.com/openshift/hypershift/pull/10510)
merged to `release-4.20`, with `[release-4.20]` in the title and an explicit
manual backport reference to `#10260`. Keep separate identities and prefer
`base.ref` to title hints. This example does not validate all repositories
or prove that `main` delivers a particular release.

### 5.5. Necessity

`openshift/release#90520` was a rehearsal related to `#90159`, explicitly
not intended to merge. A text match cannot prove necessity. An empty search
for CNTRLPLANE-5276 cannot prove a no-PR task either.

## 6. Decisions and follow-up

Preserve provenance, direct hierarchy, explicit membership and prior evidence
through incomplete queries. Keep delivery separate from Jira progress. See
[D-01 through D-13](../spec.md#8-decisions-and-terminology). Repeat the nine
reads with authorized access, inspect parent and target fields, confirm
documentation and PR link sources, review branch policies and compare again
with the dated snapshot. Test shared identities, direction, cycles, partial
reads, no-task denominators and unknown classifications with offline fixtures.
