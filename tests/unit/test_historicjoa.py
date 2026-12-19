"""Unit tests for HistoricJoaEndpoint."""

import datetime as dt

import pytest

from usajobsapi.endpoints.historicjoa import HistoricJoaEndpoint


def test_params_to_params_serializes_aliases(historicjoa_params_kwargs) -> None:
    """Validate Params.to_params uses USAJOBS aliases and formatting."""

    params = HistoricJoaEndpoint.Params(**historicjoa_params_kwargs)

    assert isinstance(params.start_position_open_date, dt.date)
    assert isinstance(params.end_position_open_date, dt.date)
    assert isinstance(params.start_position_close_date, dt.date)
    assert isinstance(params.end_position_close_date, dt.date)

    serialized = params.to_params()

    expected = {
        "HiringAgencyCodes": "AGENCY1",
        "HiringDepartmentCodes": "DEPT1",
        "PositionSeries": "2210",
        "AnnouncementNumbers": "23-ABC",
        "USAJOBSControlNumbers": "1234567",
        "StartPositionOpenDate": "2020-01-01",
        "EndPositionOpenDate": "2020-12-31",
        "StartPositionCloseDate": "2021-01-01",
        "EndPositionCloseDate": "2021-12-31",
        "continuationToken": "token123",
    }

    assert serialized == expected


def test_params_to_params_accepts_datetime_for_start_open_date(
    historicjoa_params_kwargs,
) -> None:
    """Ensure start_position_open_date accepts datetime instances."""

    kwargs = historicjoa_params_kwargs.copy()
    kwargs["start_position_open_date"] = dt.datetime(2020, 1, 1, 8, 30)

    params = HistoricJoaEndpoint.Params(**kwargs)

    assert isinstance(params.start_position_open_date, dt.date)

    serialized = params.to_params()

    assert serialized["StartPositionOpenDate"] == "2020-01-01"


def test_params_to_params_rejects_time_for_start_open_date(
    historicjoa_params_kwargs,
) -> None:
    """Ensure start_position_open_date rejects time-only values."""

    kwargs = historicjoa_params_kwargs.copy()
    kwargs["start_position_open_date"] = dt.time(8, 45, 15)

    with pytest.raises(TypeError):
        HistoricJoaEndpoint.Params(**kwargs)


def test_params_to_params_rejects_bad_string_format(historicjoa_params_kwargs) -> None:
    """Ensure invalid date strings are rejected with a ValueError."""

    kwargs = historicjoa_params_kwargs.copy()
    kwargs["start_position_open_date"] = "01-01-2020"

    with pytest.raises(ValueError):
        HistoricJoaEndpoint.Params(**kwargs)


def test_params_to_params_omits_none_fields(historicjoa_params_kwargs) -> None:
    """Ensure Params.to_params excludes unset or None-valued fields."""

    kwargs = historicjoa_params_kwargs.copy()
    for optional in (
        "hiring_department_codes",
        "announcement_numbers",
        "continuation_token",
    ):
        kwargs[optional] = None

    params = HistoricJoaEndpoint.Params(**kwargs)

    assert params.start_position_open_date is None or isinstance(
        params.start_position_open_date, dt.date
    )

    serialized = params.to_params()

    assert "HiringDepartmentCodes" not in serialized
    assert "AnnouncementNumbers" not in serialized
    assert "continuationToken" not in serialized
    assert serialized["HiringAgencyCodes"] == "AGENCY1"


def test_item_model_parses_response_payload(historicjoa_response_payload) -> None:
    """Confirm Item model accepts serialized payload dictionaries."""

    payload = historicjoa_response_payload["data"][0]

    item = HistoricJoaEndpoint.Item.model_validate(payload)

    assert item.usajobs_control_number == 123456789
    assert item.hiring_agency_code == "NASA"
    assert item.hiring_agency_name == "National Aeronautics and Space Administration"
    assert item.hiring_department_code == "NAT"
    assert item.hiring_department_name == "Department of Science"
    assert item.agency_level == 2
    assert item.appointment_type == "Permanent"
    assert item.position_title == "Data Scientist"
    assert item.position_open_date == dt.date(2020, 1, 1)
    assert item.position_close_date == dt.date(2020, 2, 1)
    assert item.minimum_salary == 90000.0
    assert item.maximum_salary == 120000.0
    assert item.telework_eligible is True
    assert item.security_clearance_required is True
    assert item.security_clearance == "Secret"
    assert item.supervisory_status is False
    assert item.drug_test_required is False
    assert item.relocation_expenses_reimbursed is True
    assert item.disable_apply_online is False
    assert len(item.hiring_paths) == 1
    assert item.hiring_paths[0].hiring_path == "The public"
    assert len(item.job_categories) == 1
    assert item.job_categories[0].series == "1550"
    assert len(item.position_locations) == 1
    location = item.position_locations[0]
    assert location.position_location_city == "Houston"
    assert location.position_location_state == "Texas"
    assert location.position_location_country == "United States"


