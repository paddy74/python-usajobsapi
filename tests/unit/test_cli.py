"""Unit tests for the CLI entry points."""

import argparse
import json
import sys
from typing import Any, ClassVar

import pytest
import requests
from pydantic import BaseModel

from usajobsapi import cli


class DummyResponse(BaseModel):
    """Lightweight response model used to emulate client responses."""

    payload: dict[str, Any]


class FakeClient:
    """Test double for ``USAJobsClient`` used to capture CLI interactions."""

    instances: ClassVar[list[FakeClient]] = []

    def __init__(
        self,
        url: str | None = "https://data.usajobs.gov",
        ssl_verify: bool = True,
        timeout: float | None = 60,
        auth_user: str | None = None,
        auth_key: str | None = None,
        session: Any = None,
    ) -> None:
        self.url = url
        self.ssl_verify = ssl_verify
        self.timeout = timeout
        self.auth_user = auth_user
        self.auth_key = auth_key
        self.session = session
        self.headers = {
            "Host": "data.usajobs.gov",
            "User-Agent": auth_user,
            "Authorization-Key": auth_key,
        }
        self.calls: list[tuple[str, dict[str, Any]]] = []
        FakeClient.instances.append(self)

    def _respond(self, method_name: str, params: dict[str, Any]) -> DummyResponse:
        recorded = dict(params)
        self.calls.append((method_name, recorded))
        return DummyResponse(payload={"method": method_name, "params": recorded})

    def announcement_text(self, **kwargs: Any) -> DummyResponse:
        return self._respond("announcement_text", kwargs)

    def search_jobs(self, **kwargs: Any) -> DummyResponse:
        return self._respond("search_jobs", kwargs)

    def historic_joa(self, **kwargs: Any) -> DummyResponse:
        return self._respond("historic_joa", kwargs)

    def codelist(self, name: str, /, **kwargs: Any) -> DummyResponse:
        return self._respond("codelist", {"name": name, **kwargs})


@pytest.fixture()
def fake_client(monkeypatch: pytest.MonkeyPatch) -> type[FakeClient]:
    """Patch ``USAJobsClient`` with the fake client for a single test."""
    FakeClient.instances.clear()
    monkeypatch.setattr(cli, "USAJobsClient", FakeClient)
    return FakeClient


def test_parse_json_valid_object() -> None:
    """Ensure JSON parsing returns a dictionary."""
    payload = cli._parse_json('{"foo": "bar"}')
    assert payload == {"foo": "bar"}


@pytest.mark.parametrize(
    "raw",
    [
        "{invalid",
        '["not", "an", "object"]',
    ],
)
def test_parse_json_invalid_inputs(raw: str) -> None:
    """Invalid JSON strings raise argparse errors."""
    with pytest.raises(argparse.ArgumentTypeError):
        cli._parse_json(raw)


def test_build_parser_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """The parser should expose the expected default values."""
    monkeypatch.delenv("USAJOBS_USER_AGENT", raising=False)
    monkeypatch.delenv("USAJOBS_API_KEY", raising=False)
    parser = cli._build_parser()
    args = parser.parse_args([cli.ACTIONS.TEXT.value])

    assert args.action == cli.ACTIONS.TEXT
    assert args.data == {}
    assert args.prettify is False
    assert args.ssl_verify is True
    assert args.timeout == 60
    assert args.auth_user is None
    assert args.auth_key is None


def test_build_parser_custom_overrides() -> None:
    """Custom overrides should populate their respective fields."""
    parser = cli._build_parser()
    payload = {"keyword": "python"}
    args = parser.parse_args(
        [
            cli.ACTIONS.SEARCH.value,
            "-d",
            json.dumps(payload),
            "--prettify",
            "--no-ssl-verify",
            "--timeout",
            "10",
            "-A",
            "user@example.com",
            "--auth-key",
            "secret",
        ]
    )

    assert args.action == cli.ACTIONS.SEARCH
    assert args.data == payload
    assert args.prettify is True
    assert args.ssl_verify is False
    assert args.timeout == 10.0
    assert args.auth_user == "user@example.com"
    assert args.auth_key == "secret"


