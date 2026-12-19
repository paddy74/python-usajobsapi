"""Unit tests for the Git rule checks in scripts/git_rules.py."""

import importlib.util
import subprocess
from pathlib import Path

import pytest

_SCRIPT = Path(__file__).parents[2] / "scripts" / "git_rules.py"
_spec = importlib.util.spec_from_file_location("git_rules", _SCRIPT)
assert _spec and _spec.loader
git_rules = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(git_rules)


@pytest.mark.parametrize(
    ("message", "bot", "valid"),
    [
        ("merge: promote dev to main (#57)", False, True),
        ("feat: " + "x" * 67, False, False),  # 73 characters
        ("feat: " + "x" * 67, True, True),  # bots are exempt from the length limit
        ("feat: " + "x" * 66 + " (#123)", False, True),  # suffix not counted
        ("Merge branch 'dev'", False, False),
        ("fix: subject\nbody without a blank line", False, False),
    ],
)
def test_check_message(message: str, bot: bool, valid: bool) -> None:
    """Messages are checked for type, length and the blank line before the body."""

    assert (git_rules.check_message(message, bot=bot) == []) is valid


def _git(repo: Path, *args: str) -> str:
    """Run git in `repo` with a fixed identity and return its stripped output."""

    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def test_conflict_resolution_fails_only_on_the_first_parent_chain(
    tmp_path: Path,
) -> None:
    """A conflict-resolving back-merge is allowed, but promoting it as such is not."""

    def commit(text: str, message: str) -> None:
        (tmp_path / "f.txt").write_text(text)
        _git(tmp_path, "commit", "-qam", message)

    _git(tmp_path, "init", "-q", "-b", "main")
    (tmp_path / "f.txt").write_text("base\n")
    _git(tmp_path, "add", "f.txt")
    _git(tmp_path, "commit", "-qm", "feat: base")
    _git(tmp_path, "checkout", "-qb", "dev")
    commit("dev\n", "feat: dev change")
    _git(tmp_path, "checkout", "-q", "main")
    commit("main\n", "fix: main change")
    main_before = _git(tmp_path, "rev-parse", "HEAD")

    # Back-merge main into dev, resolving the conflict in the merge commit
    _git(tmp_path, "checkout", "-q", "dev")
    subprocess.run(["git", "merge", "-q", "main"], cwd=tmp_path, capture_output=True)
    commit("resolved\n", "merge: back-merge main into dev")

    # Promoting dev keeps the back-merge off main's first-parent chain
    _git(tmp_path, "checkout", "-q", "main")
    _git(tmp_path, "merge", "-q", "--no-ff", "-m", "merge: promote dev", "dev")
    assert (
        git_rules.check_commits(
            main_before, "HEAD", no_conflicts=True, repo=str(tmp_path)
        )
        == []
    )

    # The same conflict resolution in a merge into main fails
    _git(tmp_path, "reset", "-q", "--hard", main_before)
    subprocess.run(["git", "merge", "-q", "dev~1"], cwd=tmp_path, capture_output=True)
    commit("resolved\n", "merge: promote dev")
    errors = git_rules.check_commits(
        main_before, "HEAD", no_conflicts=True, repo=str(tmp_path)
    )
    assert any("conflict resolution" in error for error in errors)