def test_response_next_token_returns_continuation(historicjoa_response_payload) -> None:
    """Check Response.next_token surfaces continuation tokens from paging metadata."""

    response = HistoricJoaEndpoint.Response.model_validate(historicjoa_response_payload)

    assert response.next_token() == "NEXTTOKEN"


def test_response_next_token_when_paging_missing() -> None:
    """Validate Response.next_token returns None when paging metadata is absent."""

    response = HistoricJoaEndpoint.Response(data=[])

    assert response.next_token() is None


@pytest.mark.parametrize(
    ("token", "decoded"),
    [("abc%2Bdef%3D%3D", "abc+def=="), ("abc%2525def", "abc%25def")],
)
def test_continuation_token_is_decoded_once(token: str, decoded: str) -> None:
    """The API's URL-encoded token is decoded exactly once on its way back, so it is not double-encoded or over-decoded."""

    response = HistoricJoaEndpoint.Response.model_validate(
        {"paging": {"metadata": {"continuationToken": token}}, "data": []}
    )

    assert response.next_token() == token
    assert HistoricJoaEndpoint.Params.model_validate(
        {"continuation_token": response.next_token()}
    ).to_params() == {"continuationToken": decoded}


def test_item_model_parses_live_api_key_spellings(historicjoa_response_payload) -> None:
    """Lowercase collection keys and the misspelled `disableAppyOnline` returned by the live API should parse."""

    payload = dict(historicjoa_response_payload["data"][0])
    for camel in ("hiringPaths", "jobCategories", "positionLocations"):
        payload[camel.lower()] = payload.pop(camel)
    payload["disableAppyOnline"] = payload.pop("disableApplyOnline")

    item = HistoricJoaEndpoint.Item.model_validate(payload)

    assert item.hiring_paths[0].hiring_path == "The public"
    assert item.job_categories[0].series == "1550"
    assert item.position_locations[0].position_location_city == "Houston"
    assert item.disable_apply_online is False
    assert "hiringPaths" in item.model_dump(by_alias=True)


def test_params_decode_url_encoded_continuation_token() -> None:
    """A URL-encoded token passed in directly is decoded before serialization."""

    params = HistoricJoaEndpoint.Params.model_validate(
        {"continuation_token": "abc%2Bdef%3D%3D"}
    )

    assert params.to_params() == {"continuationToken": "abc+def=="}


@pytest.mark.parametrize("value", ["", "U"])
def test_item_model_tolerates_unexpected_boolean_values(
    historicjoa_response_payload, value: str
) -> None:
    """A blank or unrecognized Y/N value becomes `None` rather than failing the record."""

    payload = dict(historicjoa_response_payload["data"][0])
    payload["teleworkEligible"] = value

    item = HistoricJoaEndpoint.Item.model_validate(payload)

    assert item.telework_eligible is None


def test_item_model_treats_null_collections_as_empty(
    historicjoa_response_payload,
) -> None:
    """`null` collection fields, as the live API can return, parse as empty lists."""

    payload = dict(historicjoa_response_payload["data"][0])
    for camel in ("hiringPaths", "jobCategories", "positionLocations"):
        payload.pop(camel)
        payload[camel.lower()] = None

    item = HistoricJoaEndpoint.Item.model_validate(payload)

    assert item.hiring_paths == []
    assert item.job_categories == []
    assert item.position_locations == []


def test_params_accept_api_parameter_names() -> None:
    """Parameters can be given by their API names as well as field names."""

    params = HistoricJoaEndpoint.Params.model_validate(
        {"HiringAgencyCodes": "VALA", "StartPositionOpenDate": "2020-01-01"}
    )

    assert params.hiring_agency_codes == "VALA"
    assert params.to_params() == {
        "HiringAgencyCodes": "VALA",
        "StartPositionOpenDate": "2020-01-01",
    }


def test_params_accept_integer_control_number() -> None:
    """A control number may be passed as an integer, as the API returns it."""

    params = HistoricJoaEndpoint.Params(usajobs_control_numbers=314527500)

    assert params.to_params() == {"USAJOBSControlNumbers": "314527500"}
