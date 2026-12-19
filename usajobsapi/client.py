"""
Wrapper for the USAJOBS REST API.

Use the high-level client to manage authentication headers and make strongly typed requests to individual endpoints. The models documented below are auto-generated from the runtime code so every parameter, default, and helper stays in sync with the library.

To execute a query, pair the [`USAJobsClient`][usajobsapi.client.USAJobsClient] with any of the endpoint payload models provided in the [`endpoints` module][usajobsapi.endpoints], such as [`SearchEndpoint.Params`][usajobsapi.endpoints.search.SearchEndpoint.Params].
"""

import warnings
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any, Protocol

import requests

from usajobsapi.endpoints import (
    AnnouncementTextEndpoint,
    CodeListEndpoint,
    CodeListName,
    HistoricJoaEndpoint,
    SearchEndpoint,
)

# Warnings point past this package's frames, at the caller's own code
_WARNING_SKIP_PREFIXES = (str(Path(__file__).parent),)

# The Job Search API returns at most this many results for one query, and reports at most this many as its total
SEARCH_RESULT_LIMIT = 10_000


class _TokenPagedResponse(Protocol):
    """A response page that exposes a continuation token for the next page."""

    def next_token(self) -> str | None: ...


def _paginate_by_token[R: _TokenPagedResponse](
    fetch: Callable[..., R], label: str, kwargs: dict[str, Any]
) -> Iterator[R]:
    """Yield response pages from `fetch`, following continuation tokens.

    :param fetch: Function that queries a single page from keyword arguments.
    :param label: Endpoint name used in error messages.
    :param kwargs: Query parameters; a `continuation_token` (or `continuationToken`) resumes from that page.
    :raises RuntimeError: On a duplicate continuation token.
    :yield: The response object for each page.
    """

    # Get the token by object name or alias name
    token = kwargs.pop("continuationToken", kwargs.pop("continuation_token", None))

    seen_tokens: set[str] = set()
    if token:
        seen_tokens.add(token)

    while True:
        call_kwargs = dict(kwargs)
        if token:
            call_kwargs["continuation_token"] = token

        resp = fetch(**call_kwargs)

        next_token = resp.next_token()
        # Handle duplicate tokens
        if next_token and next_token in seen_tokens:
            raise RuntimeError(
                f"{label} pagination returned duplicate continuation token '{next_token}'"
            )

        yield resp

        # If more pages
        if not next_token:
            break

        seen_tokens.add(next_token)
        token = next_token


def _reached_search_result_limit(
    page: int, results_per_page: int, total: int | None
) -> bool:
    """Return whether `page` reaches the Job Search result limit, warning if results may be cut off.

    The API caps its reported total at the limit, so a total at the limit means at least that many results matched.

    :param page: The page just fetched.
    :param results_per_page: Results per page.
    :param total: Total results the API reported, if any.
    :return: True if no further page can be requested.
    """

    if page * results_per_page < SEARCH_RESULT_LIMIT:
        return False
    if total is None or total >= SEARCH_RESULT_LIMIT:
        warnings.warn(
            f"Job Search stopped at the API's limit of {SEARCH_RESULT_LIMIT} results per query; "
            "more may match. Narrow the search to get the rest.",
            UserWarning,
            skip_file_prefixes=_WARNING_SKIP_PREFIXES,
        )
    return True


