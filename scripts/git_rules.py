"""Check commit messages and merge structure against the Git rules in AGENTS.md.

Usage:
    python scripts/git_rules.py title "<pull request title>" [--bot]
    python scripts/git_rules.py commits <base> <head> [--main]
    python scripts/git_rules.py push    # as a prek pre-push hook

Rules:
- Subjects follow Conventional Commits 1.0.0 with the standard types plus `merge`,
  at most 72 characters, not counting a hosted ` (#N)` suffix (bots are exempt
  from the length limit only).
- A body is separated from the subject by a blank line.
- A `merge` commit has two parents; any other commit has one.
- With `--main`, the first-parent chain holds merge commits without conflict
  resolution (back-merges sit off that chain and are exempt) and at most one
  other commit, so a fast-forward promotion fails.
- `push` checks only pushes to `main`, `dev` and `dev/*`; task and experiment
  branches are free-form until they are squash-merged.

Standard library only, so CI can run it without installing the project.
"""

import argparse
import os
import re
import subprocess
import sys

TYPES = (
    "build",
    "chore",
    "ci",
    "docs",
    "feat",
    "fix",
    "merge",
    "perf",
    "refactor",
    "revert",
    "style",
    "test",
)
SUBJECT = re.compile(rf"^(?P<type>{'|'.join(TYPES)})(\([^()\s]+\))?!?: \S")
MAX_SUBJECT_LENGTH = 72
# GitHub appends " (#N)" to squash and merge commits after the title is checked
PR_SUFFIX = re.compile(r" \(#\d+\)$")


def check_message(message: str, *, bot: bool = False) -> list[str]:
    """Return the rule violations of a commit message or pull request title."""

    lines = message.strip("\n").splitlines() or [""]
    subject = lines[0]
    errors = []
    if not SUBJECT.match(subject):
        errors.append(f"subject is not a Conventional Commit: {subject!r}")
    length = len(PR_SUFFIX.sub("", subject))
    if not bot and length > MAX_SUBJECT_LENGTH:
        errors.append(f"subject is {length} characters, over {MAX_SUBJECT_LENGTH}")
    if len(lines) > 1 and lines[1].strip():
        errors.append("the body must be separated from the subject by a blank line")
    return errors


def _git(repo: str, *args: str) -> str:
    """Run a git command in `repo` and return its output."""

    return subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True
    ).stdout


def check_commits(
    base: str, head: str, *, on_main: bool = False, repo: str = "."
) -> list[str]:
    """Return the rule violations of the commits in `base..head`.

    A `base` of zeros or one that is not in the repository (a new or rewritten ref)
    checks `head` alone.
    """

    known = subprocess.run(
        ["git", "cat-file", "-e", f"{base}^{{commit}}"], cwd=repo, capture_output=True
    )
    if set(base) == {"0"} or known.returncode != 0:
        revision = ["-1", head]
    else:
        revision = [f"{base}..{head}"]

    first_parent = set(_git(repo, "rev-list", "--first-parent", *revision).split())
    errors = []
    for sha in _git(repo, "rev-list", "--reverse", *revision).split():
        parents, author, message = _git(
            repo, "show", "-s", "--format=%P%n%an%n%B", sha
        ).split("\n", 2)
        problems = check_message(message, bot=author.endswith("[bot]"))

        match = SUBJECT.match(message)
        expected = 2 if match and match["type"] == "merge" else 1
        if len(parents.split()) != expected:
            problems.append(f"has {len(parents.split())} parents, expected {expected}")

        if (
            on_main
            and sha in first_parent
            and len(parents.split()) > 1
            and _git(repo, "show", "--cc", "--format=", sha).strip()
        ):
            problems.append("merge commit contains conflict resolution")

        errors += [f"{sha[:7]}: {problem}" for problem in problems]

    if on_main:
        direct = [
            sha
            for sha in first_parent
            if len(_git(repo, "show", "-s", "--format=%P", sha).split()) == 1
        ]
        if len(direct) > 1:
            errors.append(
                f"{len(direct)} non-merge commits landed directly on main; "
                "promote with a merge commit, not a fast-forward, and push a "
                "hotfix as a single commit"
            )
    return errors


def _is_integration_branch(ref: str) -> bool:
    """Return whether `ref` names `main`, `dev` or a `dev/*` branch."""

    branch = ref.removeprefix("refs/heads/")
    return branch in ("main", "dev") or branch.startswith("dev/")


def main(argv: list[str] | None = None) -> int:
    """Run a check from the command line; print violations as GitHub annotations."""

    parser = argparse.ArgumentParser(
        description="Check commits against the Git rules in AGENTS.md."
    )
    sub = parser.add_subparsers(dest="check", required=True)
    title = sub.add_parser("title", help="check a pull request title")
    title.add_argument("text")
    title.add_argument("--bot", action="store_true", help="skip the length limit")
    commits = sub.add_parser("commits", help="check the commits in base..head")
    commits.add_argument("base")
    commits.add_argument("head")
    commits.add_argument(
        "--main", action="store_true", help="also apply the rules for main"
    )
    sub.add_parser("push", help="check a push, from prek's pre-push environment")
    args = parser.parse_args(argv)

    if args.check == "title":
        errors = check_message(args.text, bot=args.bot)
    elif args.check == "commits":
        errors = check_commits(args.base, args.head, on_main=args.main)
    else:
        remote_branch = os.environ.get("PRE_COMMIT_REMOTE_BRANCH", "")
        if not _is_integration_branch(remote_branch):
            return 0
        errors = check_commits(
            os.environ["PRE_COMMIT_FROM_REF"],
            os.environ["PRE_COMMIT_TO_REF"],
            on_main=remote_branch == "refs/heads/main",
        )

    for error in errors:
        print(f"::error::{error}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
