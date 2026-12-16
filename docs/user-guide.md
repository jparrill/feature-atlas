# Using Feature Atlas

## Choose a release

The home page lists saved releases, newest first. Each card shows the Branch
Cut countdown, Jira progress and source status from the cache. Select a card
to open its map. **All releases** returns here. Different tabs can show
different releases: the URL identifies which release to read, refresh or extend.

## Create a release

1. Select **New release**. Opening the form does not create data.
2. Enter the OCP release name or version and **Branch Cut** date. Optionally
   add **Feature Freeze** and **Code Freeze**.
3. Paste one OCPSTRAT key or Jira browser URL per line. For example:

   ```text
   OCPSTRAT-4135
   https://redhat.atlassian.net/browse/OCPSTRAT-3926
   ```

4. Optionally select **Start with PR updates paused** for Jira-only discovery.
5. Choose **Create release**. Correct any errors next to the relevant field.
   Discovery starts after the configuration is saved. If a source fails,
   retry without creating another release.

Both `redhat.atlassian.net` and `jira.svc.redhat.com` are recognized.
Equivalent keys and URLs count once. Unsupported sites, malformed keys and
invalid dates are validation errors. A ticket that Jira cannot read is a
different problem: check the key and the integration account's permissions.

## Read the map

The release header shows the deadline, days remaining or overdue and next
upcoming milestone. Open **Calendar** for all manually entered dates,
including overdue ones. Jira never changes your release or calendar.

The overview shows progress, work needing attention and an expandable card
for each root. Select a title or a sidebar entry to open its entire tree.
On a narrow screen, use the section selector. Copy the address with its
`?release=…#OCPSTRAT-…` suffix to share the section with another authorized reader.
Use **Expand all**, **Collapse all**, individual arrows, or **Back to map**.
Issue keys and PR numbers open the source record in a new tab.

An initiative can have multiple epics. A story, task or bug can have multiple
PRs. The same issue or PR can appear on multiple paths; shared identities count
once per aggregate. Related documentation, generic links and external blockers
are distinct from formal descendants. A shared Jira version does not confer
membership. The map can show readable children even when the parent is private.

Under **Extend scope**, enter an initiative, epic, bug or related issue and
choose its reference type. **Add to release** keeps the existing project and
starts discovery. Manual membership survives refreshes and restarts. A bug
already visible under an epic is not counted twice.

## Interpret progress and delivery

| Jira work type | Completion states |
|---|---|
| Story or Task | Closed |
| Epic | Dev Complete, Testing, Release Pending, Closed |
| OCPSTRAT Feature | Release Pending, Closed |
| OCPBUGS Bug | Done, Verified |

Release and branch percentages use unique leaf stories and tasks. A leaf
has no formal children. The numerator is the number closed in Jira.
**No eligible tasks** means there is no denominator, not zero percent.
An epic's own status and the progress of its descendants can differ.
Review unknown types or missing statuses. There is no general cancellation
exclusion rule. PRs, reviews and CI cannot change Jira progress.

An issue can be complete in Jira while delivery is pending. Required PRs
must merge into valid destinations. A pending backport, incompatible branch,
closed unmerged PR or open Jira issue can prevent delivery. A task known
to need no PR can finish through Jira alone. An empty search does not prove
such an exemption. When necessity, destination or coverage is uncertain,
delivery remains unverified. See [domain evidence](../decisions/validate-domain.md).

## Review pull requests and attention items

The server combines explicit Jira development links with exact issue-key
matches in PR titles and bodies across repositories searchable with the GitHub
token. GitHub's search limits can leave coverage incomplete. A text match is
discovery evidence, not proof that the PR is required. Each PR has a repository,
number, state (draft, open, merged or closed without merging), target branch
and available author, assignee, reviewer, CI and conflict information.
Backports are separate PRs. Individual reviews are not a combined approval.

**No PRs found** means a covered query found none. **PRs not checked** and
**PRs not verified** mean the search has not run or could not establish
coverage. An unavailable check is never evidence that CI passed.

Open a **Needs attention** filter to review missing targets, blocked work or
unmerged PRs. Follow the context link to the initiative. Filtering does not
change scope. A missing target is different from an unreadable target.
Multiple targets list their values and whether they include this release.
For comparison, `OCP-5.2`, `OCP 5.2`, `openshift-5.2` and `5.2` refer to
the same release. Patch versions, distinct streams and other product names
remain separate. The map displays the original target strings.

## Refresh

In **Settings → Automatic refresh**, set independent Jira and GitHub intervals
in whole minutes (1–1440) and select **Save intervals**. These apply to all
releases without a restart. The default is 25 minutes for each source.

Under **PR updates by release**, select **Pause** to stop GitHub discovery,
reviews and CI checks for a single release, including during manual refresh.
Jira continues to update. Saved PRs stay visible as **Cached**. **Resume**
allows GitHub updates again; open the release and select **Refresh** to
request an immediate check. GitHub credentials and repositories are still
required. Settings requires administrator access.

The portal opens the latest saved map. Stale data triggers a background
refresh. Select **Refresh** to request one directly. The activity panel
shows which Jira issue or GitHub lookup is running, what is pending and
which steps completed, failed or returned incomplete results.

The map remains available during refresh. Check the last successful time
for each source before relying on old data. If GitHub is not configured,
an administrator must save the GitHub form separately from Jira.
See [operations](operations.md) for authentication and refresh intervals.
