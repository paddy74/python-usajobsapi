"""
Wrapper for the Job Search API.

The search endpoint wraps the core USAJOBS Job Search API. Enumerations describe allowed
query values, the nested [`Params`][usajobsapi.endpoints.search.SearchEndpoint.Params] model validates input, and the response graph mirrors
the payload returned from the API.

- Query parameters are strict: coded filters such as [`hiring_paths`][usajobsapi.endpoints.search.SearchEndpoint.Params] only accept the enabled values of the matching USAJOBS codelist (for example [`HiringPath`][usajobsapi.endpoints.search.HiringPath] and [`TravelPercentage`][usajobsapi.endpoints.search.TravelPercentage]), so invalid queries fail before a request is sent.
- Responses are lenient: known codes parse to the same enums, while unrecognized codes and blank values are kept as strings or `None` so that one unexpected value never fails a whole response.
- Each [`JOAItem`][usajobsapi.endpoints.search.SearchEndpoint.JOAItem] contains a [`JOADescriptor`][usajobsapi.endpoints.search.SearchEndpoint.JOADescriptor] with rich metadata (for example, [`PositionRemuneration`][usajobsapi.endpoints.search.SearchEndpoint.PositionRemuneration]) that aligns with the salary filter parameters.
- [`SearchEndpoint.Response.jobs`][usajobsapi.endpoints.search.SearchEndpoint.Response.jobs] returns the flattened list of [`JOAItem`][usajobsapi.endpoints.search.SearchEndpoint.JOAItem] instances that correspond to the [`items`][usajobsapi.endpoints.search.SearchEndpoint.SearchResult] in the response payload.
"""

import datetime as dt
from enum import StrEnum
from typing import Annotated, Any, ClassVar
from warnings import deprecated

from pydantic import (
    AfterValidator,
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    ValidationInfo,
    ValidatorFunctionWrapHandler,
    field_validator,
    model_validator,
)

from usajobsapi.endpoints._validators import isvalid_pay_grade
from usajobsapi.utils import (
    _dump_by_alias,
    _normalize_date,
    _normalize_response_bool,
    _rename_deprecated_keys,
)

# Enums for query-params
# ---


class SortField(StrEnum):
    """Sort the search by the specified field."""

    OPEN_DATE = "opendate"
    CLOSE_DATE = "closedate"
    ORGANIZATION_NAME = "organizationname"
    JOB_TITLE = "jobtitle"
    POSITION_TITLE = "positiontitle"
    OPENING_DATE = "openingdate"
    CLOSING_DATE = "closingdate"
    HO_NAME = "honame"
    SALARY_MIN = "salarymin"
    LOCATION = "location"
    DEPARTMENT = "department"
    TITLE = "title"
    AGENCY = "agency"
    SALARY = "salary"

    # Deprecated alias of CLOSE_DATE, kept for compatibility
    CLOSED_DATE = "closedate"


class SortDirection(StrEnum):
    """Sort the search by the SortField specified, in the direction specified."""

    ASC = "Asc"
    DESC = "Desc"


class WhoMayApply(StrEnum):
    """Filter the search by the specified candidate designation.

    `PUBLIC` finds jobs open to U.S. citizens and is the API's default. `STATUS` finds jobs open to current or former
    federal employees, and `ALL` finds both. `ALL` and `STATUS` require separate authorization from USAJOBS, so a
    standard API key may not return those jobs.
    """

    ALL = "All"
    PUBLIC = "Public"
    STATUS = "Status"


class FieldsMinMax(StrEnum):
    """Return the minimum or maximum number of fields for each result item."""

    MIN = "Min"  # Return only the job summary
    FULL = "Full"


class HiringPath(StrEnum):
    """Filter search results by the specified hiring path(s)."""

    PUBLIC = "public"
    VET = "vet"
    N_GUARD = "nguard"
    DISABILITY = "disability"
    NATIVE = "native"
    M_SPOUSE = "mspouse"
    STUDENT = "student"
    SES = "ses"
    PEACE = "peace"
    OVERSEAS = "overseas"
    FED_INTERNAL_SEARCH = "fed-internal-search"
    FED_INTERNAL_NO_SEARCH = "fed-internal-nosearch"
    GRADUATES = "graduates"
    FED_EXCEPTED = "fed-excepted"
    FED_COMPETITIVE = "fed-competitive"
    FED_TRANSITION = "fed-transition"
    LAND = "land"
    SPECIAL_AUTHORITIES = "special-authorities"
    NO_PUBLIC = "nopublic"


class TravelPercentage(StrEnum):
    """Travel requirement codes (enabled values from `/api/codelist/travelpercentages`)."""

    NOT_REQUIRED = "0"
    OCCASIONAL = "1"
    UP_TO_25_PERCENT = "2"
    UP_TO_50_PERCENT = "5"
    UP_TO_75_PERCENT = "7"
    OVER_75_PERCENT = "8"


class PositionScheduleType(StrEnum):
    """Work schedule codes (enabled values from `/api/codelist/positionscheduletypes`)."""

    FULL_TIME = "1"
    PART_TIME = "2"
    SHIFT_WORK = "3"
    INTERMITTENT = "4"
    JOB_SHARING = "5"
    MULTIPLE_SCHEDULES = "6"


class SecurityClearance(StrEnum):
    """Security clearance codes (enabled values from `/api/codelist/securityclearances`)."""

    NOT_REQUIRED = "0"
    CONFIDENTIAL = "1"
    SECRET = "2"
    TOP_SECRET = "3"
    SENSITIVE_COMPARTMENTED_INFORMATION = "4"
    Q_ACCESS_AUTHORIZATION = "5"
    L_ACCESS_AUTHORIZATION = "7"
    OTHER = "8"


