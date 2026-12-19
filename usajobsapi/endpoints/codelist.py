"""
Wrapper for the Code List API.

Retrieve the reference values (codes) used by the other USAJOBS APIs, such as agencies, occupational series, hiring paths and locations. Code list endpoints do not require authentication.

- Choose a list with [`CodeListName`][usajobsapi.endpoints.codelist.CodeListName]; each member maps to a `/api/codelist/<name>` endpoint.
- Every list shares one response envelope. List-specific attributes (for example `ParentCode` on country subdivisions or `RefLocID` on postal codes) are exposed as optional fields of [`ValidValue`][usajobsapi.endpoints.codelist.CodeListEndpoint.ValidValue], and any undocumented attribute is kept as an extra field.
- Use [`Response.values()`][usajobsapi.endpoints.codelist.CodeListEndpoint.Response.values] to get enabled values only, for example to look up codes accepted by [`SearchEndpoint.Params`][usajobsapi.endpoints.search.SearchEndpoint.Params].
"""

import datetime as dt
from enum import StrEnum
from typing import ClassVar

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator

from usajobsapi.utils import _dump_by_alias, _normalize_date, _normalize_response_bool


class CodeListName(StrEnum):
    """Names of the [documented code lists](https://developer.usajobs.gov/api-reference/code-lists), as used in the `/api/codelist/<name>` path."""

    ACADEMIC_HONORS = "academichonors"
    ACADEMIC_LEVELS = "academiclevels"
    ACTION_CODES = "actioncodes"
    AGENCY_SUBELEMENTS = "agencysubelements"
    ANNOUNCEMENT_CLOSING_TYPES = "announcementclosingtypes"
    APPLICANT_SUPPLIERS = "applicantsuppliers"
    APPLICATION_STATUSES = "applicationstatuses"
    COUNTRIES = "countries"
    COUNTRY_SUBDIVISIONS = "countrysubdivisions"
    CYBER_WORK_GROUPINGS = "cyberworkgroupings"
    CYBER_WORK_ROLES = "cyberworkroles"
    DEGREE_TYPE_CODES = "degreetypecodes"
    DISABILITIES = "disabilities"
    DOCUMENT_FORMATS = "documentformats"
    DOCUMENTATIONS = "documentations"
    ETHNICITIES = "ethnicities"
    FEDERAL_EMPLOYMENT_STATUSES = "federalemploymentstatuses"
    GEO_LOC_CODES = "geoloccodes"
    GSA_GEO_LOC_CODES = "gsageoloccodes"
    HIRING_PATHS = "hiringpaths"
    KEY_STANDARD_REQUIREMENTS = "keystandardrequirements"
    LANGUAGE_CODES = "languagecodes"
    LANGUAGE_PROFICIENCIES = "languageproficiencies"
    LOCATION_EXPANSIONS = "locationexpansions"
    MILITARY_STATUS_CODES = "militarystatuscodes"
    MISSION_CRITICAL_CODES = "missioncriticalcodes"
    OCCUPATIONAL_SERIES = "occupationalseries"
    PAY_PLANS = "payplans"
    POSITION_OFFERING_TYPES = "positionofferingtypes"
    POSITION_OPENING_STATUSES = "positionopeningstatuses"
    POSITION_SCHEDULE_TYPES = "positionscheduletypes"
    POSTAL_CODES = "postalcodes"
    RACE_CODES = "racecodes"
    REFEREE_TYPE_CODES = "refereetypecodes"
    REMUNERATION_RATE_INTERVAL_CODES = "remunerationrateintervalcodes"
    REQUIRED_STANDARD_DOCUMENTS = "requiredstandarddocuments"
    SECURITY_CLEARANCES = "securityclearances"
    SERVICE_TYPES = "servicetypes"
    SPECIAL_HIRINGS = "specialhirings"
    TRAVEL_PERCENTAGES = "travelpercentages"
    WHO_MAY_APPLY = "whomayapply"