def test_build_parser_reads_credentials_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Credentials default to the USAJOBS_USER_AGENT and USAJOBS_API_KEY variables."""
    monkeypatch.setenv("USAJOBS_USER_AGENT", "user@example.com")
    monkeypatch.setenv("USAJOBS_API_KEY", "secret")

    args = cli._build_parser().parse_args([cli.ACTIONS.SEARCH.value])

    assert args.auth_user == "user@example.com"
    assert args.auth_key == "secret"


def test_main_version_short_circuit(
    monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    """--version should print the package version and exit."""
    monkeypatch.setattr(sys, "argv", ["prog", "--version"], raising=False)

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 0
    out = capfd.readouterr().out.strip()
    assert out == f"{cli.pkg_title} {cli.pkg_version}"


@pytest.mark.parametrize(
    ("action", "expected_method"),
    [
        (cli.ACTIONS.TEXT, "announcement_text"),
        (cli.ACTIONS.SEARCH, "search_jobs"),
        (cli.ACTIONS.HISTORIC, "historic_joa"),
    ],
)
def test_main_dispatches_to_expected_client_method(
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    fake_client: type[FakeClient],
    action: cli.ACTIONS,
    expected_method: str,
) -> None:
    """Each CLI action should invoke the corresponding client method."""
    payload = {"query": action.value}
    monkeypatch.setattr(
        sys,
        "argv",
        ["prog", action.value, "-d", json.dumps(payload)],
        raising=False,
    )

    cli.main()

    out = capfd.readouterr().out.strip()
    assert json.loads(out) == {
        "payload": {"method": expected_method, "params": payload}
    }

    instance = fake_client.instances[-1]
    assert instance.calls[-1] == (expected_method, payload)


def test_main_prettify_outputs_indented_json(
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    fake_client: type[FakeClient],
) -> None:
    """--prettify should request indented JSON output."""
    payload = {"foo": "bar"}
    monkeypatch.setattr(
        sys,
        "argv",
        ["prog", cli.ACTIONS.SEARCH.value, "-d", json.dumps(payload), "--prettify"],
        raising=False,
    )

    cli.main()
    out = capfd.readouterr().out

    assert out.startswith("{\n")
    assert '"payload"' in out

    instance = fake_client.instances[-1]
    assert instance.calls[-1] == ("search_jobs", payload)


def test_main_defaults_to_empty_payload(
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    fake_client: type[FakeClient],
) -> None:
    """When no JSON payload is supplied the client receives an empty dict."""
    monkeypatch.setattr(
        sys,
        "argv",
        ["prog", cli.ACTIONS.SEARCH.value],
        raising=False,
    )

    cli.main()

    out = capfd.readouterr().out.strip()
    assert json.loads(out) == {"payload": {"method": "search_jobs", "params": {}}}

    instance = fake_client.instances[-1]
    assert instance.calls[-1] == ("search_jobs", {})


@pytest.mark.parametrize(
    "error",
    [
        ValueError("This endpoint requires authentication"),
        requests.HTTPError("503 Server Error"),
    ],
)
def test_main_reports_errors_without_traceback(
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    fake_client: type[FakeClient],
    error: Exception,
) -> None:
    """Client errors print the error message to stderr, without a traceback, and exit with status 1."""

    def raise_error(self, **_: Any) -> DummyResponse:
        raise error

    monkeypatch.setattr(fake_client, "search_jobs", raise_error)
    monkeypatch.setattr(sys, "argv", ["prog", cli.ACTIONS.SEARCH.value], raising=False)

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 1
    captured = capfd.readouterr()
    assert captured.out == ""
    assert captured.err.strip() == f"{cli.pkg_title}: error: {error}"


def test_main_codelist_passes_list_name(
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    fake_client: type[FakeClient],
) -> None:
    """The codelist action should forward the -l/--list name and the JSON params."""
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "prog",
            cli.ACTIONS.CODELIST.value,
            "-l",
            "hiringpaths",
            "-d",
            json.dumps({"last_modified": "2024-01-01"}),
        ],
        raising=False,
    )

    cli.main()

    capfd.readouterr()
    instance = fake_client.instances[-1]
    assert instance.calls[-1] == (
        "codelist",
        {"name": "hiringpaths", "last_modified": "2024-01-01"},
    )


def test_main_codelist_requires_list_name(
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    fake_client: type[FakeClient],
) -> None:
    """The codelist action without -l/--list should exit with a usage error."""
    monkeypatch.setattr(
        sys, "argv", ["prog", cli.ACTIONS.CODELIST.value], raising=False
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 2
    assert "-l/--list" in capfd.readouterr().err
    assert all(not instance.calls for instance in fake_client.instances)


def test_main_codelist_rejects_name_in_data(
    monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    """A `name` key in the JSON data is an invalid parameter, not a crash."""
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "prog",
            cli.ACTIONS.CODELIST.value,
            "-l",
            "hiringpaths",
            "-d",
            '{"name": "x"}',
        ],
        raising=False,
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 1
    assert "name" in capfd.readouterr().err
