"""Unit tests for USAJobsClient."""

import pytest

from usajobsapi.client import SEARCH_RESULT_LIMIT, USAJobsClient
from usajobsapi.endpoints.announcementtext import AnnouncementTextEndpoint
from usajobsapi.endpoints.historicjoa import HistoricJoaEndpoint
from usajobsapi.endpoints.search import SearchEndpoint

# test search_jobs_pages
# ---


def test_search_jobs_pages_yields_pages(
    monkeypatch: pytest.MonkeyPatch,
    make_search_response_payload,
    make_search_result_item,
) -> None:
    """Ensure search_jobs_pages iterates pages based on total counts."""

    responses = [
        SearchEndpoint.Response.model_validate(
            make_search_response_payload(
                items=[
                    make_search_result_item(matched_object_id=1),
                    make_search_result_item(matched_object_id=2),
                ],
                count=2,
                total=5,
            )
        ),
        SearchEndpoint.Response.model_validate(
            make_search_response_payload(
                items=[
                    make_search_result_item(matched_object_id=3),
                    make_search_result_item(matched_object_id=4),
                ],
                count=2,
                total=5,
            )
        ),
        SearchEndpoint.Response.model_validate(
            make_search_response_payload(
                items=[make_search_result_item(matched_object_id=5)],
                count=1,
                total=5,
            )
        ),
    ]

    captured_kwargs: list[dict[str, object]] = []

    def fake_search(self, **call_kwargs):
        captured_kwargs.append(call_kwargs)
        return responses.pop(0)

    monkeypatch.setattr(USAJobsClient, "search_jobs", fake_search)

    client = USAJobsClient()
    pages = list(client.search_jobs_pages(keyword="engineer", results_per_page=2))

    assert len(pages) == 3
    assert [call["page"] for call in captured_kwargs] == [1, 2, 3]
    assert all(call["results_per_page"] == 2 for call in captured_kwargs)


def test_search_jobs_pages_handles_missing_total(
    monkeypatch: pytest.MonkeyPatch,
    make_search_response_payload,
    make_search_result_item,
) -> None:
    """Continue until a short page is returned when total counts are absent."""

    first_page = SearchEndpoint.Response.model_validate(
        make_search_response_payload(
            items=[
                make_search_result_item(matched_object_id=1),
                make_search_result_item(matched_object_id=2),
            ],
            count=2,
            include_total=False,
        )
    )
    final_page = SearchEndpoint.Response.model_validate(
        make_search_response_payload(
            items=[make_search_result_item(matched_object_id=3)],
            count=1,
        )
    )

    responses = [first_page, final_page]
    captured_kwargs: list[dict[str, object]] = []

    def fake_search(self, **call_kwargs):
        captured_kwargs.append(call_kwargs)
        return responses.pop(0)

    monkeypatch.setattr(USAJobsClient, "search_jobs", fake_search)

    client = USAJobsClient()
    pages = list(client.search_jobs_pages(keyword="space"))

    assert len(pages) == 2
    assert [call["page"] for call in captured_kwargs] == [1, 2]
    assert "results_per_page" not in captured_kwargs[0]
    assert captured_kwargs[1]["results_per_page"] == 2


def test_search_jobs_pages_breaks_on_empty_results(
    monkeypatch: pytest.MonkeyPatch,
    make_search_response_payload,
) -> None:
    """Stop pagination when a page returns no results."""

    empty_page = SearchEndpoint.Response.model_validate(
        make_search_response_payload(items=[], count=0, include_total=False)
    )

    def fake_search(self, **_):
        return empty_page

    monkeypatch.setattr(USAJobsClient, "search_jobs", fake_search)

    client = USAJobsClient()
    pages = list(client.search_jobs_pages(keyword="empty"))

    assert len(pages) == 1


# test search_jobs_items
# ---


