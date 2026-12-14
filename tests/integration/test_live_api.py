"""Live integration tests against the USAJOBS API."""

import datetime as dt
from enum import StrEnum
from itertools import islice

import pytest
import requests

from usajobsapi.client import USAJobsClient
from usajobsapi.endpoints.codelist import CodeListName
from usajobsapi.endpoints.search import (
    HiringPath,
    MissionCriticalTag,
    PositionOfferingTypeCode,
    PositionScheduleType,
    RateIntervalCode,
    SecurityClearance,
    TravelPercentage,
)


def test_search_jobs_live_returns_typed_results(
    integration_client: USAJobsClient,
) -> None:
    """Authenticated search requests should return parsed job results."""

    response = integration_client.search_jobs(
        keyword="engineer",
        results_per_page=2,
    )

    assert response.language == "EN"
    assert response.search_result is not None
    assert response.search_result.result_count is not None
    assert response.search_result.result_count > 0

    jobs = response.jobs()
    assert jobs

    first_job = jobs[0]
    assert first_job.id > 0
    assert first_job.details.position_title
    assert first_job.details.position_uri
    assert first_job.details.organization_name


def test_search_jobs_items_live_iterates_across_pages(
    integration_client: USAJobsClient,
) -> None:
    """The item iterator should stream parsed jobs from paginated search results."""

    jobs = list(
        islice(
            integration_client.search_jobs_items(
                keyword="engineer",
                results_per_page=1,
            ),
            2,
        )
    )

    assert len(jobs) == 2
    assert all(job.id > 0 for job in jobs)
    assert all(job.details.position_title for job in jobs)


def test_historic_joa_live_returns_archived_records() -> None:
    """Historic JOA requests should return parsed archive records."""

    client = USAJobsClient()
    response = client.historic_joa(
        start_position_open_date=dt.date(2020, 1, 1),
        end_position_open_date=dt.date(2020, 1, 31),
    )

    assert response.data

    first_item = response.data[0]
    assert first_item.usajobs_control_number > 0
    assert first_item.position_title
    assert first_item.position_open_date is not None
    assert first_item.position_open_date >= dt.date(2020, 1, 1)
    assert first_item.position_open_date <= dt.date(2020, 1, 31)


def test_announcement_text_live_returns_text_records() -> None:
    """Announcement Text requests should return parsed long-text records."""

    client = USAJobsClient()
    response = client.announcement_text(
        hiring_agency_codes="NV19",
        start_position_open_date=dt.date(2024, 3, 1),
        end_position_open_date=dt.date(2024, 3, 5),
    )

    assert response.data
    first_item = response.data[0]
    assert first_item.usajobs_control_number > 0
    assert first_item.hiring_agency_code == "NV19"
    assert first_item.summary


def test_announcement_text_pages_live_follows_continuation_token() -> None:
    """Announcement Text pagination should fetch a second, distinct page."""

    client = USAJobsClient()
    pages = list(
        islice(
            client.announcement_text_pages(
                hiring_agency_codes="VALA",
                start_position_open_date=dt.date(2020, 1, 1),
                end_position_open_date=dt.date(2020, 3, 31),
            ),
            2,
        )
    )

    assert len(pages) == 2
    first_ids = {item.usajobs_control_number for item in pages[0].data}
    second_ids = {item.usajobs_control_number for item in pages[1].data}
    assert second_ids
    assert first_ids.isdisjoint(second_ids)


@pytest.mark.parametrize(
    "name",
    [
        CodeListName.HIRING_PATHS,
        CodeListName.AGENCY_SUBELEMENTS,
        CodeListName.COUNTRY_SUBDIVISIONS,
        CodeListName.LOCATION_EXPANSIONS,
    ],
)
def test_codelist_live_returns_values(name: CodeListName) -> None:
    """Code list requests should parse without authentication."""

    response = USAJobsClient().codelist(name)

    assert response.date_generated is not None
    values = response.values(include_disabled=True)
    assert response.values()
    assert all(v.code for v in values)
    assert all(v.last_modified is not None for v in values)
    assert all(v.is_disabled is not None for v in values)


