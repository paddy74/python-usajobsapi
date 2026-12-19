import pytest
from pydantic import ValidationError

from usajobsapi.endpoints.search import (
    HiringPath,
    MissionCriticalTag,
    PositionOfferingTypeCode,
    PositionScheduleType,
    RateIntervalCode,
    SearchEndpoint,
    SortDirection,
    SortField,
    TravelPercentage,
)


class TestSearchEndpointParams:
    def test_to_params_serialization(self, search_params_kwargs):
        """Validate Params.to_params uses USAJOBS aliases and formatting."""

        params = SearchEndpoint.Params(**search_params_kwargs)

        serialized = params.to_params()
        expected = {
            "Keyword": "developer",
            "LocationName": "City, ST;Town, ST2",
            "Radius": "25",
            "RelocationIndicator": "True",
            "JobCategoryCode": "001;002",
            "HiringPath": "public;vet",
        }

        assert serialized == expected

    def test_radius_requires_location(self):
        with pytest.raises(ValueError):
            SearchEndpoint.Params.model_validate({"radius": 10})

    def test_remuneration_max_less_than_min(self):
        with pytest.raises(ValueError):
            SearchEndpoint.Params.model_validate(
                {"remuneration_min": 100, "remuneration_max": 50}
            )

    @pytest.mark.parametrize(
        ("field", "alias", "values", "expected"),
        [
            ("travel_percentages", "TravelPercentage", [0, 8], "0;8"),
            (
                "travel_percentages",
                "TravelPercentage",
                ["2", TravelPercentage.OCCASIONAL],
                "2;1",
            ),
            (
                "position_schedule_type_codes",
                "PositionScheduleTypeCode",
                [1, "6"],
                "1;6",
            ),
            (
                "position_offering_type_codes",
                "PositionOfferingTypeCode",
                [15317, "15669", PositionOfferingTypeCode.TERM],
                "15317;15669;15319",
            ),
            (
                "hiring_paths",
                "HiringPath",
                ["fed-internal-nosearch", HiringPath.NO_PUBLIC],
                "fed-internal-nosearch;nopublic",
            ),
            (
                "mission_critical_tags",
                "MissionCriticalTags",
                [MissionCriticalTag.STEM, "08", "NatSec"],
                "07;08;NatSec",
            ),
        ],
    )
    def test_bounded_int_list_params_serialize(self, field, alias, values, expected):
        """Coded list filters accept ints, strings or enum members and join them with ';'."""

        assert SearchEndpoint.Params.model_validate({field: values}).to_params() == {
            alias: expected
        }

    @pytest.mark.parametrize(
        ("field", "values"),
        [
            ("travel_percentages", [9]),
            ("travel_percentages", [3]),
            ("travel_percentages", [4]),
            ("position_schedule_type_codes", [0]),
            ("position_schedule_type_codes", [True]),
            ("position_offering_type_codes", [15324]),
            ("position_offering_type_codes", [1]),
            ("hiring_paths", ["fed"]),
        ],
    )
    def test_bounded_int_list_params_reject_out_of_range(self, field, values):
        """Unknown, disabled or out-of-range codes raise a validation error."""

        with pytest.raises(ValidationError):
            SearchEndpoint.Params.model_validate({field: values})

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ("1", "01"),
            ("7", "07"),
            ("09", "09"),
            ("10", "10"),
            ("15", "15"),
            (None, None),
        ],
    )
    def test_pay_grade_accepts_gs_grades(self, value, expected):
        """Pay grades 1-15 are accepted and zero-padded to two digits."""

        params = SearchEndpoint.Params.model_validate(
            {"pay_grade_low": value, "pay_grade_high": value}
        )

        assert params.pay_grade_low == expected
        assert params.pay_grade_high == expected

    @pytest.mark.parametrize("value", ["0", "00", "16", "GS-12", "", "1.5"])
    def test_pay_grade_rejects_invalid_values(self, value):
        """Values outside GS grades 01-15 are rejected."""

        with pytest.raises(ValidationError):
            SearchEndpoint.Params.model_validate({"pay_grade_high": value})

    def test_accepts_field_names(self) -> None:
        """Search parameters can be built by field name, which type checkers accept."""

        params = SearchEndpoint.Params(keyword="nurse", results_per_page=25)

        assert params.to_params() == {"Keyword": "nurse", "ResultsPerPage": "25"}