class PositionOfferingTypeCode(StrEnum):
    """Appointment type codes (enabled values from `/api/codelist/positionofferingtypes`)."""

    PERMANENT = "15317"
    TEMPORARY = "15318"
    TERM = "15319"
    DETAIL = "15320"
    TEMPORARY_PROMOTION = "15321"
    SEASONAL = "15322"
    SUMMER = "15323"
    RECENT_GRADUATES = "15326"
    MULTIPLE = "15327"
    INTERNSHIPS = "15328"
    INTERMITTENT = "15522"
    ICTAP_ONLY = "15667"
    AGENCY_EMPLOYEES_ONLY = "15668"
    TELEWORK = "15669"


class RateIntervalCode(StrEnum):
    """Pay rate interval codes (values from `/api/codelist/remunerationrateintervalcodes`)."""

    BI_WEEKLY = "BW"
    FEE_BASIS = "FB"
    PER_YEAR = "PA"
    PER_DAY = "PD"
    PER_HOUR = "PH"
    PER_MONTH = "PM"
    PIECE_WORK = "PW"
    STUDENT_STIPEND_PAID = "ST"
    SCHOOL_YEAR = "SY"
    WITHOUT_COMPENSATION = "WC"


class MissionCriticalTag(StrEnum):
    """Mission critical occupation codes (enabled values from `/api/codelist/missioncriticalcodes`)."""

    CYBER_SECURITY = "01"
    DATA_SCIENTIST = "02"
    ECONOMIST = "03"
    PRIVACY = "04"
    PROGRAM_PROJECT_MANAGEMENT = "05"
    GRANTS_MANAGEMENT = "06"
    STEM = "07"
    INTELLIGENCE = "08"


# Lenient response types: known codes parse to enum members, unrecognized codes stay plain strings
# ---

_HiringPathOrStr = Annotated[HiringPath | str, Field(union_mode="left_to_right")]
_TravelPercentageOrStr = Annotated[
    TravelPercentage | str, Field(union_mode="left_to_right")
]
_PositionScheduleTypeOrStr = Annotated[
    PositionScheduleType | str, Field(union_mode="left_to_right")
]
_PositionOfferingTypeCodeOrStr = Annotated[
    PositionOfferingTypeCode | str, Field(union_mode="left_to_right")
]
_RateIntervalCodeOrStr = Annotated[
    RateIntervalCode | str, Field(union_mode="left_to_right")
]
_MissionCriticalTagOrStr = Annotated[
    MissionCriticalTag | str, Field(union_mode="left_to_right")
]