def test_search_jobs_items_yields_jobs(
    monkeypatch: pytest.MonkeyPatch,
    make_search_response_payload,
    make_search_result_item,
) -> None:
    """Ensure search_jobs_items yields summaries across pages."""

    client = USAJobsClient()

    payloads = [
        make_search_response_payload(
            items=[
                make_search_result_item(matched_object_id=1),
                make_search_result_item(matched_object_id=2),
            ],
            count=2,
            total=3,
            page=1,
            results_per_page=2,
        ),
        make_search_response_payload(
            items=[make_search_result_item(matched_object_id=3)],
            count=1,
            total=3,
            page=2,
            results_per_page=2,
        ),
    ]

    def fake_search_jobs(self, **_):
        return SearchEndpoint.Response.model_validate(payloads.pop(0))

    monkeypatch.setattr(USAJobsClient, "search_jobs", fake_search_jobs)

    summaries = list(client.search_jobs_items(results_per_page=2))

    assert [summary.id for summary in summaries] == [1, 2, 3]


# test historic_joa_pages
# ---


def test_historic_joa_pages_yields_pages(
    monkeypatch: pytest.MonkeyPatch,
    make_historicjoa_response_payload,
) -> None:
    """Ensure historic_joa_pages yields pages while forwarding continuation tokens."""

    responses = [
        HistoricJoaEndpoint.Response.model_validate(
            make_historicjoa_response_payload()
        ),
        HistoricJoaEndpoint.Response.model_validate(
            make_historicjoa_response_payload(
                continuation_token=None,
                items=[],
                next_url=None,
            )
        ),
    ]
    captured_kwargs: list[dict[str, object]] = []

    def fake_historic_joa(self, **call_kwargs):
        captured_kwargs.append(call_kwargs)
        return responses.pop(0)

    monkeypatch.setattr(USAJobsClient, "historic_joa", fake_historic_joa)

    client = USAJobsClient()

    pages = list(
        client.historic_joa_pages(
            hiring_agency_codes="NASA", continuation_token="INITIALTOKEN"
        )
    )

    assert len(pages) == 2
    assert pages[0].next_token() == "NEXTTOKEN"
    assert pages[1].next_token() is None
    assert captured_kwargs == [
        {"hiring_agency_codes": "NASA", "continuation_token": "INITIALTOKEN"},
        {"hiring_agency_codes": "NASA", "continuation_token": "NEXTTOKEN"},
    ]


def test_historic_joa_pages_duplicate_token(
    monkeypatch: pytest.MonkeyPatch,
    make_historicjoa_response_payload,
) -> None:
    """Duplicate continuation tokens should raise to avoid infinite loops."""

    first_response = HistoricJoaEndpoint.Response.model_validate(
        make_historicjoa_response_payload()
    )
    responses = [
        first_response,
        HistoricJoaEndpoint.Response.model_validate(
            make_historicjoa_response_payload(
                continuation_token=first_response.next_token()
            )
        ),
    ]

    def fake_historic_joa(self, **_):
        return responses.pop(0)

    monkeypatch.setattr(USAJobsClient, "historic_joa", fake_historic_joa)

    client = USAJobsClient()
    iterator = client.historic_joa_pages()

    assert next(iterator)
    with pytest.raises(RuntimeError, match="duplicate continuation token"):
        next(iterator)


# test historic_joa_items
# ---


def test_historic_joa_items_yields_items_across_pages(
    monkeypatch: pytest.MonkeyPatch,
    make_historicjoa_response_payload,
    make_historicjoa_item,
) -> None:
    """Ensure historic_joa_items yields items and follows continuation tokens."""

    client = USAJobsClient()

    first_page = make_historicjoa_response_payload(continuation_token="TOKEN2")
    second_page = make_historicjoa_response_payload(
        items=[
            make_historicjoa_item(
                base=0,
                usajobsControlNumber=111222333,
                hiringAgencyCode="GSA",
                hiringAgencyName="General Services Administration",
                hiringDepartmentCode="GSA",
                hiringDepartmentName="General Services Administration",
                positionTitle="Systems Analyst",
            )
        ],
        continuation_token=None,
        total_count=3,
        page_size=1,
        next_url=None,
    )

    responses = [first_page, second_page]
    calls: list[dict[str, object]] = []

    def fake_historic(**call_kwargs):
        calls.append(call_kwargs)
        return HistoricJoaEndpoint.Response.model_validate(responses.pop(0))

    monkeypatch.setattr(client, "historic_joa", fake_historic)

    items = list(client.historic_joa_items(hiring_agency_codes="NASA"))

    assert [item.usajobs_control_number for item in items] == [
        123456789,
        987654321,
        111222333,
    ]
    assert len(calls) == 2
    assert "continuation_token" not in calls[0]
    assert calls[1]["continuation_token"] == "TOKEN2"


