import pytest
from pydantic import ValidationError

from usajobsapi.endpoints.search import (
    HiringPath,
    MissionCriticalTag,
    PositionOfferingTypeCode,
    PositionScheduleType,
    RateIntervalCode,
    SearchEndpoint,
    SecurityClearance,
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
            ("security_clearances", "SecurityClearanceRequired", [1, 3], "1;3"),
            (
                "security_clearances",
                "SecurityClearanceRequired",
                [SecurityClearance.SECRET],
                "2",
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
            ("position_sensitivities", "PositionSensitivity", [1, 7], "1;7"),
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
            ("security_clearances", [-1]),
            ("security_clearances", [6]),
            ("security_clearances", [9]),
            ("position_schedule_type_codes", [0]),
            ("position_schedule_type_codes", [True]),
            ("position_offering_type_codes", [15324]),
            ("position_offering_type_codes", [1]),
            ("hiring_paths", ["fed"]),
            ("position_sensitivities", [0]),
            ("position_sensitivities", [8]),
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
        assert location.state_code == "TX"
        assert location.latitude == pytest.approx(29.7604)
        assert location.longitude == pytest.approx(-95.3698)

        assert summary.details.job_categories[0].code == "0801"
        assert summary.details.job_grades[0].current_grade == "12"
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
                    "IsRadialSearch": False,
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
        assert result.user_area.is_radial_search is False
        refinement = result.user_area.refiners["Organization"][0]
        assert refinement.name == "Air Force"
        assert refinement.count == 12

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


class TestDeprecatedNames:
    """Renamed fields keep working under their old names, with a warning."""

    @pytest.mark.parametrize(
        ("old", "new", "value"),
        [
            ("organization", "organizations", ["TR"]),
            (
                "travel_percentage",
                "travel_percentages",
                [TravelPercentage.NOT_REQUIRED],
            ),
            ("relocation", "relocation_indicator", True),
            (
                "security_clearance_required",
                "security_clearances",
                [SecurityClearance.SECRET],
            ),
            ("salary_bucket", "salary_buckets", [25]),
            ("grade_bucket", "grade_buckets", [12]),
            ("position_sensitivity", "position_sensitivities", [1]),
        ],
    )
    def test_params_accept_deprecated_names(self, old, new, value):
        """Old parameter names map to the new field and still read back."""

        with pytest.warns(DeprecationWarning, match=f"'{old}' is deprecated"):
            params = SearchEndpoint.Params(**{old: value})

        assert getattr(params, new) == value
        with pytest.warns(DeprecationWarning, match=f"`{new}`"):
            assert getattr(params, old) == value

    def test_params_reject_old_and_new_name_together(self):
        """Passing both spellings of one parameter is an error."""

        with pytest.raises(ValidationError, match="Pass only one of"):
            SearchEndpoint.Params.model_validate(
                {"organization": ["TR"], "organizations": ["AG"]}
            )

    def test_api_aliases_emit_no_warning(self, recwarn):
        """Parsing by API alias, as the echoed SearchParameters do, warns nothing."""

        params = SearchEndpoint.Params.model_validate({"Organization": ["TR"]})

        assert params.organizations == ["TR"]
        assert not [w for w in recwarn if w.category is DeprecationWarning]

    @pytest.mark.parametrize(
        ("old", "new", "key", "value"),
        [
            ("duties", "major_duties", "MajorDuties", ["Lead"]),
            ("how_apply", "how_to_apply", "HowToApply", "Apply online"),
            ("what_next", "what_to_expect_next", "WhatToExpectNext", "Interview"),
            ("req_docs", "required_documents", "RequiredDocuments", "Resume"),
            ("other_info", "other_information", "OtherInformation", "None"),
            ("key_reqs", "key_requirements", "KeyRequirements", ["Citizenship"]),
            ("sub_agency", "sub_agency_name", "SubAgencyName", "Civil Division"),
            ("org_codes", "organization_codes", "OrganizationCodes", "DJ/DJ02"),
        ],
    )
    def test_user_area_details_deprecated_attributes(self, old, new, key, value):
        """Old attribute names on `UserAreaDetails` return the renamed field."""

        details = SearchEndpoint.UserAreaDetails.model_validate({key: value})

        assert getattr(details, new) == value
        with pytest.warns(DeprecationWarning, match=f"`{new}`"):
            assert getattr(details, old) == value

    def test_formatted_description_deprecated_names(self):
        """The old class, field and descriptor names still resolve."""

        assert (
            SearchEndpoint.PositionFormatDesc
            is SearchEndpoint.PositionFormattedDescription
        )
        descriptor = SearchEndpoint.JOADescriptor.model_validate(
            {"PositionFormattedDescription": [{"LabelDescription": "Teaser"}]}
        )
        description = descriptor.position_formatted_descriptions[0]

        assert description.label_description == "Teaser"
        with pytest.warns(DeprecationWarning):
            assert descriptor.position_format_desc == [description]
        with pytest.warns(DeprecationWarning):
            assert description.label_desc == "Teaser"

    def test_sort_field_close_date_alias(self):
        """`SortField.CLOSED_DATE` is an alias of `SortField.CLOSE_DATE`."""

        assert SortField.CLOSED_DATE is SortField.CLOSE_DATE

    @pytest.mark.parametrize(
        "key", ["PreviewQuestionnaireurl", "PreviewQuestionnaireUrl"]
    )
    def test_preview_questionnaire_url_spellings(self, key):
        """Both the live API's spelling and the conventional one parse."""

        details = SearchEndpoint.UserAreaDetails.model_validate({key: "https://x"})

        assert details.preview_questionnaire_url == "https://x"
        assert "PreviewQuestionnaireUrl" in details.model_dump(by_alias=True)
