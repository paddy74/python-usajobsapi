# python-usajobsapi

[![PyPI][pypi-img]][pypi-lnk]
[![License][license-img]][license-lnk]
[![Tests][tests-img]][tests-lnk]
[![Code Style][codestyle-img]][codestyle-lnk]
[![Coverage Status][codecov-img]][codecov-lnk]

`python-usajobsapi` is a typed Python wrapper for the [USAJOBS REST API](https://developer.usajobs.gov/). The project provides a clean interface for discovering and querying job postings using Python.

## Overview

The USAJOBS REST API exposes a large catalog of job opportunity announcements (JOAs) with a complex query surface. This project focuses on providing:

- Declarative endpoint definitions.
- Strongly typed request/query parameters and response models.
- Streaming helpers for paginating through large result sets.
- Normalization of data formats (e.g., date handling, booleans, payload serialization).

### Supported Endpoints

This package primarily aims to support searching and retrieval of active and past job listings. Coverage of all [documented endpoints](https://developer.usajobs.gov/api-reference/) will continue to be expanded.

Currently, the following endpoints are supported:

- [Job Search API](https://developer.usajobs.gov/api-reference/get-api-search) (`/api/search`)
- [Historic JOA API](https://developer.usajobs.gov/api-reference/get-api-historicjoa) (`/api/historicjoa`)
- [Announcement Text API](https://developer.usajobs.gov/api-reference/get-api-announcementtext) (`/api/historicjoa/announcementtext`)
- [Code List APIs](https://developer.usajobs.gov/api-reference/code-lists) (`/api/codelist/<name>`)

## Installation

### From PyPI

```bash
pip install python-usajobsapi
```

or, with [astral-uv](https://docs.astral.sh/uv/):

```bash
uv add python-usajobsapi
```

### From source

```bash
git clone https://github.com/paddy74/python-usajobsapi.git
cd python-usajobsapi
pip install .
```

## Quickstart

1. [Request USAJOBS API credentials](https://developer.usajobs.gov/apirequest/) (needed for the Job Search API only).
2. Instantiate the client (`USAJobsClient`) with `auth_user` (the email registered for the key, sent as `User-Agent`) and `auth_key` (the API key).
3. Perform a search:

```python
from usajobsapi import USAJobsClient

client = USAJobsClient(auth_user="name@example.com", auth_key="YOUR_API_KEY")
response = client.search_jobs(
    keyword="data scientist", location_names=["Atlanta, Georgia"]
)

for job in response.jobs():
    print(job.details.position_title)
```

The client holds a `requests.Session`; call `client.close()` when done, or use it as a context manager (`with USAJobsClient(...) as client:`).

### Handling pagination

Use streaming helpers to iterate through multiple pages or individual result items without needing to worry about pagination:

```python
for job in client.search_jobs_items(keyword="cybersecurity", results_per_page=100):
    if "Remote" in (job.details.locations_display or ""):
        print(job.details.position_title, job.details.organization_name)
```

### Endpoints without credentials

The Historic JOA, Announcement Text and Code List APIs do not require credentials:

```python
import datetime as dt

from usajobsapi import USAJobsClient
from usajobsapi.endpoints import CodeListName

client = USAJobsClient()

# Archived announcements, following continuation tokens across pages
for joa in client.historic_joa_items(
    hiring_agency_codes="VALA",
    start_position_open_date=dt.date(2020, 1, 1),
    end_position_open_date=dt.date(2020, 1, 31),
):
    print(joa.usajobs_control_number, joa.position_title)

# Long text fields (summary, duties, qualifications, ...) of one announcement
for text in client.announcement_text_items(usajobs_control_numbers="778462400"):
    print(text.summary)

# Enabled values of a code list
for value in client.codelist(CodeListName.HIRING_PATHS).values():
    print(value.code, value.value)
```

### Command Line Interface

You can call the package as an executable using the `usajobsapi` command. Run `usajobsapi --help` to see the exposed arguments.

The first argument maps to a specific endpoint:

| Action             | USAJOBS REST API Endpoint                             |
| ------------------ | ----------------------------------------------------- |
| `announcementtext` | Announcement Text `/api/historicjoa/announcementtext` |
| `search`           | Job Search `/api/search`                              |
| `historicjoa`      | Historic JOA `/api/historicjoa`                       |
| `codelist`         | Code List `/api/codelist/<name>` (select with `-l`)   |

Query parameters are supplied with `-d/--data` as a JSON object. Job Search credentials are read from the `USAJOBS_USER_AGENT` and `USAJOBS_API_KEY` environment variables, or given with `--user-agent` and `--auth-key`:

```bash
export USAJOBS_USER_AGENT="you@example.com" USAJOBS_API_KEY="..."
usajobsapi search -d '{"keyword": "data scientist", "results_per_page": 5}'

usajobsapi codelist -l hiringpaths --prettify
```

## Developer Guide

Set up a development environment with [`uv`](https://docs.astral.sh/uv/):

```bash
uv sync --all-groups
uv run prek install  # commit hooks, and Git rule checks on pushes to main and dev
uv run pytest tests
uv run ruff check
uv run ruff format
```

Tests that call the live API are marked `live` and skipped by default. To run them, create an `.env` file with values for `USAJOBS_USER_AGENT` and `USAJOBS_API_KEY`, then run `uv run pytest -m live`.

```ini
USAJOBS_USER_AGENT="email@example.com"
USAJOBS_API_KEY="...."
```

### Key Development Principles

- Keep Pydantic models exhaustive and prefer descriptive field metadata so that auto-generated docs remain informative.
- Maintain 100% passing tests, at least 80% test coverage, formatting, and linting before opening a pull request.
- Update docstrings alongside code changes to keep the generated reference accurate.

### Document Generation

Documentation is generated using [MkDocs](https://www.mkdocs.org/). The technical reference surfaces the reStructuredText style docstrings from the package's source code.

```bash
uv sync --group docs

# Run the development server
uv run mkdocs serve -f mkdocs/mkdocs.yaml
# Build the static site
uv run mkdocs build -f mkdocs/mkdocs.yaml --strict
```

## Contributing

Contributions are welcome! To get started:

1. Fork the repository and create a new branch.
2. Install development dependencies (see the [developer guide](#developer-guide)).
3. Add or update tests together with your change.
4. Run the full test, linting, and formatting suite locally.
5. Submit a pull request describing your changes and referencing any relevant issues.

For major changes, open an issue first to discuss your proposal.

## Design

The software design architecture prioritizes composability and strong typing, ensuring that it is straightforward to add/update endpoints and generate documentation from docstrings.

- **Client session management**: `USAJobsClient` wraps a configurable `requests.Session` to reuse connections and centralize authentication headers.
- **Declarative endpoints**: Each USAJOBS endpoint is expressed as a Pydantic model with nested `Params` and `Response` classes, providing validation, serialization helpers, and rich metadata for documentation.
- **Pagination helpers**: Iterators (`search_jobs_pages`/`_items`, `historic_joa_pages`/`_items` and `announcement_text_pages`/`_items`) encapsulate pagination logic and expose idiomatic Python iterators so users focus on data consumption, not page math.
- **Shared utilities**: Shared utilities handle API-specific normalization (e.g., date parsing, alias mapping) so endpoint models stay declarative and thin.

## License

Distributed under the [GNU General Public License](https://www.gnu.org/licenses/gpl-3.0.en.html), version 3 or (at your option) any later version. See [LICENSE](https://github.com/paddy74/python-usajobsapi/blob/main/LICENSE) for details.

## Contact

Questions or issues? Please open an issue on the repository's issue tracker.

<!-- Badges -->

[pypi-lnk]: https://pypi.org/p/python-usajobsapi
[pypi-img]: https://img.shields.io/pypi/v/python-usajobsapi.svg
[tests-lnk]: https://github.com/paddy74/python-usajobsapi/actions/workflows/ci.yaml
[tests-img]: https://img.shields.io/github/actions/workflow/status/paddy74/python-usajobsapi/ci.yaml?logo=github&label=tests&branch=main
[codecov-lnk]: https://codecov.io/github/paddy74/python-usajobsapi
[codecov-img]: https://codecov.io/github/paddy74/python-usajobsapi/graph/badge.svg?token=IH3MTBANTT
[codestyle-lnk]: https://docs.astral.sh/ruff
[codestyle-img]: https://img.shields.io/badge/code%20style-ruff-000000.svg
[license-lnk]: https://www.gnu.org/licenses/gpl-3.0
[license-img]: https://img.shields.io/badge/License-GPLv3-blue.svg?color=light-green&logo=gplv3&logoColor=white