def test_historic_joa_items_respects_initial_token(
    monkeypatch: pytest.MonkeyPatch,
    make_historicjoa_response_payload,
) -> None:
    """Ensure historic_joa_items uses the supplied initial continuation token."""

    client = USAJobsClient()

    payload = make_historicjoa_response_payload(continuation_token=None)
    calls: list[dict[str, object]] = []

    def fake_historic(**call_kwargs):
        calls.append(call_kwargs)
        return HistoricJoaEndpoint.Response.model_validate(payload)

    monkeypatch.setattr(client, "historic_joa", fake_historic)

    items = list(client.historic_joa_items(continuation_token="SEED"))

    assert len(items) == len(payload["data"])
    assert calls[0]["continuation_token"] == "SEED"


# test authentication
# ---


@pytest.mark.parametrize(
    ("auth_user", "auth_key"),
    [(None, None), ("name@example.com", None), (None, "KEY"), ("", "KEY")],
)
def test_search_jobs_requires_credentials(
    monkeypatch: pytest.MonkeyPatch, auth_user: str | None, auth_key: str | None
) -> None:
    """Searching without both credentials fails before any request is sent."""

    client = USAJobsClient(auth_user=auth_user, auth_key=auth_key)

    def fail_request(*_, **__):
        raise AssertionError("no request should be sent")

    monkeypatch.setattr(client._session, "get", fail_request)

    with pytest.raises(ValueError, match="requires authentication"):
        client.search_jobs(keyword="engineer")


def test_historic_joa_does_not_require_credentials(
    monkeypatch: pytest.MonkeyPatch, historicjoa_response_payload
) -> None:
    """Unauthenticated endpoints send no auth headers and need no credentials."""

    client = USAJobsClient()
    sent: dict[str, object] = {}

    class FakeResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, object]:
            return historicjoa_response_payload

    def fake_request(url, params=None, headers=None, **kwargs):
        sent["headers"] = headers
        return FakeResponse()

    monkeypatch.setattr(client._session, "get", fake_request)

    response = client.historic_joa(hiring_agency_codes="NASA")

    assert response.data
    assert sent["headers"] == {}


def test_historic_joa_items_duplicate_token(
    monkeypatch: pytest.MonkeyPatch,
    make_historicjoa_response_payload,
) -> None:
    """historic_joa_items shares the pages loop, so duplicate tokens also raise."""

    first_response = HistoricJoaEndpoint.Response.model_validate(
        make_historicjoa_response_payload()
    )
    responses = [
        first_response,
        HistoricJoaEndpoint.Response.model_validate(
            make_historicjoa_response_payload(
                continuation_token=first_response.next_token()
            )
        ),
    ]

    monkeypatch.setattr(
        USAJobsClient, "historic_joa", lambda self, **_: responses.pop(0)
    )

    with pytest.raises(RuntimeError, match="duplicate continuation token"):
        list(USAJobsClient().historic_joa_items())


# test announcement_text
# ---


class _FakeResponse:
    """Minimal stand-in for `requests.Response`."""

    def __init__(self, payload: dict) -> None:
        self._payload = payload

    def json(self) -> dict:
        return self._payload


def test_announcement_text_sends_unauthenticated_request(
    monkeypatch: pytest.MonkeyPatch,
    make_announcementtext_response_payload,
) -> None:
    """announcement_text should GET the endpoint path without auth headers."""

    calls: list[tuple] = []

    def fake_request(self, path, params, add_auth=False):
        calls.append((path, params, add_auth))
        return _FakeResponse(make_announcementtext_response_payload())

    monkeypatch.setattr(USAJobsClient, "_request", fake_request)

    resp = USAJobsClient().announcement_text(usajobs_control_numbers="778462400")

    assert calls == [
        (
            "/api/historicjoa/announcementtext",
            {"USAJOBSControlNumbers": "778462400"},
            False,
        )
    ]
    assert isinstance(resp, AnnouncementTextEndpoint.Response)
    assert resp.data[0].usajobs_control_number == 778462400