class CodeListEndpoint(BaseModel):
    """
    Declarative wrapper around the [Code List API](https://developer.usajobs.gov/api-reference/code-lists).
    """

    PATH: ClassVar[str] = "/api/codelist/"

    @staticmethod
    def path_for(name: CodeListName | str) -> str:
        """Return the request path for a code list.

        :param name: A code list name, matched case-insensitively.
        :raises ValueError: If `name` is not a documented code list.
        :return: The `/api/codelist/<name>` request path.
        """
        try:
            member = CodeListName(str(name).strip().lower())
        except ValueError as exc:
            raise ValueError(
                f"Unknown code list '{name}'. Expected one of: {', '.join(CodeListName)}"
            ) from exc
        return f"{CodeListEndpoint.PATH}{member.value}"

    class Params(BaseModel):
        """Declarative definition of the endpoint's query parameters."""

        model_config = ConfigDict(frozen=True, extra="forbid", populate_by_name=True)

        last_modified: dt.date | None = Field(
            default=None,
            validation_alias=AliasChoices("last_modified", "lastmodified"),
            serialization_alias="lastmodified",
            description="Only return values modified on or after this date.",
        )

        def to_params(self) -> dict[str, str]:
            """Serialize params into payload-ready query parameters."""
            return _dump_by_alias(self)

        @field_validator("last_modified", mode="before")
        @classmethod
        def _normalize_date_fields(
            cls, value: None | dt.datetime | dt.date | str
        ) -> dt.date | None:
            """Coerce date-like inputs to `datetime.date`."""

            return _normalize_date(value)

    # Response shapes
    # ---

    class LocationExpansion(BaseModel):
        """A location that a `locationexpansions` value expands to."""

        model_config = ConfigDict(extra="allow", populate_by_name=True)

        geo_loc_code: str | None = Field(default=None, alias="GeoLocCode")
        city: str | None = Field(default=None, alias="City")
        country_subdivision: str | None = Field(
            default=None, alias="CountrySubdivision"
        )
        country: str | None = Field(default=None, alias="Country")
        last_modified: dt.datetime | None = Field(default=None, alias="LastModified")

    class ValidValue(BaseModel):
        """A single code list value.

        `code`, `last_modified` and `is_disabled` are common to every list; the other fields are populated only by the lists that return them.
        """

        model_config = ConfigDict(extra="allow", populate_by_name=True)

        code: str = Field(alias="Code")
        value: str | None = Field(default=None, alias="Value")
        last_modified: dt.datetime | None = Field(default=None, alias="LastModified")
        is_disabled: bool | None = Field(
            default=None,
            alias="IsDisabled",
            description="Whether the value is disabled (no longer accepted).",
        )

        # List-specific attributes
        parent_code: str | None = Field(
            default=None,
            alias="ParentCode",
            description="Parent code (`agencysubelements`, `countrysubdivisions`).",
        )
        acronym: str | None = Field(
            default=None, alias="Acronym", description="Agency acronym."
        )
        job_family: str | None = Field(
            default=None,
            alias="JobFamily",
            description="Job family code (`occupationalseries`).",
        )
        group: str | None = Field(
            default=None, alias="Group", description="Group (`applicantsuppliers`)."
        )
        grouping_name: str | None = Field(
            default=None,
            alias="GroupingName",
            description="Grouping name (`cyberworkgroupings`).",
        )
        ref_loc_id: int | None = Field(
            default=None,
            alias="RefLocID",
            description="Reference location ID (`postalcodes`).",
        )
        city: str | None = Field(default=None, alias="City")
        us_county: str | None = Field(default=None, alias="USCounty")
        country_subdivision: str | None = Field(
            default=None, alias="CountrySubdivision"
        )
        country: str | None = Field(default=None, alias="Country")
        expansion: list[CodeListEndpoint.LocationExpansion] = Field(
            default_factory=list,
            alias="Expansion",
            description="Locations this value expands to (`locationexpansions`).",
        )

        @field_validator("is_disabled", mode="before")
        @classmethod
        def _normalize_is_disabled(cls, value: None | bool | str) -> bool | None:
            """Coerce `"Yes"`/`"No"` to `bool`; blank or unrecognized values become `None`."""

            return _normalize_response_bool(value)

    class CodeList(BaseModel):
        """A named list of values."""

        id: str | None = Field(default=None, alias="id")
        valid_values: list[CodeListEndpoint.ValidValue] = Field(
            default_factory=list, alias="ValidValue"
        )

    class Response(BaseModel):
        """Declarative definition of the endpoint's response object."""

        code_lists: list[CodeListEndpoint.CodeList] = Field(
            default_factory=list, alias="CodeList"
        )
        date_generated: dt.datetime | None = Field(default=None, alias="DateGenerated")

        def values(
            self, include_disabled: bool = False
        ) -> list[CodeListEndpoint.ValidValue]:
            """Return the values of every list in the response.

            :param include_disabled: Also return disabled values, defaults to False
            :return: The code list values.
            """
            return [
                value
                for code_list in self.code_lists
                for value in code_list.valid_values
                if include_disabled or not value.is_disabled
            ]