class TestSearchEndpointResponses:
    def test_job_summary_parses_nested_fields(self, search_result_item):
        summary = SearchEndpoint.JOAItem.model_validate(search_result_item)

        assert summary.details.position_id == "24-123456"
        assert summary.details.position_uri == "https://example.com/job/1"
        assert summary.details.apply_uri == ["https://example.com/apply/1"]
        assert (
            summary.details.department_name
            == "National Aeronautics and Space Administration"
        )
        assert summary.details.locations_display == "Houston, TX"

        assert len(summary.details.locations) == 1
        location = summary.details.locations[0]
        assert location.city_name == "Houston"
        assert location.address_line == "Johnson Space Center"
        assert location.country_name == "United States"
        assert location.state_name == "Texas"
        assert location.latitude == pytest.approx(29.7604)
        assert location.longitude == pytest.approx(-95.3698)

        assert summary.details.job_categories[0].code == "0801"
        assert summary.details.job_grades[0].code == "GS"
        assert summary.details.position_schedules[0].name == "Full-time"
        assert summary.details.position_offerings[0].code == "15317"

        assert summary.details.summary() == "Design and build spacecraft components."

        assert summary.details.user_area
        assert summary.details.user_area.details
        assert summary.details.user_area.details.who_may_apply
        assert (
            summary.details.user_area.details.who_may_apply.name == "Open to the public"
        )

    def test_search_result_jobs_parsing(self, search_result_payload):
        search_result = SearchEndpoint.SearchResult.model_validate(
            search_result_payload
        )

        jobs = search_result.items
        assert len(jobs) == 3
        assert jobs[0].id == 1
        assert jobs[1].id == 2
        assert jobs[2].details.position_id == "3"

    def test_response_model_parsing(self, search_response_payload):
        resp = SearchEndpoint.Response.model_validate(search_response_payload)

        assert resp.language == "EN"
        assert resp.params is not None
        assert resp.params.keyword == "python"
        assert resp.search_result is not None
        jobs = resp.search_result.items
        assert jobs[0].id == 1

    def test_response_jobs_helper(self, search_response_payload):
        empty_resp = SearchEndpoint.Response.model_validate({})
        assert empty_resp.jobs() == []

        resp = SearchEndpoint.Response.model_validate(search_response_payload)
        jobs = resp.jobs()
        assert len(jobs) == 3
        assert jobs[0].id == 1

    def test_user_area_details_parses_benefits(self):
        """The Benefits field is read from its `Benefits` key."""

        details = SearchEndpoint.UserAreaDetails.model_validate({"Benefits": "Health"})

        assert details.benefits == "Health"

    def test_user_area_details_parses_extended_fields(self):
        """Fields returned by the live API, including string booleans and misspelled keys, are parsed."""

        details = SearchEndpoint.UserAreaDetails.model_validate(
            {
                "AdjudicationType": ["Suitability/Fitness", "National security"],
                "AgencyContactEmail": "hr@example.gov",
                "AnnouncementClosingType": "01",
                "AnnouncementClosingTypeOption": None,
                "BargainingUnitStatus": True,
                "DrugTestRequired": "True",
                "Relocation": "False",
                "WithinArea": "",
                "FinancialDisclosure": False,
                "HiringPath": ["public", "fed-competitive"],
                "HiringPathDisplay": ["The public", "Competitive service"],
                "MCOTags": ["STEM"],
                "PositionSensitivitiy": "Moderate Risk (MR)",
                "PreviewQuestionnaireurl": "https://example.gov/preview/1",
                "PromotionPotential": "12",
                "RemoteIndicator": False,
                "SecondAnnouncementUrl": "891064500",
                "SecurityClearance": "Secret",
                "TeleworkEligible": True,
                "TotalOpenings": "Few",
                "TravelCode": "1",
            }
        )

        assert details.adjudication_types == [
            "Suitability/Fitness",
            "National security",
        ]
        assert details.agency_contact_email == "hr@example.gov"
        assert details.announcement_closing_type == "01"
        assert details.bargaining_unit_status is True
        assert details.drug_test_required is True
        assert details.relocation is False
        assert details.within_area is None
        assert details.financial_disclosure is False
        assert details.hiring_paths == [HiringPath.PUBLIC, HiringPath.FED_COMPETITIVE]
        assert details.hiring_paths_display == ["The public", "Competitive service"]
        assert details.mission_critical_tags == ["STEM"]
        assert details.position_sensitivity == "Moderate Risk (MR)"
        assert details.preview_questionnaire_url == "https://example.gov/preview/1"
        assert details.promotion_potential == "12"
        assert details.remote_indicator is False
        assert details.second_announcement_control_number == "891064500"
        assert details.security_clearance == "Secret"
        assert details.telework_eligible is True
        assert details.total_openings == "Few"
        assert details.travel_code == "1"
        assert "PositionSensitivity" in details.model_dump(by_alias=True)

    def test_user_area_details_hiring_paths_prefers_enum(self):
        """Known hiring path codes become `HiringPath` members; unknown codes stay strings."""

        details = SearchEndpoint.UserAreaDetails.model_validate(
            {"HiringPath": ["vet", "new-path"]}
        )

        assert details.hiring_paths == [HiringPath.VET, "new-path"]
        assert isinstance(details.hiring_paths[0], HiringPath)
        assert not isinstance(details.hiring_paths[1], HiringPath)
        assert details.model_dump(by_alias=True)["HiringPath"] == ["vet", "new-path"]

    def test_response_codes_prefer_enum(self):
        """Known schedule and travel codes become enum members; unknown codes stay strings."""

        schedule = SearchEndpoint.PositionSchedule.model_validate({"Code": "1"})
        legacy = SearchEndpoint.PositionSchedule.model_validate({"Code": "99"})
        details = SearchEndpoint.UserAreaDetails.model_validate({"TravelCode": "3"})
        known = SearchEndpoint.UserAreaDetails.model_validate({"TravelCode": "8"})

        assert schedule.code is PositionScheduleType.FULL_TIME
        assert legacy.code == "99"
        assert not isinstance(legacy.code, PositionScheduleType)
        assert details.travel_code == "3"
        assert not isinstance(details.travel_code, TravelPercentage)
        assert known.travel_code is TravelPercentage.OVER_75_PERCENT

    def test_codelist_response_fields_prefer_enum(self):
        """Offering type, rate interval and mission critical codes parse to enums, falling back to strings."""

        offering = SearchEndpoint.PositionOfferingType.model_validate({"Code": "15317"})
        legacy_offering = SearchEndpoint.PositionOfferingType.model_validate(
            {"Code": "15324"}
        )
        pay = SearchEndpoint.PositionRemuneration.model_validate(
            {"RateIntervalCode": "PH"}
        )
        details = SearchEndpoint.UserAreaDetails.model_validate(
            {"MCOTags": ["07", "10", "NatSec"]}
        )

        assert offering.code is PositionOfferingTypeCode.PERMANENT
        assert legacy_offering.code == "15324"
        assert not isinstance(legacy_offering.code, PositionOfferingTypeCode)
        assert pay.rate_interval_code is RateIntervalCode.PER_HOUR
        assert details.mission_critical_tags == [
            MissionCriticalTag.STEM,
            "10",
            "NatSec",
        ]
        assert isinstance(details.mission_critical_tags[0], MissionCriticalTag)
        assert not isinstance(details.mission_critical_tags[1], MissionCriticalTag)

    def test_unrecognized_string_booleans_become_none(self):
        """Unrecognized string booleans in details become `None` instead of failing the response."""

        details = SearchEndpoint.UserAreaDetails.model_validate(
            {"DrugTestRequired": "Unknown", "Relocation": "True"}
        )

        assert details.drug_test_required is None
        assert details.relocation is True

    def test_descriptor_parses_closing_type_and_sub_agency(self):
        """Descriptor-level closing type and sub-agency fields are parsed."""

        descriptor = SearchEndpoint.JOADescriptor.model_validate(
            {
                "AnnouncementClosingType": "03",
                "AnnouncementClosingTypeOption": "100",
                "SubAgency": "Civil Division",
            }
        )

        assert descriptor.announcement_closing_type == "03"
        assert descriptor.announcement_closing_type_option == "100"
        assert descriptor.sub_agency == "Civil Division"

    def test_search_result_parses_user_area(self):
        """SearchResult.UserArea exposes page count, radial flag and refiners."""

        result = SearchEndpoint.SearchResult.model_validate(
            {
                "SearchResultItems": [],
                "UserArea": {
                    "NumberOfPages": "7",
                    "IsRadialSearch": True,
                    "ResolvedLocation": ["Washington, District of Columbia"],
                    "Refiners": {
                        "Organization": [
                            {
                                "RefinementName": "Air Force",
                                "RefinementCount": "12",
                                "RefinementToken": "AF",
                                "RefinementValue": "AF",
                            }
                        ]
                    },
                },
            }
        )

        assert result.user_area is not None
        assert result.user_area.number_of_pages == 7
        assert result.user_area.is_radial_search is True
        assert result.user_area.resolved_location == [
            "Washington, District of Columbia"
        ]
        refinement = result.user_area.refiners["Organization"][0]
        assert refinement.name == "Air Force"
        assert refinement.count == 12

    def test_response_parses_empty_search_parameters(self, search_response_payload):
        """The live API's empty SearchParameters echo parses to an empty `Params`."""

        payload = dict(search_response_payload)
        payload["SearchParameters"] = {}

        resp = SearchEndpoint.Response.model_validate(payload)

        assert resp.params is not None
        assert resp.params.to_params() == {}

    def test_response_tolerates_unparseable_search_parameters(
        self, search_response_payload
    ):
        """An unexpected SearchParameters echo becomes `None` without failing the response."""

        payload = dict(search_response_payload)
        payload["SearchParameters"] = {"Keyword": "python", "UnknownParam": "x"}

        resp = SearchEndpoint.Response.model_validate(payload)

        assert resp.params is None
        assert resp.search_result is not None
        assert resp.jobs()


