"""Unit tests for CodeListEndpoint."""

import datetime as dt
from typing import Any

import pytest

from usajobsapi.client import USAJobsClient
from usajobsapi.endpoints.codelist import CodeListEndpoint, CodeListName

# Payloads captured from the live API (trimmed)
_HIRING_PATHS_PAYLOAD: dict[str, Any] = {
    "CodeList": [
        {
            "ValidValue": [
                {
                    "Code": "DISABILITY",
                    "Value": "Individuals with disabilities",
                    "LastModified": "2017-06-30T08:16:59.55",
                    "IsDisabled": "No",
                },
                {
                    "Code": "LEGACY",
                    "Value": "Retired hiring path",
                    "LastModified": "2015-01-01T00:00:00",
                    "IsDisabled": "Yes",
                },
            ],
            "id": "HiringPath",
        }
    ],
    "DateGenerated": "2026-12-13T21:20:43.2483755Z",
}

_LIST_SPECIFIC_VALUES: list[dict[str, Any]] = [
    {
        "Code": "AF00",
        "Value": "Department of the Air Force Headquarters",
        "ParentCode": "AF",
        "Acronym": "AF",
        "LastModified": "2021-05-14T11:04:18.77",
        "IsDisabled": "No",
    },
    {
        "Code": "96944",
        "RefLocID": 107556,
        "City": "Kosrae Island",
        "Country": "FM",
        "LastModified": "2021-09-17T14:44:42.863",
        "IsDisabled": "No",
    },
    {
        "Code": "110010001",
        "City": "Washington",
        "CountrySubdivision": "DC",
        "Country": "US",
        "LastModified": "2021-09-17T14:41:31.487",
        "IsDisabled": "No",
        "Expansion": [
            {
                "GeoLocCode": "",
                "City": "Washington DC Metro Area",
                "CountrySubdivision": "DC",
                "Country": "US",
                "LastModified": "2012-06-03T00:00:00",
            }
        ],
    },
]


class TestPathFor:
    def test_accepts_enum_member(self) -> None:
        """Enum members map to their endpoint path."""

        assert (
            CodeListEndpoint.path_for(CodeListName.HIRING_PATHS)
            == "/api/codelist/hiringpaths"
        )

    def test_matches_case_insensitively(self) -> None:
        """Plain strings are matched case-insensitively."""

        assert (
            CodeListEndpoint.path_for(" AgencySubElements ")
            == "/api/codelist/agencysubelements"
        )

    def test_rejects_unknown_name(self) -> None:
        """Unknown names fail before a request is sent."""

        with pytest.raises(ValueError, match="Unknown code list 'bogus'"):
            CodeListEndpoint.path_for("bogus")


class TestParams:
    def test_serializes_last_modified(self) -> None:
        """`last_modified` serializes to the `lastmodified` query parameter."""

        params = CodeListEndpoint.Params(last_modified=dt.datetime(2024, 1, 2, 3, 4))

        assert params.to_params() == {"lastmodified": "2024-01-02"}

    def test_empty_by_default(self) -> None:
        """No query parameters are sent by default."""

        assert CodeListEndpoint.Params().to_params() == {}

    def test_rejects_unknown_params(self) -> None:
        """Unknown parameters are rejected."""

        with pytest.raises(ValueError):
            CodeListEndpoint.Params.model_validate({"bogus": "x"})


class TestResponse:
    def test_parses_envelope(self) -> None:
        """The shared envelope parses into typed models."""

        resp = CodeListEndpoint.Response.model_validate(_HIRING_PATHS_PAYLOAD)

        assert resp.date_generated == dt.datetime(
            2026, 12, 13, 21, 20, 43, 248375, tzinfo=dt.UTC
        )
        assert resp.code_lists[0].id == "HiringPath"
        first = resp.code_lists[0].valid_values[0]
        assert first.code == "DISABILITY"
        assert first.value == "Individuals with disabilities"
        assert first.last_modified == dt.datetime(2017, 6, 30, 8, 16, 59, 550000)
        assert first.is_disabled is False

    def test_values_filters_disabled(self) -> None:
        """`values()` returns enabled values unless asked otherwise."""

        resp = CodeListEndpoint.Response.model_validate(_HIRING_PATHS_PAYLOAD)

        assert [v.code for v in resp.values()] == ["DISABILITY"]
        assert [v.code for v in resp.values(include_disabled=True)] == [
            "DISABILITY",
            "LEGACY",
        ]

    def test_parses_list_specific_fields(self) -> None:
        """List-specific attributes populate their optional fields."""

        agency, postal, expansion = (
            CodeListEndpoint.ValidValue.model_validate(v) for v in _LIST_SPECIFIC_VALUES
        )

        assert (agency.parent_code, agency.acronym) == ("AF", "AF")
        assert postal.value is None
        assert (postal.ref_loc_id, postal.city, postal.country) == (
            107556,
            "Kosrae Island",
            "FM",
        )
        assert expansion.expansion[0].city == "Washington DC Metro Area"
        assert expansion.expansion[0].last_modified == dt.datetime(2012, 6, 3)

    def test_keeps_undocumented_fields(self) -> None:
        """Undocumented attributes are preserved as extra fields."""

        value = CodeListEndpoint.ValidValue.model_validate(
            {"Code": "X", "IsDisabled": "", "NewField": "kept"}
        )

        assert value.is_disabled is None
        assert value.model_extra == {"NewField": "kept"}


class _FakeResponse:
    """Minimal stand-in for `requests.Response`."""

    def __init__(self, payload: dict[str, Any]) -> None:
        self._payload = payload

    def json(self) -> dict[str, Any]:
        return self._payload


def test_client_codelist_sends_unauthenticated_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`USAJobsClient.codelist` GETs the list path without auth headers."""

    calls: list[tuple[Any, ...]] = []

    def fake_request(self, path, params, add_auth=False):
        calls.append((path, params, add_auth))
        return _FakeResponse(_HIRING_PATHS_PAYLOAD)

    monkeypatch.setattr(USAJobsClient, "_request", fake_request)

    resp = USAJobsClient().codelist("hiringpaths", last_modified="2017-01-01")

    assert calls == [
        ("/api/codelist/hiringpaths", {"lastmodified": "2017-01-01"}, False)
    ]
    assert resp.values()[0].code == "DISABILITY"


def test_client_codelist_rejects_unknown_name_without_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An unknown list name raises before any request is made."""

    def fail_request(*_: Any, **__: Any) -> None:
        raise AssertionError("no request expected")

    monkeypatch.setattr(USAJobsClient, "_request", fail_request)

    with pytest.raises(ValueError, match="Unknown code list"):
        USAJobsClient().codelist("bogus")


def test_params_accept_api_name() -> None:
    """`last_modified` also accepts the API's `lastmodified` name."""

    params = CodeListEndpoint.Params.model_validate({"lastmodified": "2017-01-01"})

    assert params.to_params() == {"lastmodified": "2017-01-01"}
