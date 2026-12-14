"""
Wrapper for the Announcement Text API.

Bulk-retrieve the long text fields (summary, duties, qualifications, how to apply, ...) of current and past job opportunity announcements.

- Query parameters and continuation-token paging are shared with the [Historic JOAs API][usajobsapi.endpoints.historicjoa.HistoricJoaEndpoint], so the same filters work for both.
- Feed a control number captured from a [search result item's `id`][usajobsapi.endpoints.search.SearchEndpoint.JOAItem] into [`usajobs_control_numbers`][usajobsapi.endpoints.announcementtext.AnnouncementTextEndpoint.Params] to pull the full text of one posting.
- Text fields are returned as-is and frequently contain HTML markup.
"""

import datetime as dt

from pydantic import AliasChoices, BaseModel, Field, field_validator

from usajobsapi.endpoints.historicjoa import HistoricJoaEndpoint


class AnnouncementTextEndpoint(BaseModel):
    """
    Declarative wrapper around the [Announcement Text API](https://developer.usajobs.gov/api-reference/get-api-announcementtext).
    """

    METHOD: str = "GET"
    PATH: str = "/api/historicjoa/announcementtext"

    class Params(HistoricJoaEndpoint.Params):
        """Declarative definition of the endpoint's query parameters.

        Identical to [`HistoricJoaEndpoint.Params`][usajobsapi.endpoints.historicjoa.HistoricJoaEndpoint.Params]: each filter accepts a single value.
        """

    # Response shapes
    # ---

    class Item(BaseModel):
        """The long text fields of a single job opportunity announcement."""

        usajobs_control_number: int = Field(alias="usajobsControlNumber")
        position_open_date: dt.date | None = Field(
            default=None, alias="positionOpenDate"
        )
        position_close_date: dt.date | None = Field(
            default=None, alias="positionCloseDate"
        )
        hiring_agency_code: str | None = Field(default=None, alias="hiringAgencyCode")
        hiring_department_code: str | None = Field(
            default=None, alias="hiringDepartmentCode"
        )
        position_series: str | None = Field(default=None, alias="positionSeries")
        announcement_number: str | None = Field(
            default=None, alias="announcementNumber"
        )
        summary: str | None = Field(default=None, alias="summary")
        duties: str | None = Field(default=None, alias="duties")
        hiring_path_explanation: str | None = Field(
            default=None, alias="hiringPathExplanation"
        )
        # Documented as text; kept lenient because the Job Search API returns its MajorDuties as a list
        major_duties_list: list[str] | str | None = Field(
            default=None, alias="majorDutiesList"
        )
        requirements_conditions_of_employment: str | None = Field(
            default=None, alias="requirementsConditionsOfEmployment"
        )
        requirements_qualifications: str | None = Field(
            default=None, alias="requirementsQualifications"
        )
        requirements_education: str | None = Field(
            default=None, alias="requirementsEducation"
        )
        required_standard_documents: str | None = Field(
            default=None, alias="requiredStandardDocuments"
        )
        required_documents: str | None = Field(default=None, alias="requiredDocuments")
        how_to_apply: str | None = Field(default=None, alias="howToApply")
        how_to_apply_next_steps: str | None = Field(
            default=None, alias="howToApplyNextSteps"
        )
        requirements: str | None = Field(default=None, alias="requirements")
        evaluations: str | None = Field(default=None, alias="evaluations")
        benefits_url: str | None = Field(default=None, alias="benefitsURL")
        benefits: str | None = Field(default=None, alias="benefits")
        other_information: str | None = Field(default=None, alias="otherInformation")
        appointment_type_override: str | None = Field(
            default=None, alias="appointmentTypeOverride"
        )
        position_schedule_override: str | None = Field(
            default=None, alias="positionScheduleOverride"
        )
        exclusive_clarification_text: str | None = Field(
            default=None, alias="exclusiveClarificationText"
        )
        video_url: str | None = Field(default=None, alias="videoURL")
        job_categories: list[HistoricJoaEndpoint.Item.JobCategory] = Field(
            default_factory=list,
            # The live API returns this key in lowercase
            validation_alias=AliasChoices("jobCategories", "jobcategories"),
            serialization_alias="jobCategories",
        )

        @field_validator("job_categories", mode="before")
        @classmethod
        def _null_list_to_empty(cls, value: list | None) -> list:
            """Treat a `null` job category list, which the live API returns, as empty."""

            return [] if value is None else value

    class Response(BaseModel):
        """Declarative definition of the endpoint's response object."""

        paging: HistoricJoaEndpoint.Paging | None = None
        data: list[AnnouncementTextEndpoint.Item] = Field(default_factory=list)

        def next_token(self) -> str | None:
            """Return the continuation token for requesting the next page."""

            return (
                self.paging.metadata.continuation_token
                if self.paging and self.paging.metadata
                else None
            )