class TestLiveBehaviour:
    """Parameters follow what the live API does with them."""

    @pytest.mark.parametrize(
        "field",
        [
            "salary_buckets",
            "grade_buckets",
            "security_clearances",
            "position_sensitivities",
        ],
    )
    def test_ignored_filters_are_not_offered(self, field):
        """Filters the API ignores are not parameters."""

        with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
            SearchEndpoint.Params.model_validate({field: [1]})

    @pytest.mark.parametrize(
        ("value", "expected"),
        [(True, "True"), (False, "False"), ("true", "True"), ("false", "False")],
    )
    def test_supervisory_status_is_bool(self, value, expected):
        """Supervisory status takes a bool, or the strings "true" and "false"."""

        params = SearchEndpoint.Params(supervisory_status=value)

        assert params.to_params() == {"SupervisoryStatus": expected}

    def test_supervisory_status_rejects_other_values(self):
        """Values the API answers with HTTP 400 are rejected."""

        with pytest.raises(ValidationError):
            SearchEndpoint.Params.model_validate({"supervisory_status": "2"})

    def test_sort_field_alone_sends_ascending(self):
        """A sort field alone is sent with an ascending direction."""

        params = SearchEndpoint.Params(sort_field=SortField.OPEN_DATE)

        assert params.to_params() == {"SortField": "opendate", "SortDirection": "Asc"}

    def test_sort_field_keeps_given_direction(self):
        """An explicit direction is sent unchanged."""

        params = SearchEndpoint.Params(
            sort_field=SortField.SALARY_MIN, sort_direction=SortDirection.DESC
        )

        assert params.to_params() == {"SortField": "salarymin", "SortDirection": "Desc"}

    def test_sort_direction_requires_field(self):
        """A direction without a field is rejected."""

        with pytest.raises(ValidationError, match="SortDirection requires a SortField"):
            SearchEndpoint.Params(sort_direction=SortDirection.ASC)