def test_announcement_text_items_follow_continuation_tokens(
    monkeypatch: pytest.MonkeyPatch,
    make_announcementtext_response_payload,
    make_announcementtext_item,
) -> None:
    """announcement_text_items should yield items across pages."""

    responses = [
        AnnouncementTextEndpoint.Response.model_validate(
            make_announcementtext_response_payload(continuation_token="TOKEN2")
        ),
        AnnouncementTextEndpoint.Response.model_validate(
            make_announcementtext_response_payload(
                items=[make_announcementtext_item(usajobsControlNumber=2)],
                continuation_token=None,
            )
        ),
    ]
    captured: list[dict[str, object]] = []

    def fake_announcement_text(**call_kwargs):
        captured.append(call_kwargs)
        return responses.pop(0)

    client = USAJobsClient()
    monkeypatch.setattr(client, "announcement_text", fake_announcement_text)

    items = list(client.announcement_text_items(hiring_agency_codes="NV19"))

    assert [i.usajobs_control_number for i in items] == [778462400, 2]
    assert captured == [
        {"hiring_agency_codes": "NV19"},
        {"hiring_agency_codes": "NV19", "continuation_token": "TOKEN2"},
    ]


def test_announcement_text_pages_duplicate_token(
    monkeypatch: pytest.MonkeyPatch,
    make_announcementtext_response_payload,
) -> None:
    """Duplicate continuation tokens should raise with the endpoint name."""

    def fake_announcement_text(**_):
        return AnnouncementTextEndpoint.Response.model_validate(
            make_announcementtext_response_payload(continuation_token="SAME")
        )

    client = USAJobsClient()
    monkeypatch.setattr(client, "announcement_text", fake_announcement_text)
    iterator = client.announcement_text_pages()

    assert next(iterator)
    with pytest.raises(RuntimeError, match="Announcement Text pagination"):
        next(iterator)


@pytest.mark.parametrize(
    ("method", "args", "kwargs"),
    [
        ("historic_joa", (), {"hiring_agency_codes": "NASA"}),
        ("announcement_text", (), {"hiring_agency_codes": "NASA"}),
        ("codelist", ("hiringpaths",), {}),
    ],
)
def test_unauthenticated_endpoints_never_send_credentials(
    monkeypatch: pytest.MonkeyPatch, method: str, args: tuple, kwargs: dict
) -> None:
    """Endpoints that need no credentials do not send configured ones either."""

    client = USAJobsClient(auth_user="name@example.com", auth_key="SECRET")
    sent: dict[str, object] = {}

    class FakeResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, object]:
            return {}

    def fake_request(url, params=None, headers=None, **kwargs):
        sent["headers"] = headers
        return FakeResponse()

    monkeypatch.setattr(client._session, "get", fake_request)

    getattr(client, method)(*args, **kwargs)

    assert sent["headers"] == {}


def test_search_jobs_pages_stops_at_result_limit(
    monkeypatch: pytest.MonkeyPatch,
    make_search_response_payload,
    make_search_result_item,
) -> None:
    """Paging stops at the API's 10,000-result limit and warns about the rest."""

    def fake_search(self, **call_kwargs):
        return SearchEndpoint.Response.model_validate(
            make_search_response_payload(
                items=[make_search_result_item(matched_object_id=call_kwargs["page"])],
                count=500,
                total=25_000,
            )
        )

    monkeypatch.setattr(USAJobsClient, "search_jobs", fake_search)

    client = USAJobsClient()
    with pytest.warns(UserWarning, match="limit of 10000 results"):
        pages = list(client.search_jobs_pages(keyword="x", results_per_page=500))

    assert len(pages) == SEARCH_RESULT_LIMIT // 500


