"""
Command line interface for the python-usajobsapi package.

This module powers the `usajobsapi` executable, so that a user can query the exposed endpoints from the command line.
"""

import argparse
import inspect
import json
import os
import sys
from enum import StrEnum
from typing import Any

import requests
from pydantic import BaseModel

from usajobsapi._version import __title__ as pkg_title
from usajobsapi._version import __version__ as pkg_version
from usajobsapi.client import USAJobsClient


class ACTIONS(StrEnum):
    TEXT = "announcementtext"
    SEARCH = "search"
    HISTORIC = "historicjoa"
    CODELIST = "codelist"


def _parse_json(value: str) -> dict[str, Any]:
    """Parse JSON-encoded argument data."""
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as exc:
        raise argparse.ArgumentTypeError(f"Invalid JSON payload: {exc}") from exc

    if not isinstance(parsed, dict):
        raise argparse.ArgumentTypeError(
            "JSON payload must decode to an object (dict)."
        )

    return parsed


def _build_parser() -> argparse.ArgumentParser:
    """Create the top-level argument parser for the CLI.

    Credentials default to the `USAJOBS_USER_AGENT` and `USAJOBS_API_KEY` environment variables, so that the API key
    need not appear in the command line.
    """
    parser = argparse.ArgumentParser(
        prog=pkg_title,
        description="USAJOBS REST API Command Line Interface.",
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {pkg_version}",
        help="Display the package version.",
    )

    parser.add_argument(
        "action",
        type=ACTIONS,
        choices=list(ACTIONS),
        help="Endpoint to query.",
    )
    parser.add_argument(
        "-d",
        "--data",
        type=_parse_json,
        default={},
        metavar="JSON",
        help="JSON-encoded parameters to pass to the selected endpoint.",
    )
    parser.add_argument(
        "-l",
        "--list",
        dest="code_list",
        default=None,
        metavar="NAME",
        help="Code list to query with the codelist action (e.g. hiringpaths).",
    )
    parser.add_argument(
        "--prettify", action="store_true", help="Prettify the JSON output."
    )

    parser.add_argument(
        "--no-ssl-verify",
        dest="ssl_verify",
        action="store_false",
        help="Disable TLS certificate verification.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=inspect.signature(USAJobsClient).parameters["timeout"].default,
        metavar="SECONDS",
        help="Request timeout in seconds. Defaults to the client default.",
    )

    parser.add_argument(
        "-A",
        "--user-agent",
        dest="auth_user",
        default=os.environ.get("USAJOBS_USER_AGENT"),
        metavar="EMAIL",
        help="Email address associated with the API key (User-Agent header). Defaults to $USAJOBS_USER_AGENT.",
    )
    parser.add_argument(
        "--auth-key",
        dest="auth_key",
        default=os.environ.get("USAJOBS_API_KEY"),
        metavar="KEY",
        help="API key used for authenticated requests. Defaults to $USAJOBS_API_KEY.",
    )

    return parser


def _query(client: USAJobsClient, args: argparse.Namespace) -> BaseModel:
    """Call the client method that matches the parsed action and return its response."""
    action: ACTIONS = args.action
    match action:
        case ACTIONS.TEXT:
            return client.announcement_text(**args.data)
        case ACTIONS.SEARCH:
            return client.search_jobs(**args.data)
        case ACTIONS.HISTORIC:
            return client.historic_joa(**args.data)
        case ACTIONS.CODELIST:
            return client.codelist(args.code_list, **args.data)


def main() -> None:
    """Run the CLI: parse arguments, query the selected endpoint and print the JSON response.

    Exits with status 1 and an error message (no traceback) on stderr when the request cannot be made or fails.
    """
    parser = _build_parser()
    args = parser.parse_args()
    if args.action == ACTIONS.CODELIST and not args.code_list:
        parser.error("the codelist action requires -l/--list NAME")

    client = USAJobsClient(
        ssl_verify=args.ssl_verify,
        timeout=args.timeout,
        auth_user=args.auth_user,
        auth_key=args.auth_key,
    )

    try:
        resp = _query(client, args)
    except (ValueError, requests.RequestException) as exc:
        # ValueError covers invalid parameters (pydantic) and missing credentials
        print(f"{pkg_title}: error: {exc}", file=sys.stderr)
        sys.exit(1)

    if args.prettify:
        print(resp.model_dump_json(indent=2))
    else:
        print(resp.model_dump_json())