class TestFieldNames:
    """Parameters accept their field name or the API's name, and nothing else."""

    def test_params_accept_api_alias(self):
        """Parsing by API alias, as the echoed SearchParameters do, works."""

        params = SearchEndpoint.Params.model_validate({"Organization": ["TR"]})

        assert params.organizations == ["TR"]

    @pytest.mark.parametrize(
        "key", ["PreviewQuestionnaireurl", "PreviewQuestionnaireUrl"]
    )
    def test_preview_questionnaire_url_spellings(self, key):
        """Both the live API's spelling and the conventional one parse."""

        details = SearchEndpoint.UserAreaDetails.model_validate({key: "https://x"})

        assert details.preview_questionnaire_url == "https://x"
        assert "PreviewQuestionnaireUrl" in details.model_dump(by_alias=True)


@pytest.mark.parametrize(
    "field",
    [
        "BargainingUnitStatus",
        "BenefitsDisplayDefaultText",
        "DrugTestRequired",
        "FinancialDisclosure",
        "Relocation",
        "RemoteIndicator",
        "TeleworkEligible",
        "WithinArea",
    ],
)
def test_user_area_details_blank_bools_are_none(field: str) -> None:
    """A blank boolean in a response becomes `None` instead of failing the response."""

    details = SearchEndpoint.UserAreaDetails.model_validate({field: ""})

    assert details.model_dump(by_alias=True)[field] is None