class USAJobsClient:
    """Represents a client connection to the USAJOBS REST API."""

    def __init__(
        self,
        url: str = "https://data.usajobs.gov",
        ssl_verify: bool = True,
        timeout: float | None = 60,
        auth_user: str | None = None,
        auth_key: str | None = None,
        session: requests.Session | None = None,
    ) -> None:
        """
        :param url: The URL of the USAJOBS REST API server, defaults to "https://data.usajobs.gov"
        :param ssl_verify: Whether SSL certificates should be validated, defaults to True
        :param timeout: Timeout to use for requests to the USA JOBS REST API, defaults to 60s
        :param auth_user: Email address associated with the API key, defaults to None
        :param auth_key: API key used for the Job Search API, defaults to None
        :param session: Session to reuse for HTTP connections, defaults to None
        """
        self._url = url

        # Timeout to use for requests to the server
        self.timeout = timeout

        # Whether SSL certificates should be validated
        self.ssl_verify = ssl_verify

        # Headers used for the Job Search API
        self.headers = {
            "User-Agent": auth_user,
            "Authorization-Key": auth_key,
        }

        self._session = session or requests.Session()

    def _build_url(self, path: str) -> str:
        """Returns the full URL from the given path.

        If the path is already a URL, return it unchanged. If it is a path, append it to the stored base URL.

        :param path: A URL path.
        :type path: str
        :return: The full URL with the given path.
        :rtype: str
        """
        if path.startswith("http://") or path.startswith("https://"):
            return path
        return f"{self._url}{path}"

    def __enter__(self) -> USAJobsClient:
        """Use the client as a context manager that closes its session on exit."""
        return self

    def __exit__(self, *exc_info: object) -> None:
        """Close the session on leaving the `with` block."""
        self.close()

    def close(self) -> None:
        """Close the underlying HTTP session and its pooled connections."""
        self._session.close()

    def _request(
        self, path: str, params: dict[str, str], add_auth: bool = False
    ) -> requests.Response:
        """Send a GET request, the only method the USAJOBS REST API uses.

        :param path: Request URL
        :type path: str
        :param params: Request query parameters
        :type params: dict[str, str]
        :param add_auth: If true, includes the stored authentication headers with the request, defaults to False
        :type add_auth: bool, optional
        :raises ValueError: If `add_auth` is set but `auth_user` or `auth_key` was not provided.
        :return: Request response
        :rtype: requests.Response
        """
        if add_auth and not (
            self.headers.get("User-Agent") and self.headers.get("Authorization-Key")
        ):
            raise ValueError(
                "This endpoint requires authentication: provide both auth_user (the email registered with USAJOBS) and auth_key (your API key)."
            )

        url = self._build_url(path)
        headers = (
            {key: value for key, value in self.headers.items() if value}
            if add_auth
            else {}
        )

        # Send the request
        resp = self._session.get(
            url,
            params=params,
            headers=headers,
            timeout=self.timeout,
            verify=self.ssl_verify,
        )
        resp.raise_for_status()
        return resp

    def announcement_text(self, **kwargs) -> AnnouncementTextEndpoint.Response:
        """Query the [Announcement Text API](https://developer.usajobs.gov/api-reference/get-api-announcementtext).

        This endpoint needs no credentials.

        :return: Deserialized announcement text response
        :rtype: AnnouncementTextEndpoint.Response
        """
        params = AnnouncementTextEndpoint.Params(**kwargs)
        resp = self._request(
            AnnouncementTextEndpoint.PATH,
            params.to_params(),
        )
        return AnnouncementTextEndpoint.Response.model_validate(resp.json())

    def announcement_text_pages(
        self, **kwargs
    ) -> Iterator[AnnouncementTextEndpoint.Response]:
        """Yield Announcement Text pages, following continuation tokens.

        This can handle fresh requests or continue from a response page with a continuation token.

        :raises RuntimeError: On a duplicate continuation token.
        :yield: The response object for the given continuation token.
        :rtype: Iterator[AnnouncementTextEndpoint.Response]
        """
        yield from _paginate_by_token(
            self.announcement_text, "Announcement Text", kwargs
        )

    def announcement_text_items(
        self, **kwargs
    ) -> Iterator[AnnouncementTextEndpoint.Item]:
        """Yield Announcement Text items, following continuation tokens.

        This can handle fresh requests or continue from a response page with a continuation token.

        :raises RuntimeError: On a duplicate continuation token.
        :yield: The response item.
        :rtype: Iterator[AnnouncementTextEndpoint.Item]
        """
        for resp in self.announcement_text_pages(**kwargs):
            yield from resp.data

    def codelist(
        self, name: CodeListName | str, /, **kwargs
    ) -> CodeListEndpoint.Response:
        """Query a [Code List API](https://developer.usajobs.gov/api-reference/code-lists) endpoint.

        This endpoint needs no credentials.

        :param name: The code list to query, such as `CodeListName.HIRING_PATHS` or `"hiringpaths"`.
        :raises ValueError: If `name` is not a documented code list or the parameters are invalid.
        :return: The values of the requested code list.
        :rtype: CodeListEndpoint.Response
        """
        path = CodeListEndpoint.path_for(name)
        params = CodeListEndpoint.Params(**kwargs)
        resp = self._request(
            path,
            params.to_params(),
        )
        return CodeListEndpoint.Response.model_validate(resp.json())

    def search_jobs(self, **kwargs) -> SearchEndpoint.Response:
        """Query the [Job Search API](https://developer.usajobs.gov/api-reference/get-api-search).

        This endpoint requires `auth_user` and `auth_key`.

        :return: Active job listings matching the search criteria.
        :rtype: SearchEndpoint.Response
        """
        params = SearchEndpoint.Params(**kwargs)
        resp = self._request(
            SearchEndpoint.PATH,
            params.to_params(),
            add_auth=True,
        )
        return SearchEndpoint.Response.model_validate(resp.json())

    def search_jobs_pages(self, **kwargs) -> Iterator[SearchEndpoint.Response]:
        """Yield Job Search pages, paginating to the next page.

        This can handle fresh requests or continue requests from a given page number. The API returns at most
        `SEARCH_RESULT_LIMIT` (10,000) results for one query and reports at most that many as the total, so paging
        stops there, with a `UserWarning` that more results may match. A search matching exactly 10,000 results
        also warns, as the API cannot tell it apart from a larger one.

        :raises ValueError: If the starting page lies wholly past that limit.

        :yield: The response object for the given page number.
        :rtype: Iterator[SearchEndpoint.Response]
        """

        # Get page parameters by object name or alias
        page_number: int | None = kwargs.pop("page", kwargs.pop("Page", None))
        results_per_page = kwargs.pop(
            "results_per_page", kwargs.pop("ResultsPerPage", None)
        )

        # If not provided, then start at the first page
        current_page: int = page_number or 1
        if (
            results_per_page
            and (current_page - 1) * results_per_page >= SEARCH_RESULT_LIMIT
        ):
            raise ValueError(
                f"Page {current_page} starts past the Job Search API's limit of "
                f"{SEARCH_RESULT_LIMIT} results per query."
            )

        while True:
            call_kwargs = kwargs
            call_kwargs["page"] = current_page

            # results_per_page may not exist for the first loop iteration
            if results_per_page:
                call_kwargs["results_per_page"] = results_per_page

            # Query for the response object
            resp = self.search_jobs(**call_kwargs)
            yield resp

            # Break if no search_result object exists
            search_result = resp.search_result
            if not search_result:
                break

            # Break if there are no search_result.items
            page_results_count = search_result.result_count or len(search_result.items)
            if page_results_count <= 0:
                break

            # results_per_page may not exist for the first loop iteration
            # so set it to the length of the returned search_result.items
            if results_per_page is None:
                results_per_page = page_results_count

            # Break at the result limit first, which warns when results may be cut off
            total_result_count = search_result.result_total
            if _reached_search_result_limit(
                current_page, results_per_page, total_result_count
            ):
                break

            # Break if there are no more pages
            if (
                total_result_count
                and current_page * results_per_page >= total_result_count
            ):
                break

            # Break if the page is shorter than results_per_page
            if page_results_count < results_per_page:
                break

            current_page += 1

    def search_jobs_items(self, **kwargs) -> Iterator[SearchEndpoint.JOAItem]:
        """Yield Job Search job items, handling pagination as needed.

        :yield: The job summary item.
        :rtype: Iterator[SearchEndpoint.JOAItem]
        """
        for resp in self.search_jobs_pages(**kwargs):
            yield from resp.jobs()

    def historic_joa(self, **kwargs) -> HistoricJoaEndpoint.Response:
        """Query the [Historic JOAs API](https://developer.usajobs.gov/api-reference/get-api-historicjoa).

        This endpoint needs no credentials.

        :return: Deserialized historic job announcement response
        :rtype: HistoricJoaEndpoint.Response
        """
        params = HistoricJoaEndpoint.Params(**kwargs)
        resp = self._request(
            HistoricJoaEndpoint.PATH,
            params.to_params(),
        )
        return HistoricJoaEndpoint.Response.model_validate(resp.json())

    def historic_joa_pages(self, **kwargs) -> Iterator[HistoricJoaEndpoint.Response]:
        """Yield Historic JOA pages, following continuation tokens.

        This can handle fresh requests or continue from a response page with a continuation token.

        :raises RuntimeError: On a duplicate continuation token.
        :yield: The response object for the given continuation token.
        :rtype: Iterator[HistoricJoaEndpoint.Response]
        """
        yield from _paginate_by_token(self.historic_joa, "Historic JOA", kwargs)

    def historic_joa_items(self, **kwargs) -> Iterator[HistoricJoaEndpoint.Item]:
        """Yield Historic JOA items, following continuation tokens.

        This can handle fresh requests or continue from a response page with a continuation token.

        :raises RuntimeError: On a duplicate continuation token.
        :yield: The response item.
        :rtype: Iterator[HistoricJoaEndpoint.Item]
        """
        for resp in self.historic_joa_pages(**kwargs):
            yield from resp.data
