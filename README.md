# Feature Atlas

Turn a list of OCPSTRAT keys or Jira URLs into an interactive OpenShift release
map. Follow each initiative through its epics and tasks to GitHub pull requests,
check progress and see when each source was last verified.

Feature Atlas uses a Python standard-library server, SQLite and plain JavaScript.
Discovery, reconciliation and progress calculations are deterministic. The
application runs without an LLM, an inference service or a separate planning board.

## Run locally

Use Python 3.12 or later and a writable data directory:

```sh
export FA_DATA_DIR="$HOME/.local/share/feature-atlas"
mkdir -p "$FA_DATA_DIR"
python3 -m app.server
```

Open [localhost:8080](http://localhost:8080/) and choose a saved release or
select **New release**, enter a name and Branch Cut date, and paste one
reference per line. **Settings** manages read-only access, independent Jira
and GitHub refresh intervals and per-release PR updates. See the
[operations guide](docs/operations.md) for setup and the
[user guide](docs/user-guide.md) for navigation, filters and partial results.

## Verify offline

```sh
make build
make test
python3 -m checks.deploy
python3 -m checks.functional mvp
```

The browser checks use Selenium, Chromium and ChromeDriver. The Playwright
suite also needs the Python Playwright package and its Chromium browser.

```sh
python3 -m checks.browser mvp
python3 -m checks.design mvp
python3 -m unittest checks.test_playwright_release
```

For focused browser, functional or design checks, replace `mvp` with `release`,
`scope`, `pull-requests`, `progress` or `refresh`. Tests use local HTTP fixtures
and temporary storage. They do not need production tokens.

## Project references

- [Design](docs/design.md) and [acceptance criteria](spec.md)
- [Domain evidence](decisions/validate-domain.md) and [original MVP review](decisions/review-real-release.md)
- [MIT license](LICENSE)

Use English for all repository content, including code, comments, UI text,
tests, documentation, commit messages and pull requests. Preserve names and
issue titles as supplied by the source systems.