def test_params_accept_zero_max_salary() -> None:
    """Both salary bounds accept zero."""

    params = SearchEndpoint.Params(remuneration_min=0, remuneration_max=0)

    assert params.to_params() == {
        "RemunerationMinimumAmount": "0",
        "RemunerationMaximumAmount": "0",
    }


def test_params_reject_negative_max_salary() -> None:
    """The maximum salary must not be negative."""

    with pytest.raises(ValidationError):
        SearchEndpoint.Params(remuneration_max=-1)


@pytest.mark.parametrize("raw", ["", None])
def test_blank_radial_search_flags_become_none(raw) -> None:
    """Blank radial-search flags parse as `None` at both levels."""

    assert (
        SearchEndpoint.UserArea.model_validate({"IsRadialSearch": raw}).is_radial_search
        is None
    )
    assert (
        SearchEndpoint.SearchResultUserArea.model_validate(
            {"IsRadialSearch": raw}
        ).is_radial_search
        is None
    )


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("$50,000.00", 50000.0),
        (" 72000 ", 72000.0),
        (85000, 85000.0),
        ("", None),
        ("n/a", None),
    ],
)
def test_remuneration_amounts_parse_leniently(raw, expected) -> None:
    """Salary amounts parse from currency strings or numbers; unparseable values become `None`."""

    remuneration = SearchEndpoint.PositionRemuneration.model_validate(
        {"MinimumRange": raw}
    )

    assert remuneration.minimum == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("29.7604", 29.7604), (-95.3698, -95.3698), ("", None), ("x", None)],
)
def test_location_coordinates_parse_leniently(raw, expected) -> None:
    """Coordinates parse from strings or numbers; unparseable values become `None`."""

    location = SearchEndpoint.JobLocation.model_validate({"Latitude": raw})

    assert location.latitude == (pytest.approx(expected) if expected else None)


def test_summary_falls_back_to_qualification_summary() -> None:
    """Without a job summary, `summary()` returns the qualification summary."""

    descriptor = SearchEndpoint.JOADescriptor.model_validate(
        {"QualificationSummary": "Must be qualified.", "UserArea": {"Details": {}}}
    )

    assert descriptor.summary() == "Must be qualified."


def test_params_accept_equal_salary_bounds() -> None:
    """A minimum salary equal to the maximum is valid."""

    params = SearchEndpoint.Params(remuneration_min=50000, remuneration_max=50000)

    assert params.remuneration_max == 50000