def test_search_jobs_live_parses_echoed_search_parameters(
    integration_client: USAJobsClient,
) -> None:
    """A search using many filters should parse, including any echoed SearchParameters."""

    response = integration_client.search_jobs(
        keyword="engineer",
        location_names=["Washington, District of Columbia"],
        radius=25,
        pay_grade_low="7",
        pay_grade_high="15",
        travel_percentages=[0, 1],
        security_clearances=[0, 1, 2],
        hiring_paths=["public"],
        relocation_indicator=False,
        fields="Full",
        results_per_page=5,
    )

    assert response.search_result is not None


def test_search_jobs_live_parses_extended_fields(
    integration_client: USAJobsClient,
) -> None:
    """Full-field searches should populate the extended details and search metadata."""

    response = integration_client.search_jobs(
        keyword="specialist", results_per_page=50, fields="Full"
    )

    assert response.search_result is not None
    assert response.search_result.user_area is not None
    assert response.search_result.user_area.number_of_pages
    details = [
        job.details.user_area.details
        for job in response.jobs()
        if job.details.user_area and job.details.user_area.details
    ]
    assert details
    assert any(d.telework_eligible is not None for d in details)
    assert any(d.hiring_paths for d in details)
    assert any(d.position_sensitivity for d in details)
    assert any(d.drug_test_required is not None for d in details)
    assert any(job.details.announcement_closing_type for job in response.jobs())

    # Known codes in live responses should parse to enum members, not fall back to strings
    jobs = response.jobs()
    assert any(isinstance(path, HiringPath) for d in details for path in d.hiring_paths)
    assert any(isinstance(d.travel_code, TravelPercentage) for d in details)
    assert any(
        isinstance(s.code, PositionScheduleType)
        for job in jobs
        for s in job.details.position_schedules
    )
    assert any(
        isinstance(o.code, PositionOfferingTypeCode)
        for job in jobs
        for o in job.details.position_offerings
    )
    assert any(
        isinstance(r.rate_interval_code, RateIntervalCode)
        for job in jobs
        for r in job.details.position_remuneration
    )


def test_historic_joa_pages_live_follows_continuation_token() -> None:
    """Pagination should fetch a second, distinct page and parse every item field."""

    client = USAJobsClient()
    pages = list(
        islice(
            client.historic_joa_pages(
                hiring_agency_codes="VALA",
                start_position_open_date=dt.date(2020, 1, 1),
                end_position_open_date=dt.date(2020, 3, 31),
            ),
            2,
        )
    )

    assert len(pages) == 2
    first_ids = {item.usajobs_control_number for item in pages[0].data}
    second_ids = {item.usajobs_control_number for item in pages[1].data}
    assert second_ids
    assert first_ids.isdisjoint(second_ids)

    items = pages[0].data
    assert any(item.hiring_paths for item in items)
    assert any(item.job_categories for item in items)
    assert any(item.position_locations for item in items)
    assert any(item.disable_apply_online is not None for item in items)


@pytest.mark.parametrize(
    ("codelist", "enum"),
    [
        ("travelpercentages", TravelPercentage),
        ("positionscheduletypes", PositionScheduleType),
        ("securityclearances", SecurityClearance),
        ("positionofferingtypes", PositionOfferingTypeCode),
        ("remunerationrateintervalcodes", RateIntervalCode),
        ("missioncriticalcodes", MissionCriticalTag),
        ("hiringpaths", HiringPath),
    ],
)
def test_code_enums_match_live_codelists(codelist: str, enum: type[StrEnum]) -> None:
    """Each code enum should contain exactly the enabled values of its USAJOBS codelist (case-insensitive)."""

    resp = requests.get(f"https://data.usajobs.gov/api/codelist/{codelist}", timeout=60)
    resp.raise_for_status()
    values = resp.json()["CodeList"][0]["ValidValue"]
    enabled = {v["Code"].casefold() for v in values if v.get("IsDisabled") != "Yes"}

    assert enabled == {member.value.casefold() for member in enum}


def test_search_jobs_live_filters_by_mission_critical_code(
    integration_client: USAJobsClient,
) -> None:
    """Mission critical filters match by code, and returned tags parse back to the same enum."""

    response = integration_client.search_jobs(
        mission_critical_tags=[MissionCriticalTag.STEM],
        results_per_page=5,
        fields="Full",
    )

    jobs = response.jobs()
    assert jobs
    for job in jobs:
        assert job.details.user_area is not None
        assert job.details.user_area.details is not None
        assert (
            MissionCriticalTag.STEM
            in job.details.user_area.details.mission_critical_tags
        )
