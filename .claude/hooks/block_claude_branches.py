#!/usr/bin/env python3
"""
Claude Code PreToolUse hook for the Bash tool: block git commands that create,
rename or copy to, or push branches under `claude/`.

Work happens on task branches cut from the integration branch (see AGENTS.md).
Deleting a `claude/*` branch, and read-only commands that mention one, stay
allowed.

Reads the hook payload (JSON) on stdin. Exits 2 with a reason on stderr to block
the command, and 0 to allow it. Commands are tokenized with `shlex`, so quoting,
command chains (`;`, `&&`, `||`, `|`), subshells, backticks, `$(...)` and
`bash -c`/`sh -c`/`eval` wrappers are all inspected.
"""

import json
import re
import shlex
import sys

# A branch name or refspec destination that lands under `claude/`
CLAUDE_REF = re.compile(r"^\+?(refs/heads/)?claude/")
# A full ref under `refs/heads/claude/` (update-ref, symbolic-ref)
CLAUDE_FULL_REF = re.compile(r"^refs/heads/claude/")

SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
WRAPPERS = {"sudo", "env", "command", "exec", "nohup", "time", "nice"}
GIT_GLOBAL_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}

# Options that name a new branch, by subcommand
CREATE_FLAGS = {
    "checkout": ("-b", "-B", "--orphan"),
    "switch": ("-c", "-C", "--create", "--force-create", "--orphan"),
    "worktree": ("-b", "-B", "--orphan"),
}
BRANCH_DELETE = {"-d", "-D", "--delete"}
BRANCH_MOVE_COPY = {"-m", "-M", "-c", "-C", "--move", "--copy"}
BRANCH_READ_ONLY = {
    "-l",
    "--list",
    "-a",
    "--all",
    "-r",
    "--remotes",
    "-v",
    "-vv",
    "--verbose",
    "--contains",
    "--no-contains",
    "--merged",
    "--no-merged",
    "--points-at",
    "--show-current",
}
MAX_DEPTH = 5


def tokenize(command: str) -> list[str]:
    """Split a shell command into words and separator tokens.

    Falls back to a quote-stripping whitespace split when the command cannot be
    parsed (for example, unbalanced quotes).
    """
    command = command.replace("`", " ; ").replace("\n", " ; ")
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|()")
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        return list(lexer)
    except ValueError:
        return re.sub(r"[\"'()]", " ", command).split()


def simple_commands(tokens: list[str]) -> list[list[str]]:
    """Group tokens into simple commands, splitting on separator tokens."""
    commands: list[list[str]] = [[]]
    for token in tokens:
        if token and set(token) <= set(";&|()"):
            commands.append([])
        else:
            commands[-1].append(token.removeprefix("$"))
    return [c for c in commands if c and c != [""]]


def names_claude_branch(args: list[str], flags: tuple[str, ...]) -> bool:
    """Whether `args` pass a `claude/*` name to one of the branch-creating `flags`."""
    for i, arg in enumerate(args):
        for flag in flags:
            if arg == flag and i + 1 < len(args) and CLAUDE_REF.match(args[i + 1]):
                return True
            if arg.startswith(flag + "=") and CLAUDE_REF.match(arg[len(flag) + 1 :]):
                return True
            # Attached short option, e.g. `-bclaude/x`
            if len(flag) == 2 and arg.startswith(flag) and CLAUDE_REF.match(arg[2:]):
                return True
    return False


def _check_branch(rest: list[str], positional: list[str]) -> str | None:
    """Check `git branch` arguments."""
    if BRANCH_DELETE & set(rest):
        return None
    moves = bool(BRANCH_MOVE_COPY & set(rest))
    read_only = any(a in BRANCH_READ_ONLY or a.startswith("--format") for a in rest)
    if (moves or not read_only) and any(CLAUDE_REF.match(a) for a in positional):
        return "creating, renaming or copying to a claude/* branch with git branch"
    return None


def _check_push(rest: list[str], positional: list[str]) -> str | None:
    """Check `git push` arguments."""
    if {"-d", "--delete"} & set(rest):
        return None
    for arg in positional:
        if arg.startswith(":"):
            continue  # `:claude/x` deletes the remote branch
        destination = arg.split(":", 1)[1] if ":" in arg else arg
        if CLAUDE_REF.match(destination):
            return "pushing a claude/* branch"
    return None


def _check_create(sub: str, rest: list[str], positional: list[str]) -> str | None:
    """Check `git checkout`, `git switch` and `git worktree add` arguments."""
    if sub == "worktree" and rest[:1] != ["add"]:
        return None
    if names_claude_branch(rest, CREATE_FLAGS[sub]):
        return f"creating a claude/* branch with git {sub}"
    return None


def _check_refs(sub: str, rest: list[str], positional: list[str]) -> str | None:
    """Check `git update-ref` and `git symbolic-ref` arguments."""
    if sub == "update-ref" and "-d" in rest:
        return None
    if any(CLAUDE_FULL_REF.match(a) for a in positional):
        return f"pointing a ref at a claude/* branch with git {sub}"
    return None


def check_git(args: list[str]) -> str | None:
    """Return a reason to block the git command `git <args>`, or None to allow it."""
    i = 0
    while i < len(args) and args[i].startswith("-"):
        i += 2 if args[i] in GIT_GLOBAL_OPTS_WITH_VALUE else 1
    if i >= len(args):
        return None
    sub, rest = args[i], args[i + 1 :]
    positional = [a for a in rest if not a.startswith("-")]

    if sub in CREATE_FLAGS:
        return _check_create(sub, rest, positional)
    if sub == "branch":
        return _check_branch(rest, positional)
    if sub == "push":
        return _check_push(rest, positional)
    if sub in ("update-ref", "symbolic-ref"):
        return _check_refs(sub, rest, positional)
    return None


def check_command(command: str, depth: int = 0) -> str | None:
    """Return a reason to block the shell `command`, or None to allow it."""
    if depth > MAX_DEPTH:
        return None
    tokens = tokenize(command)
    # Check the unquoted tokens, so `cl""aude/x` or `claud\e/x` is still seen
    if "claude/" not in " ".join(tokens):
        return None
    for words in simple_commands(tokens):
        # Skip environment assignments and wrapper commands such as `sudo` or `env`
        while words and (
            re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0])
            or words[0].rsplit("/", 1)[-1] in WRAPPERS
        ):
            words = words[1:]
        if not words:
            continue
        program = words[0].rsplit("/", 1)[-1]
        if program in SHELLS and "-c" in words[:-1]:
            reason = check_command(words[words.index("-c") + 1], depth + 1)
        elif program == "eval":
            reason = check_command(" ".join(words[1:]), depth + 1)
        elif program == "git":
            reason = check_git(words[1:])
        else:
            reason = None
        if reason:
            return reason
    return None


def main() -> int:
    """Read the hook payload from stdin and block or allow the Bash command."""
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0
    tool_input = payload.get("tool_input") if isinstance(payload, dict) else None
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if not isinstance(command, str):
        return 0
    reason = check_command(command)
    if reason:
        print(
            f"Blocked by .claude/hooks/block_claude_branches.py: {reason}.\n"
            "Do not create or push claude/* branches. Cut a task branch from the "
            "integration branch instead (AGENTS.md: <type>/<short-description>).",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
