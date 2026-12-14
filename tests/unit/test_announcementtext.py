"""Unit tests for AnnouncementTextEndpoint."""

import datetime as dt
from typing import Any

from usajobsapi.endpoints.announcementtext import AnnouncementTextEndpoint
from usajobsapi.endpoints.historicjoa import HistoricJoaEndpoint


def test_params_share_historicjoa_filters() -> None:
    """Announcement Text params should serialize exactly like Historic JOA params."""

    kwargs: dict[str, Any] = {
        "hiring_agency_codes": "NV19",
        "start_position_open_date": "2024-03-01",
        "continuation_token": "abc%3D%3D",
    }

    params = AnnouncementTextEndpoint.Params(**kwargs)

    assert isinstance(params, HistoricJoaEndpoint.Params)
    assert params.to_params() == {
        "HiringAgencyCodes": "NV19",
        "StartPositionOpenDate": "2024-03-01",
        "continuationToken": "abc==",
    }


def test_item_parses_live_payload(make_announcementtext_item) -> None:
    """Items should parse the live API's key spellings and types."""

    item = AnnouncementTextEndpoint.Item.model_validate(make_announcementtext_item())

    assert item.usajobs_control_number == 778462400
    assert item.position_open_date == dt.date(2024, 3, 1)
    assert item.hiring_department_code == "NV"
    assert item.major_duties_list
    assert item.duties is None
    assert item.benefits_url and item.benefits_url.startswith("http")
    assert [c.series for c in item.job_categories] == ["0303"]


def test_item_accepts_major_duties_as_list(make_announcementtext_item) -> None:
    """`majorDutiesList` should tolerate a list, as the Job Search API returns."""

    item = AnnouncementTextEndpoint.Item.model_validate(
        make_announcementtext_item(majorDutiesList=["Duty one", "Duty two"])
    )

    assert item.major_duties_list == ["Duty one", "Duty two"]


def test_item_accepts_documented_camelcase_job_categories(
    make_announcementtext_item,
) -> None:
    """The documented `jobCategories` spelling should also parse."""

    payload = make_announcementtext_item(jobCategories=[{"series": "2210"}])
    del payload["jobcategories"]

    item = AnnouncementTextEndpoint.Item.model_validate(payload)

    assert [c.series for c in item.job_categories] == ["2210"]


def test_item_treats_null_job_categories_as_empty(make_announcementtext_item) -> None:
    """A `null` job category list, as the live API can return, parses as empty."""

    item = AnnouncementTextEndpoint.Item.model_validate(
        make_announcementtext_item(jobcategories=None)
    )

    assert item.job_categories == []


def test_response_next_token_decodes_token(
    make_announcementtext_response_payload,
) -> None:
    """The response should expose the decoded continuation token."""

    resp = AnnouncementTextEndpoint.Response.model_validate(
        make_announcementtext_response_payload(continuation_token="abc%3D%3D")
    )

    assert resp.next_token() == "abc=="
    assert len(resp.data) == 1


def test_response_without_paging(make_announcementtext_response_payload) -> None:
    """A response with `paging: null` is the last page."""

    resp = AnnouncementTextEndpoint.Response.model_validate(
        make_announcementtext_response_payload(continuation_token=None)
    )

    assert resp.paging is None
    assert resp.next_token() is None
