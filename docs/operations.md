# Operating Feature Atlas

## Server and persistent storage

Run `python3 -m app.server` from the repository root. The server listens on
`0.0.0.0:8080`. Restrict access to readers authorized to view the cached data.
The settings login protects the administrative forms, not the work map.

`FA_DATA_DIR` defaults to `/var/lib/feature-atlas`. The directory must be
writable. The server creates `feature-atlas.db` there for releases, milestones,
references, graph snapshots, PR evidence and source state. The live activity
feed is in memory. Keep the same volume across restarts and replacements.

The Containerfile uses `docker.io/library/python:3.12-slim`. With that image
already available locally, build and run without fetching dependencies:

```sh
podman build --network=none --pull=never -t localhost/feature-atlas .
podman volume create feature-atlas-data
podman run --name feature-atlas -p 127.0.0.1:8080:8080 \
  -v feature-atlas-data:/var/lib/feature-atlas localhost/feature-atlas
```

For an existing deployment, reuse its actual volume rather than creating a
new one. Back up SQLite with its backup API or while the service is stopped.
Protect backups of the entire directory as credentials.

## URL prefix and endpoints

Set `FACTORY_APP_PATH=/portal` to serve the application at `/portal/`. The
server normalizes the leading and trailing slashes. The default is `/`.
Forward the full path, including the prefix, through the reverse proxy.
For example, `/portal/static/app.js` and `/portal/api/status` must both reach
the server with their original paths.

| Relative path | Purpose |
|---|---|
| `GET api/status` | Version, path, release count, source configuration flags and server time. |
| `GET api/releases` | List saved release IDs and summaries without starting discovery. |
| `GET api/projects?release=ID` | Open a release; stale data can trigger a background refresh. |
| `GET api/projects?release=ID&cached=1` | Read its saved map without starting a refresh. |
| `GET api/activity?release=ID` | Read its current or most recent Jira, GitHub and map steps. |
| `POST api/releases` | Save a release and start discovery. Use `?background=1` to return immediately; `pause_prs=1` in the form starts with GitHub paused. |
| `POST api/add-reference?release=ID` | Extend the selected release and refresh. |
| `POST api/retry?release=ID` | Request a manual refresh for the selected release. |

Use the numeric ID returned by `GET api/releases`. Legacy reads without an
ID select the newest release. Retry and scope changes require an explicit ID
when there is more than one release.

## Integration settings

Open **Settings** (`admin/settings` under the application prefix). The
administrator username is `admin`. Set `FA_ADMIN_PASSWORD`, or create
`admin-password` in the data volume with mode `0600`. Use a random password
of at least 24 characters. Until provisioned, the panel is disabled. Access
it over HTTPS or through a private local tunnel.

Save Jira and GitHub separately. Both integrations use read-only tokens.
The next refresh uses the settings without a server restart. An empty token
field retains the current token for the same destination and account.
**Use ... environment settings** removes that integration's saved override.
The server stores overrides in `integration-settings.json` with mode `0600`
and never returns stored tokens to the browser.

Jira Cloud (`https://redhat.atlassian.net`) and the legacy Red Hat Jira site
are selectable. Use a credential supported by the selected site's Basic
authentication. A Cloud identity check returning HTTP 401 means Jira rejected
the account. An issue-level 404 alone cannot distinguish a missing ticket
from insufficient permissions. GitHub settings use `https://api.github.com`;
the environment also supports an operator-supplied endpoint. GitHub controls
repository access through the token. Use a read-only token scoped to the
repositories whose PR metadata can be shown to everyone with access to
Feature Atlas. Legacy `GITHUB_REPOS` and saved repository lists are ignored;
existing tokens are retained.

| Variable | Purpose |
|---|---|
| `JIRA_BASE_URL` | Jira site URL |
| `JIRA_USER` | Jira account or email |
| `JIRA_TOKEN` | Read-only Jira token |
| `GITHUB_API_URL` | GitHub API URL |
| `GITHUB_TOKEN` | Read-only GitHub token |
| `FA_BRANCH_CORRESPONDENCE` | Optional JSON mapping of repository to release to valid base branch, e.g. `{"owner/repo":{"4.19":"release-4.19"}}`. Only use verified mappings. |

## Refresh and recovery

`FA_REFRESH_CADENCE` sets both default intervals in seconds (default `1500`).
Saving **Automatic refresh** overrides these defaults in SQLite. The scheduler
checks the elapsed time since each source finished, separately for each release.
PR-only passes use the saved Jira graph. Jira-only passes preserve PR evidence.
Pausing PR updates excludes GitHub from scheduling and freshness requirements;
an in-flight lookup may finish, but the interrupted batch is discarded.
Existing releases start with PR updates enabled after the database upgrade.
`FA_FRESH_WINDOW` controls the age at which opening a project or starting the
service triggers a refresh (default `3600`). The scheduler and manual actions
share a per-project coordinator. An addition arriving during discovery can
queue another pass.

Use the source timestamps and errors to diagnose partial results. A failed
source keeps its previous successful timestamp. A partial Jira pass can add
verified records while preserving earlier relationships. Confirmed removals
require a complete pass. GitHub can use known issue keys during Jira outages.
Check site, account, repository access and rate limits before retrying.
An unconfigured GitHub integration is distinct from a successful empty search.

Run the [offline checks](../README.md#verify-offline) before replacing the
service. Verify the prefixed status endpoint and the cached map after rollout.