def test_search_jobs_pages_warns_at_capped_total(
    monkeypatch: pytest.MonkeyPatch,
    make_search_response_payload,
    make_search_result_item,
) -> None:
    """A total of exactly 10,000, the API's cap, warns that more may match."""

    def fake_search(self, **call_kwargs):
        return SearchEndpoint.Response.model_validate(
            make_search_response_payload(
                items=[make_search_result_item(matched_object_id=call_kwargs["page"])],
                count=500,
                total=SEARCH_RESULT_LIMIT,
            )
        )

    monkeypatch.setattr(USAJobsClient, "search_jobs", fake_search)

    with pytest.warns(UserWarning, match="more may match"):
        pages = list(
            USAJobsClient().search_jobs_pages(keyword="x", results_per_page=500)
        )

    assert len(pages) == SEARCH_RESULT_LIMIT // 500


def test_search_jobs_pages_no_warning_below_limit(
    monkeypatch: pytest.MonkeyPatch,
    recwarn: pytest.WarningsRecorder,
    make_search_response_payload,
    make_search_result_item,
) -> None:
    """A total under the limit whose last page reaches it does not warn."""

    def fake_search(self, **call_kwargs):
        return SearchEndpoint.Response.model_validate(
            make_search_response_payload(
                items=[make_search_result_item(matched_object_id=call_kwargs["page"])],
                count=500,
                total=9_800,
            )
        )

    monkeypatch.setattr(USAJobsClient, "search_jobs", fake_search)

    pages = list(USAJobsClient().search_jobs_pages(keyword="x", results_per_page=500))

    assert len(pages) == 20
    assert not [w for w in recwarn if issubclass(w.category, UserWarning)]


@pytest.mark.parametrize(
    ("start_page", "per_page", "expected_pages"),
    [(15, 500, 6), (1, 300, 34)],
)
def test_search_jobs_pages_limit_with_offset_or_uneven_page_size(
    monkeypatch: pytest.MonkeyPatch,
    make_search_response_payload,
    make_search_result_item,
    start_page: int,
    per_page: int,
    expected_pages: int,
) -> None:
    """The limit holds for a later start page and a page size that does not divide it."""

    def fake_search(self, **call_kwargs):
        return SearchEndpoint.Response.model_validate(
            make_search_response_payload(
                items=[make_search_result_item(matched_object_id=call_kwargs["page"])],
                count=per_page,
                total=25_000,
            )
        )

    monkeypatch.setattr(USAJobsClient, "search_jobs", fake_search)

    with pytest.warns(UserWarning):
        pages = list(
            USAJobsClient().search_jobs_pages(
                keyword="x", page=start_page, results_per_page=per_page
            )
        )

    assert len(pages) == expected_pages


def test_search_jobs_pages_rejects_start_past_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A starting page wholly past the limit fails before any request."""

    def fail_search(self, **call_kwargs):
        raise AssertionError("no request should be sent")

    monkeypatch.setattr(USAJobsClient, "search_jobs", fail_search)

    with pytest.raises(ValueError, match="past the Job Search API's limit"):
        next(USAJobsClient().search_jobs_pages(page=21, results_per_page=500))


@pytest.mark.parametrize("ssl_verify", [True, False])
def test_request_passes_ssl_verify(
    monkeypatch: pytest.MonkeyPatch, ssl_verify: bool
) -> None:
    """The client's `ssl_verify` setting reaches the HTTP request."""

    client = USAJobsClient(ssl_verify=ssl_verify)
    sent: dict[str, object] = {}

    class FakeResponse:
        def raise_for_status(self) -> None:
            return None

    def fake_request(url, **kwargs):
        sent.update(kwargs)
        return FakeResponse()

    monkeypatch.setattr(client._session, "get", fake_request)

    client._request("/api/codelist/hiringpaths", params={}, add_auth=False)

    assert sent["verify"] is ssl_verify


def test_client_context_manager_closes_session() -> None:
    """Leaving a `with` block closes the client's HTTP session."""

    class FakeSession:
        closed = False

        def close(self) -> None:
            self.closed = True

    session = FakeSession()
    with USAJobsClient(session=session) as client:  # pyright: ignore[reportArgumentType]
        assert isinstance(client, USAJobsClient)

    assert session.closed