# Endpoint declaration
# ---
class SearchEndpoint(BaseModel):
    """
    Declarative wrapper around the [Job Search API](https://developer.usajobs.gov/api-reference/get-api-search).
    """

    METHOD: str = "GET"
    PATH: str = "/api/search"

    class Params(BaseModel):
        """Declarative definition of the endpoint's query parameters."""

        model_config = ConfigDict(frozen=True, extra="forbid", populate_by_name=True)

        keyword: str | None = Field(
            default=None,
            validation_alias=AliasChoices("keyword", "Keyword"),
            serialization_alias="Keyword",
            description="Issues search to find hits based on a keyword. Optional. Keyword will search for all of the words specified (or synonyms of the word) throughout the job announcement.",
            examples=["https://data.usajobs.gov/api/search?Keyword=Software"],
        )
        position_title: str | None = Field(
            default=None,
            validation_alias=AliasChoices("position_title", "PositionTitle"),
            serialization_alias="PositionTitle",
            description="""
            Issues search to find hits in the title of the job.

            This is the job title - e.g. IT Specialist, Psychologist, etc. The title search will be treated as 'contains' and will select all job announcements where the job title contains the value provided.""",
            examples=[
                "The following query will return all job announcements with 'psychologist' or a synonym of psychologist in the title: 'https://data.usajobs.gov/api/Search?PositionTitle=Psychologist'",
                "The following query will return all job announcements with 'Electrical Engineer'' in the title: 'https://data.usajobs.gov/api/Search?PositionTitle=Electrical%20Engineer'",
            ],
        )

        remuneration_min: int | None = Field(
            default=None,
            validation_alias=AliasChoices(
                "remuneration_min", "RemunerationMinimumAmount"
            ),
            serialization_alias="RemunerationMinimumAmount",
            description="""
            Issues search to find hits with the minimum salary specified.

            Jobs are placed in salary buckets: $0-$24,999, $25,000-$49,999, $50,000-$74,999, $75,000-$99,999, $100,000-$124,999, $125,000-$149,999, $150,000-$174,999, $175,000-$199,999 and $200,000 or greater. So a search with a minimum salary of $15,500 will return jobs with a minimum salary in the $0-$24,999 range.""",
            examples=[
                "https://data.usajobs.gov/api/Search?RemunerationMinimumAmount=15000"
            ],
            ge=0,
        )
        remuneration_max: int | None = Field(
            default=None,
            validation_alias=AliasChoices(
                "remuneration_max", "RemunerationMaximumAmount"
            ),
            serialization_alias="RemunerationMaximumAmount",
            description="""
            Issues search to find hits with the maximum salary specified.

            Jobs are placed in salary buckets: $0-$24,999, $25,000-$49,999, $50,000-$74,999, $75,000-$99,999, $100,000-$124,999, $125,000-$149,999, $150,000-$174,999, $175,000-$199,999 and $200,000 or greater. So a search with a maximum salary of $72,000 will return jobs with a maximum salary in the $50,000-$74,999 range.
            """,
            examples=[
                "https://data.usajobs.gov/api/Search?RemunerationMinimumAmount=26000&RemunerationMaximumAmount=85000"
            ],
            gt=0,
        )

        pay_grade_high: Annotated[str | None, AfterValidator(isvalid_pay_grade)] = (
            Field(
                default=None,
                validation_alias=AliasChoices("pay_grade_high", "PayGradeHigh"),
                serialization_alias="PayGradeHigh",
                description="""
                Issues search to find hits with the maximum pay grade specified. Must be 01 through 15. This is the ending grade for the job. (Caution: Fed speak ahead but it cannot be helped.) The grade along with series is used by the Federal government to categorize and define jobs.

                For more information on what series and grade are, please visit: https://help.usajobs.gov/index.php/What_is_a_series_and_or_grade%3F.

                However, grade is also used to define salary. USAJOBS search uses grades for the General Schedule (GS) pay plan ( http://www.opm.gov/policy-data-oversight/pay-leave/salaries-wages).

                For jobs that use a different pay plan than the GS schedule, USAJOBS will derive the corresponding grade by using the minimum and maximum salary and the wages for the GS schedule for the Rest of the United States (for 2014, see: http//www.opm.gov/policy-data-oversight/pay-leave/salaries-wages/salary-tables/14Tables/html/RUS.aspx).

                For federal employees, especially those who have a GS pay plan, searching by grade is extremely useful since they would already know which grades they are or qualify for. However, for non-GS employees, searching by salary is much simpler.
                """,
                examples=["https://data.usajobs.gov/api/Search?PayGradeHigh=07"],
            )
        )
        pay_grade_low: Annotated[str | None, AfterValidator(isvalid_pay_grade)] = Field(
            default=None,
            validation_alias=AliasChoices("pay_grade_low", "PayGradeLow"),
            serialization_alias="PayGradeLow",
            description="Issues search to find hits with the minimum pay grade specified. Must be 01 through 15. This is the beginning grade for the job. See PayGradeHigh for more information.",
            examples=[
                "https://data.usajobs.gov/api/Search?PayGradeLow=04",
                "https://data.usajobs.gov/api/Search?PayGradeLow=07&PayGradeHigh=09",
            ],
        )

        job_category_codes: list[str] = Field(
            default_factory=list,
            validation_alias=AliasChoices("job_category_codes", "JobCategoryCode"),
            serialization_alias="JobCategoryCode",
            description="Issues a search to find hits with the job category series specified.",
            examples=["https://data.usajobs.gov/api/Search?JobCategoryCode=0830"],
        )
        position_schedule_type_codes: list[PositionScheduleType] = Field(
            default_factory=list,
            validation_alias=AliasChoices(
                "position_schedule_type_codes", "PositionScheduleTypeCode"
            ),
            serialization_alias="PositionScheduleTypeCode",
            description="Issues a search to find hits for jobs matching the specified job schedule. This field is also known as work schedule.",
            examples=["https://data.usajobs.gov/api/Search?PositionScheduleTypeCode=4"],
        )
        position_offering_type_codes: list[PositionOfferingTypeCode] = Field(
            default_factory=list,
            validation_alias=AliasChoices(
                "position_offering_type_codes", "PositionOfferingTypeCode"
            ),
            serialization_alias="PositionOfferingTypeCode",
            description="Issues a search to find jobs within the specified type. This field is also known as Work Type.",
        )

        organizations: list[str] = Field(
            default_factory=list,
            validation_alias=AliasChoices("organizations", "Organization"),
            serialization_alias="Organization",
            description="Issues a search to find jobs for the specified agency using the Agency Subelement Code.",
            examples=["https://data.usajobs.gov/api/Search?Organization=TR"],
        )

        location_names: list[str] = Field(
            default_factory=list,
            validation_alias=AliasChoices("location_names", "LocationName"),
            serialization_alias="LocationName",
            description="Issues a search to find hits within the specified location. This is the city or military installation name. LocationName simplifies location based search as the user does not need to know or account for each and every Location Code. LocationName will search for all location codes and ZIP codes that have that specific description.",
            examples=[
                "https://data.usajobs.gov/api/Search?LocationName=Washington%20DC,%20District%20of%20Columbia",
                "https://data.usajobs.gov/api/Search?LocationName=Atlanta,%20Georgia",
            ],
        )

        travel_percentages: list[TravelPercentage] = Field(
            default_factory=list,
            validation_alias=AliasChoices("travel_percentages", "TravelPercentage"),
            serialization_alias="TravelPercentage",
            description="Issues a search to find hits for jobs matching the specified travel level.",
            examples=[
                "https://data.usajobs.gov/api/Search?TravelPercentage=0",
                "https://data.usajobs.gov/api/Search?TravelPercentage=7",
            ],
        )
        relocation_indicator: bool | None = Field(
            default=None,
            validation_alias=AliasChoices(
                "relocation_indicator", "RelocationIndicator"
            ),
            serialization_alias="RelocationIndicator",
            description="Issues a search to find hits for jobs matching the relocation filter.",
        )
        security_clearances: list[SecurityClearance] = Field(
            default_factory=list,
            validation_alias=AliasChoices(
                "security_clearances", "SecurityClearanceRequired"
            ),
            serialization_alias="SecurityClearanceRequired",
            description="Issues a search to find hits for jobs matching the specified security clearance.",
            examples=[
                "https://data.usajobs.gov/api/Search?SecurityClearanceRequired=1"
            ],
        )

        supervisory_status: str | None = Field(
            default=None,
            validation_alias=AliasChoices("supervisory_status", "SupervisoryStatus"),
            serialization_alias="SupervisoryStatus",
            description="Issues a search to find hits for jobs matching the specified supervisory status.",
        )

        days_since_posted: Annotated[
            int | None,
            Field(
                validation_alias=AliasChoices("days_since_posted", "DatePosted"),
                serialization_alias="DatePosted",
                description="Issues a search to find hits for jobs that were posted within the number of days specified.",
                strict=True,
                ge=0,
                le=60,
            ),
        ] = None
        job_grade_codes: list[str] = Field(
            default_factory=list,
            validation_alias=AliasChoices("job_grade_codes", "JobGradeCode"),
            serialization_alias="JobGradeCode",
            description="Issues a search to find hits for jobs matching the grade code specified. This field is also known as Pay Plan.",
        )

        sort_field: SortField | None = Field(
            default=None,
            validation_alias=AliasChoices("sort_field", "SortField"),
            serialization_alias="SortField",
            description="Issues a search that will be sorted by the specified field.",
            examples=[
                "https://data.usajobs.gov/api/Search?PositionTitle=Electrical&SortField=PositionTitle"
            ],
        )
        sort_direction: SortDirection | None = Field(
            default=None,
            validation_alias=AliasChoices("sort_direction", "SortDirection"),
            serialization_alias="SortDirection",
            description="Issues a search that will be sorted by the SortField specified, in the direction specified.",
        )

        page: Annotated[
            int | None,
            Field(
                validation_alias=AliasChoices("page", "Page"),
                serialization_alias="Page",
                description="Issues a search to pull the paged results specified.",
                strict=True,
                ge=1,
            ),
        ] = None
        results_per_page: Annotated[
            int | None,
            Field(
                validation_alias=AliasChoices("results_per_page", "ResultsPerPage"),
                serialization_alias="ResultsPerPage",
                description="Issues a search and returns the page size specified. In this example, 25 jobs will be return for the first page.",
                strict=True,
                ge=1,
                le=500,
            ),
        ] = None

        who_may_apply: WhoMayApply | None = Field(
            default=None,
            validation_alias=AliasChoices("who_may_apply", "WhoMayApply"),
            serialization_alias="WhoMayApply",
            description="Issues a search to find hits based on the desired candidate designation. In this case, public will find jobs that U.S. citizens can apply for. All and Status require separate authorization from USAJOBS; searches default to Public.",
            examples=["https://data.usajobs.gov/api/Search?WhoMayApply=public"],
        )

        radius: Annotated[
            int | None,
            Field(
                validation_alias=AliasChoices("radius", "Radius"),
                serialization_alias="Radius",
                description="Issues a search when used along with LocationName, will expand the locations, based on the radius specified.",
                examples=[
                    "https://data.usajobs.gov/api/Search?LocationName=Norfolk%20Virginia&Radius=75"
                ],
                strict=True,
                gt=0,
            ),
        ] = None
        fields: FieldsMinMax | None = Field(
            default=None,
            validation_alias=AliasChoices("fields", "Fields"),
            serialization_alias="Fields",
            description="Issues a search that will return the minimum fields or maximum number of fields in the job. Min returns only the job summary.",
            examples=[
                "https://data.usajobs.gov/api/Search?TravelPercentage=7&Fields=full",
                "https://data.usajobs.gov/api/Search?SecurityClearanceRequired=1&Fields=full",
            ],
        )

        salary_buckets: list[int] = Field(
            default_factory=list,
            validation_alias=AliasChoices("salary_buckets", "SalaryBucket"),
            serialization_alias="SalaryBucket",
            description="Issues a search that will find hits for salaries matching the grouping specified. Buckets are assigned based on salary ranges.",
        )
        grade_buckets: list[int] = Field(
            default_factory=list,
            validation_alias=AliasChoices("grade_buckets", "GradeBucket"),
            serialization_alias="GradeBucket",
            description="Issues a search that will find hits for grades that match the grouping specified.",
        )

        hiring_paths: list[HiringPath] = Field(
            default_factory=list,
            validation_alias=AliasChoices("hiring_paths", "HiringPath"),
            serialization_alias="HiringPath",
            description="Issues a search that will find hits for hiring paths that match the hiring paths specified.",
            examples=["https://data.usajobs.gov/api/Search?HiringPath=public"],
        )

        mission_critical_tags: list[_MissionCriticalTagOrStr] = Field(
            default_factory=list,
            validation_alias=AliasChoices(
                "mission_critical_tags", "MissionCriticalTags"
            ),
            serialization_alias="MissionCriticalTags",
            description="Issues a search that will find hits for mission critical tags that match the grouping specified. Use `MissionCriticalTag` codes (e.g. `07` for STEM) or agency-defined tags (e.g. `NatSec`); tag names such as `STEM` do not match.",
            examples=[
                "https://data.usajobs.gov/api/Search?MissionCriticalTags=07&Fields=full"
            ],
        )

        position_sensitivities: list[Annotated[int, Field(ge=1, le=7)]] = Field(
            default_factory=list,
            validation_alias=AliasChoices(
                "position_sensitivities", "PositionSensitivity"
            ),
            serialization_alias="PositionSensitivity",
            description="Issues a search that will find hits for jobs matching the position sensitivity and risk specified.",
            examples=["https://data.usajobs.gov/api/Search?PositionSensitivity=1"],
        )

        remote_indicator: bool | None = Field(
            default=None,
            validation_alias=AliasChoices("remote_indicator", "RemoteIndicator"),
            serialization_alias="RemoteIndicator",
            description="Issues a search to find hits for jobs matching the remote filter.",
        )

        # Deprecated names, kept for compatibility
        _RENAMED: ClassVar[dict[str, str]] = {
            "organization": "organizations",
            "travel_percentage": "travel_percentages",
            "relocation": "relocation_indicator",
            "security_clearance_required": "security_clearances",
            "salary_bucket": "salary_buckets",
            "grade_bucket": "grade_buckets",
            "position_sensitivity": "position_sensitivities",
        }

        @model_validator(mode="before")
        @classmethod
        def _accept_deprecated_names(cls, data: Any) -> Any:
            """Accept the deprecated parameter names, warning when one is used."""

            return _rename_deprecated_keys(cls, data, cls._RENAMED)

        @property
        @deprecated("Use `organizations` instead.")
        def organization(self) -> list[str]:
            """Deprecated alias of `organizations`."""
            return self.organizations

        @property
        @deprecated("Use `travel_percentages` instead.")
        def travel_percentage(self) -> list[TravelPercentage]:
            """Deprecated alias of `travel_percentages`."""
            return self.travel_percentages

        @property
        @deprecated("Use `relocation_indicator` instead.")
        def relocation(self) -> bool | None:
            """Deprecated alias of `relocation_indicator`."""
            return self.relocation_indicator

        @property
        @deprecated("Use `security_clearances` instead.")
        def security_clearance_required(self) -> list[SecurityClearance]:
            """Deprecated alias of `security_clearances`."""
            return self.security_clearances

        @property
        @deprecated("Use `salary_buckets` instead.")
        def salary_bucket(self) -> list[int]:
            """Deprecated alias of `salary_buckets`."""
            return self.salary_buckets

        @property
        @deprecated("Use `grade_buckets` instead.")
        def grade_bucket(self) -> list[int]:
            """Deprecated alias of `grade_buckets`."""
            return self.grade_buckets

        @property
        @deprecated("Use `position_sensitivities` instead.")
        def position_sensitivity(self) -> list[int]:
            """Deprecated alias of `position_sensitivities`."""
            return self.position_sensitivities

        @model_validator(mode="after")
        def _radius_requires_location(self) -> SearchEndpoint.Params:
            """Only use radius filters when a location is provided."""
            if self.radius is not None and not self.location_names:
                raise ValueError("Radius requires at least one LocationName.")
            return self

        @field_validator(
            "position_schedule_type_codes",
            "position_offering_type_codes",
            "travel_percentages",
            "security_clearances",
            mode="before",
        )
        @classmethod
        def _int_codes_to_str(cls, value: Any) -> Any:
            """Accept integer codes (e.g. `1`) for the string-valued code enums."""

            if isinstance(value, list):
                return [
                    str(v) if isinstance(v, int) and not isinstance(v, bool) else v
                    for v in value
                ]
            return value

        @field_validator("remuneration_max")
        @classmethod
        def _check_min_le_max(cls, v: int | None, info: ValidationInfo) -> int | None:
            """Validate that remuneration max is >= remuneration min."""
            mn = info.data.get("remuneration_min")
            if v is not None and mn is not None and v < mn:
                raise ValueError(
                    "RemunerationMaximumAmount must be >= RemunerationMinimumAmount."
                )
            return v

        def to_params(self) -> dict[str, str]:
            """Return the serialized query-parameter dictionary."""
            return _dump_by_alias(self)

    # Response shapes
    # ---

    class JobCategory(BaseModel):
        """Represents a job series classification associated with a posting."""

        code: str | None = Field(default=None, alias="Code")
        name: str | None = Field(default=None, alias="Name")

    class JobGrade(BaseModel):
        """Represents the job grade (e.g. GS) tied to the posting."""

        code: str | None = Field(default=None, alias="Code")
        current_grade: str | None = Field(default=None, alias="CurrentGrade")

    class PositionSchedule(BaseModel):
        """Represents the work schedule for the position."""

        code: _PositionScheduleTypeOrStr | None = Field(default=None, alias="Code")
        name: str | None = Field(default=None, alias="Name")

    class PositionOfferingType(BaseModel):
        """Represents the appointment type (e.g. permanent, term)."""

        code: _PositionOfferingTypeCodeOrStr | None = Field(default=None, alias="Code")
        name: str | None = Field(default=None, alias="Name")

    class PositionRemuneration(BaseModel):
        """Represents a salary range entry for the position."""

        minimum: float | None = Field(default=None, alias="MinimumRange")
        maximum: float | None = Field(default=None, alias="MaximumRange")
        rate_interval_code: _RateIntervalCodeOrStr | None = Field(
            default=None, alias="RateIntervalCode"
        )
        description: str | None = Field(default=None, alias="Description")

        @field_validator("minimum", "maximum", mode="before")
        @classmethod
        def _normalize_amount(cls, value: Any) -> float | None:
            """Normalize remuneration amounts to floats."""

            if value in (None, ""):
                return None
            if isinstance(value, (int, float)):
                return float(value)
            if isinstance(value, str):
                cleaned = value.replace(",", "").replace("$", "").strip()
                if not cleaned:
                    return None
                try:
                    return float(cleaned)
                except ValueError:
                    return None
            return None

    class JobLocation(BaseModel):
        """Represents a structured job location entry."""

        name: str | None = Field(default=None, alias="LocationName")
        code: str | None = Field(default=None, alias="LocationCode")
        country_code: str | None = Field(default=None, alias="CountryCode")
        state_code: str | None = Field(default=None, alias="CountrySubDivisionCode")
        city_name: str | None = Field(default=None, alias="CityName")
        latitude: float | None = Field(default=None, alias="Latitude")
        longitude: float | None = Field(default=None, alias="Longitude")

        @field_validator("latitude", "longitude", mode="before")
        @classmethod
        def _normalize_coordinate(cls, value: Any) -> float | None:
            """Normalize coordinate values to floats."""

            if value in (None, ""):
                return None
            try:
                return float(value)
            except TypeError, ValueError:
                return None

    class WhoMayApplyInfo(BaseModel):
        """Represents the structured WhoMayApply block."""

        name: str | None = Field(default=None, alias="Name")
        code: str | None = Field(default=None, alias="Code")

    class PositionFormattedDescription(BaseModel):
        """Represents a quick summary of the job opportunity announcement."""

        content: str | None = Field(default=None, alias="Content")
        label: str | None = Field(default=None, alias="Label")
        label_description: str | None = Field(default=None, alias="LabelDescription")

        @property
        @deprecated("Use `label_description` instead.")
        def label_desc(self) -> str | None:
            """Deprecated alias of `label_description`."""
            return self.label_description

    # Deprecated alias of PositionFormattedDescription, kept for compatibility
    PositionFormatDesc = PositionFormattedDescription

    class UserAreaDetails(BaseModel):
        """Represents metadata stored under the UserArea.Details field."""

        major_duties: list[str] | None = Field(
            default=None,
            alias="MajorDuties",
            description="Description of the duties of the job.",
        )
        education: str | None = Field(
            default=None,
            alias="Education",
            description="Education required or preferred by applicants.",
        )
        requirements: str | None = Field(
            default=None,
            alias="Requirements",
            description="Key Requirements of the job opportunity.",
        )
        evaluations: str | None = Field(
            default=None,
            alias="Evaluations",
            description="Qualification requirements of the job opportunity.",
        )
        how_to_apply: str | None = Field(
            default=None,
            alias="HowToApply",
            description="Description of the steps to take to apply for the job opportunity.",
        )
        what_to_expect_next: str | None = Field(
            default=None,
            alias="WhatToExpectNext",
            description="Description of what can be expected during the application process.",
        )
        required_documents: str | None = Field(
            default=None,
            alias="RequiredDocuments",
            description="Required documents when applying for the job opportunity.",
        )
        benefits: str | None = Field(
            default=None,
            alias="Benefits",
            description="Benefits being offered as part of the job opportunity.",
        )
        benefits_url: str | None = Field(
            default=None,
            alias="BenefitsUrl",
            description="URL to view benefit details being offered.",
        )
        other_information: str | None = Field(
            default=None,
            alias="OtherInformation",
            description="Additional information about the job opportunity.",
        )
        key_requirements: list[str] = Field(
            default_factory=list,
            alias="KeyRequirements",
            description="List of requirements for the job opportunity.",
        )
        job_summary: str | None = Field(
            default=None,
            alias="JobSummary",
            description="Summary of the job opportunity.",
        )

        who_may_apply: SearchEndpoint.WhoMayApplyInfo | None = Field(
            default=None,
            alias="WhoMayApply",
            description="Object that contains values for name and code of who may apply to the job opportunity.",
        )

        low_grade: str | None = Field(
            default=None,
            alias="LowGrade",
            description="Lowest potential grade level for the job opportunity.",
        )
        high_grade: str | None = Field(
            default=None,
            alias="HighGrade",
            description="Highest potential grade level for the job opportunity.",
        )

        sub_agency_name: str | None = Field(
            default=None,
            alias="SubAgencyName",
            description="Name of the sub agency.",
        )
        organization_codes: str | None = Field(
            default=None,
            alias="OrganizationCodes",
            description="Organization codes separated by a slash (/).",
        )

        adjudication_types: list[str] = Field(
            default_factory=list,
            alias="AdjudicationType",
            description="Types of background adjudication required (e.g. Suitability/Fitness, National security).",
        )
        agency_contact_email: str | None = Field(
            default=None,
            alias="AgencyContactEmail",
            description="Email address of the agency contact.",
        )
        agency_contact_phone: str | None = Field(
            default=None,
            alias="AgencyContactPhone",
            description="Phone number of the agency contact.",
        )
        agency_contact_website: str | None = Field(
            default=None,
            alias="AgencyContactWebsite",
            description="Website of the agency contact.",
        )
        agency_marketing_statement: str | None = Field(
            default=None,
            alias="AgencyMarketingStatement",
            description="Agency description and marketing statement.",
        )
        announcement_closing_type: str | None = Field(
            default=None,
            alias="AnnouncementClosingType",
            description="Code for how the announcement closes.",
        )
        announcement_closing_type_option: str | None = Field(
            default=None,
            alias="AnnouncementClosingTypeOption",
            description="Option value for the announcement closing type (e.g. an applicant cap).",
        )
        apply_online_url: str | None = Field(
            default=None,
            alias="ApplyOnlineUrl",
            description="URL of the online application.",
        )
        bargaining_unit_status: bool | None = Field(
            default=None,
            alias="BargainingUnitStatus",
            description="Whether the position is in a bargaining unit.",
        )
        bargaining_unit_status_text: str | None = Field(
            default=None,
            alias="BargainingUnitStatusAdditionalText",
            description="Additional bargaining unit details.",
        )
        benefits_display_default_text: bool | None = Field(
            default=None,
            alias="BenefitsDisplayDefaultText",
            description="Whether the default benefits text is displayed.",
        )
        commute_distance: str | None = Field(
            default=None,
            alias="CommuteDistance",
            description="Commuting distance for the position.",
        )
        detail_status_url: str | None = Field(
            default=None,
            alias="DetailStatusUrl",
            description="URL to check application status.",
        )
        drug_test_required: bool | None = Field(
            default=None,
            alias="DrugTestRequired",
            description="Whether a drug test is required.",
        )
        financial_disclosure: bool | None = Field(
            default=None,
            alias="FinancialDisclosure",
            description="Whether a financial disclosure is required.",
        )
        financial_disclosure_text: str | None = Field(
            default=None,
            alias="FinancialDisclosureAdditionalText",
            description="Additional financial disclosure details.",
        )
        hiring_paths: list[_HiringPathOrStr] = Field(
            default_factory=list,
            alias="HiringPath",
            description="Hiring path codes. Known codes are `HiringPath` members; unrecognized codes are kept as plain strings.",
        )
        hiring_paths_display: list[str] = Field(
            default_factory=list,
            alias="HiringPathDisplay",
            description="Display names of the hiring paths.",
        )
        mission_critical_tags: list[_MissionCriticalTagOrStr] = Field(
            default_factory=list,
            alias="MCOTags",
            description="Mission critical occupation tags. Known codes are `MissionCriticalTag` members; other tags are kept as plain strings.",
        )
        preview_questionnaire_url: str | None = Field(
            default=None,
            # The live API spells this key `PreviewQuestionnaireurl`
            validation_alias=AliasChoices(
                "PreviewQuestionnaireurl", "PreviewQuestionnaireUrl"
            ),
            serialization_alias="PreviewQuestionnaireUrl",
            description="URL to preview the assessment questionnaire.",
        )
        promotion_potential: str | None = Field(
            default=None,
            alias="PromotionPotential",
            description="Highest grade the position can be promoted to.",
        )
        promotion_potential_text: str | None = Field(
            default=None,
            alias="PromotionPotentialAdditionalText",
            description="Additional promotion potential details.",
        )
        relocation: bool | None = Field(
            default=None,
            alias="Relocation",
            description="Whether relocation expenses are reimbursed.",
        )
        remote_indicator: bool | None = Field(
            default=None,
            alias="RemoteIndicator",
            description="Whether the position is remote.",
        )
        second_announcement_control_number: str | None = Field(
            default=None,
            alias="SecondAnnouncementUrl",
            description="Control number of a related second announcement.",
        )
        security_clearance: str | None = Field(
            default=None,
            alias="SecurityClearance",
            description="Security clearance required for the position.",
        )
        service_type: str | None = Field(
            default=None,
            alias="ServiceType",
            description="Service type code (e.g. competitive, excepted).",
        )
        telework_eligible: bool | None = Field(
            default=None,
            alias="TeleworkEligible",
            description="Whether the position is telework eligible.",
        )
        total_openings: str | None = Field(
            default=None,
            alias="TotalOpenings",
            description="Number of openings (a number, or a word such as Few or Many).",
        )
        travel_code: _TravelPercentageOrStr | None = Field(
            default=None,
            alias="TravelCode",
            description="Travel requirement code (see the TravelPercentage parameter).",
        )
        within_area: bool | None = Field(
            default=None,
            alias="WithinArea",
            description="Whether the position is limited to applicants within the area.",
        )
        position_sensitivity: str | None = Field(
            default=None,
            # The live API misspells this key as `PositionSensitivitiy`
            validation_alias=AliasChoices(
                "PositionSensitivitiy", "PositionSensitivity"
            ),
            serialization_alias="PositionSensitivity",
            description="Position sensitivity and risk level.",
        )

        @field_validator(
            "drug_test_required", "relocation", "within_area", mode="before"
        )
        @classmethod
        def _normalize_str_bool(cls, value: None | bool | str) -> bool | None:
            """Coerce the API's `"True"`/`"False"` strings to `bool`; blank or unrecognized values become `None`."""

            return _normalize_response_bool(value)

        @property
        @deprecated("Use `major_duties` instead.")
        def duties(self) -> list[str] | None:
            """Deprecated alias of `major_duties`."""
            return self.major_duties

        @property
        @deprecated("Use `how_to_apply` instead.")
        def how_apply(self) -> str | None:
            """Deprecated alias of `how_to_apply`."""
            return self.how_to_apply

        @property
        @deprecated("Use `what_to_expect_next` instead.")
        def what_next(self) -> str | None:
            """Deprecated alias of `what_to_expect_next`."""
            return self.what_to_expect_next

        @property
        @deprecated("Use `required_documents` instead.")
        def req_docs(self) -> str | None:
            """Deprecated alias of `required_documents`."""
            return self.required_documents

        @property
        @deprecated("Use `other_information` instead.")
        def other_info(self) -> str | None:
            """Deprecated alias of `other_information`."""
            return self.other_information

        @property
        @deprecated("Use `key_requirements` instead.")
        def key_reqs(self) -> list[str]:
            """Deprecated alias of `key_requirements`."""
            return self.key_requirements

        @property
        @deprecated("Use `sub_agency_name` instead.")
        def sub_agency(self) -> str | None:
            """Deprecated alias of `sub_agency_name`."""
            return self.sub_agency_name

        @property
        @deprecated("Use `organization_codes` instead.")
        def org_codes(self) -> str | None:
            """Deprecated alias of `organization_codes`."""
            return self.organization_codes

    class UserArea(BaseModel):
        """Wrapper for additional USAJOBS metadata."""

        details: SearchEndpoint.UserAreaDetails | None = Field(
            default=None, alias="Details"
        )
        is_radial_search: bool | None = Field(
            default=None,
            alias="IsRadialSearch",
            description="Was a radial search preformed.",
        )

    class JOADescriptor(BaseModel):
        position_id: str | None = Field(
            default=None, alias="PositionID", description="Job Announcement Number"
        )
        position_title: str | None = Field(
            default=None,
            alias="PositionTitle",
            description="Title of the job offering.",
        )
        position_uri: str | None = Field(
            default=None,
            alias="PositionURI",
            description="URI to view the job offering.",
        )
        apply_uri: list[str] = Field(
            default_factory=list,
            alias="ApplyURI",
            description="URI to apply for the job offering.",
        )

        locations_display: str | None = Field(
            default=None, alias="PositionLocationDisplay"
        )
        locations: list[SearchEndpoint.JobLocation] = Field(
            default_factory=list,
            alias="PositionLocation",
            description="Contains values for location name, country, country subdivision, city, latitude and longitude.",
        )

        organization_name: str | None = Field(
            default=None,
            alias="OrganizationName",
            description="Name of the organization or agency offering the position.",
        )
        department_name: str | None = Field(
            default=None,
            alias="DepartmentName",
            description="Name of the department within the organization or agency offering the position.",
        )

        job_categories: list[SearchEndpoint.JobCategory] = Field(
            default_factory=list,
            alias="JobCategory",
            description="List of job category objects that contain values for name and code.",
        )
        job_grades: list[SearchEndpoint.JobGrade] = Field(
            default_factory=list,
            alias="JobGrade",
            description="List of job grade objects that contains an code value. This field is also known as Pay Plan.",
        )
        position_schedules: list[SearchEndpoint.PositionSchedule] = Field(
            default_factory=list,
            alias="PositionSchedule",
            description="List of position schedule objects that contains values for name and code.",
        )
        position_offerings: list[SearchEndpoint.PositionOfferingType] = Field(
            default_factory=list,
            alias="PositionOfferingType",
            description="List of position offering type objects that contains values for name and code. See PositionOfferingType in parameters above for list of code values.",
        )

        qualification_summary: str | None = Field(
            default=None,
            alias="QualificationSummary",
            description="Summary of qualifications for the job offering.",
        )

        position_remuneration: list[SearchEndpoint.PositionRemuneration] = Field(
            default_factory=list,
            alias="PositionRemuneration",
            description="List of position remuneration objects that contains MinimumRange, MaximumRange and RateIntervalCode. Gives the pay range and frequency.",
        )
        position_start_date: dt.date | None = Field(
            default=None,
            alias="PositionStartDate",
            description="The date the job opportunity will be open to applications.",
        )
        position_end_date: dt.date | None = Field(
            default=None,
            alias="PositionEndDate",
            description="Last date the job opportunity will be posted",
        )
        publication_start_date: dt.date | None = Field(
            default=None,
            alias="PublicationStartDate",
            description="Date the job opportunity is posted",
        )
        application_close_date: dt.date | None = Field(
            default=None,
            alias="ApplicationCloseDate",
            description="Last date applications will be accepted for the job opportunity",
        )

        position_formatted_descriptions: list[
            SearchEndpoint.PositionFormattedDescription
        ] = Field(
            default_factory=list,
            alias="PositionFormattedDescription",
            description="Provides quick summary of job opportunity.",
        )

        announcement_closing_type: str | None = Field(
            default=None,
            alias="AnnouncementClosingType",
            description="Code for how the announcement closes.",
        )
        announcement_closing_type_option: str | None = Field(
            default=None,
            alias="AnnouncementClosingTypeOption",
            description="Option value for the announcement closing type (e.g. an applicant cap).",
        )
        sub_agency: str | None = Field(
            default=None,
            alias="SubAgency",
            description="Name of the sub-agency offering the position.",
        )

        user_area: SearchEndpoint.UserArea | None = Field(
            default=None, alias="UserArea"
        )

        @field_validator(
            "position_start_date",
            "position_end_date",
            "publication_start_date",
            "application_close_date",
            mode="before",
        )
        @classmethod
        def _normalize_date_fields(
            cls, value: None | dt.datetime | dt.date | str
        ) -> dt.date | None:
            """Coerce date-like inputs to `datetime.date`."""

            return _normalize_date(value)

        @property
        @deprecated("Use `position_formatted_descriptions` instead.")
        def position_format_desc(
            self,
        ) -> list[SearchEndpoint.PositionFormattedDescription]:
            """Deprecated alias of `position_formatted_descriptions`."""
            return self.position_formatted_descriptions

        def summary(self) -> str | None:
            """Helper method returning the most descriptive summary for the job."""

            if self.user_area and self.user_area.details:
                details = self.user_area.details
                if self.user_area.details and details.job_summary:
                    return details.job_summary
            return self.qualification_summary

    class JOAItem(BaseModel):
        """Represents a job opportunity announcement object search result item."""

        id: int = Field(alias="MatchedObjectId", description="Control Number")
        details: SearchEndpoint.JOADescriptor = Field(alias="MatchedObjectDescriptor")
        rank: float | None = Field(default=None, alias="RelevanceRank")

    class Refinement(BaseModel):
        """A single facet value with its result count."""

        name: str | None = Field(default=None, alias="RefinementName")
        count: int | None = Field(default=None, alias="RefinementCount")
        token: str | None = Field(default=None, alias="RefinementToken")
        value: str | None = Field(default=None, alias="RefinementValue")

    class SearchResultUserArea(BaseModel):
        """Search-level metadata stored under SearchResult.UserArea."""

        number_of_pages: int | None = Field(
            default=None,
            alias="NumberOfPages",
            description="Number of result pages for the search.",
        )
        is_radial_search: bool | None = Field(
            default=None,
            alias="IsRadialSearch",
            description="Was a radial search performed.",
        )
        refiners: dict[str, list[SearchEndpoint.Refinement]] = Field(
            default_factory=dict,
            alias="Refiners",
            description="Facet counts keyed by refiner name (e.g. Organization, SalaryBucket).",
        )

    class SearchResult(BaseModel):
        """Model of paginated search results."""

        result_count: int | None = Field(
            default=None,
            alias="SearchResultCount",
            description="Number of records returned in response object.",
        )
        result_total: int | None = Field(
            default=None,
            alias="SearchResultCountAll",
            description="Total Number of records that matched search criteria.",
        )
        items: list[SearchEndpoint.JOAItem] = Field(
            default_factory=list,
            alias="SearchResultItems",
            description="Array of job opportunity announcement objects that matched search criteria.",
        )
        user_area: SearchEndpoint.SearchResultUserArea | None = Field(
            default=None,
            alias="UserArea",
            description="Search-level metadata such as page count and refiners.",
        )

    class Response(BaseModel):
        """Declarative definition of the endpoint's response object."""

        language: str | None = Field(
            default=None, alias="LanguageCode", description="Response Language"
        )
        params: SearchEndpoint.Params | None = Field(
            default=None,
            alias="SearchParameters",
            description="Query parameters echoed by the API, or `None` if the echo cannot be parsed.",
        )

        @field_validator("params", mode="wrap")
        @classmethod
        def _lenient_params(
            cls, value: Any, handler: ValidatorFunctionWrapHandler
        ) -> SearchEndpoint.Params | None:
            """Parse the echoed parameters without letting an unexpected echo fail the whole response."""

            try:
                return handler(value)
            except ValidationError:
                return None

        # Results are wrapped under SearchResult
        search_result: SearchEndpoint.SearchResult | None = Field(
            default=None, alias="SearchResult"
        )

        def jobs(self) -> list[SearchEndpoint.JOAItem]:
            """Helper method to directly expose search result items from the response object."""
            if not self.search_result:
                return []
            return self.search_result.items
