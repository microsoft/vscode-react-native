"""Runner for the AI-native kit in a repo used with Cursor or Copilot (tools without the Claude plugin).

`ainative.py init` copies this file to .ainative/run.py, next to the kit's tools (.ainative/tools/), hooks
(.ainative/hooks/), VERSION and manifest.json. Skills call this fixed path.

Usage (stdlib only, Python 3.10+):
  python .ainative/run.py <tool> [args...]   run .ainative/tools/<tool>.py; stdin, stdout, stderr and the
                                             exit code pass through
  python .ainative/run.py show <path>        print a file inside .ainative/ as UTF-8
  python .ainative/run.py root               print the .ainative/ folder
  python .ainative/run.py doctor             check this machine and this copy of the kit; exit 1 on a problem
                                             (a warning, such as Copilot not trusting the repo, does not fail)

Exit codes of its own: 2 for a bad tool name or path.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
TOOL_NAME = re.compile(r"[a-z][a-z0-9_]*")
EXIT_USAGE = 2
EXIT_INTERRUPTED = 130
MIN_PYTHON = (3, 10)

# pr_metrics sends the Azure DevOps token to its --org URL, so it runs only against Azure DevOps (as in the
# Claude runner, .claude/adlc.py), unless it names GitHub: then the token goes only to api.github.com.
ADO_ORG_URL = re.compile(
    r"https://dev\.azure\.com/[A-Za-z0-9][A-Za-z0-9_.-]*(?:/[A-Za-z0-9_.~%-]*)*"
    r"|https://[A-Za-z0-9][A-Za-z0-9-]*\.visualstudio\.com/?"
)
ORG_OPTION = "--org"


class UsageError(Exception):
    """A bad tool name, subcommand or path; exits with EXIT_USAGE."""


def org_values(args: list[str]) -> list[str]:
    """Every --org value in args, including ``--org=x`` and abbreviations such as ``--or x``."""
    values = []
    for i, arg in enumerate(args):
        if arg == "--":
            break
        name, eq, value = arg.partition("=")
        if len(name) >= 3 and ORG_OPTION.startswith(name):
            values.append(value if eq else (args[i + 1] if i + 1 < len(args) else ""))
    return values


def names_github(args: list[str]) -> bool:
    """args hold `--host github` or `--host=github` before any `--`, the exact forms pr_metrics.py hands
    to gh_pr_metrics.py, whose token goes only to api.github.com. Any other spelling stays an Azure DevOps
    run."""
    for i, arg in enumerate(args):
        if arg == "--":
            return False
        if arg == "--host=github" or (arg == "--host" and args[i + 1 : i + 2] == ["github"]):
            return True
    return False


def check_pr_metrics_args(args: list[str]) -> None:
    if names_github(args):
        return
    values = org_values(args)
    if not values:
        raise UsageError("pr_metrics needs --org https://dev.azure.com/<org>")
    for value in values:
        if not ADO_ORG_URL.fullmatch(value):
            raise UsageError(
                "pr_metrics --org must be https://dev.azure.com/<org> or https://<org>.visualstudio.com, "
                f"got {value!r}; it receives your Azure DevOps token"
            )


def tools(root: Path = HERE) -> list[str]:
    return sorted(p.stem for p in (root / "tools").glob("*.py") if TOOL_NAME.fullmatch(p.stem))


def resolve_tool(name: str, root: Path = HERE) -> Path:
    path = root / "tools" / f"{name}.py"
    if not TOOL_NAME.fullmatch(name) or not path.is_file():
        raise UsageError(f"unknown tool {name!r}; have: {', '.join(tools(root)) or 'none'}")
    return path


def resolve_inside(rel: str, root: Path = HERE) -> Path:
    """rel as a file inside root; no absolute paths, no `..`, no link out of it."""
    if not rel or Path(rel).is_absolute() or ".." in Path(rel).parts:
        raise UsageError(f"show needs a relative path inside .ainative/, got {rel!r}")
    base = root.resolve()
    path = (root / rel).resolve()
    if not path.is_relative_to(base) or not path.is_file():
        raise UsageError(f"no file {rel!r} inside .ainative/")
    if os.path.normcase(path) != os.path.normcase(os.path.normpath(base / rel)):
        raise UsageError(f"{rel!r} goes through a link; show reads only the kit's own files")
    return path


def _write(stream, text: str) -> None:
    """Write text as UTF-8 whatever the console code page is."""
    stream.flush()
    stream.buffer.write(text.encode("utf-8"))
    stream.buffer.flush()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def plugin_version(repo: Path = REPO) -> str | None:
    """The Claude plugin's version when the repo also uses Claude Code (.claude/adlc.py), else None."""
    runner = repo / ".claude" / "adlc.py"
    if not runner.is_file():
        return None
    try:
        proc = subprocess.run(
            [sys.executable, str(runner), "root"], capture_output=True, text=True, timeout=30, check=False
        )
        manifest = Path(proc.stdout.strip()) / ".claude-plugin" / "plugin.json"
        return json.loads(manifest.read_text(encoding="utf-8"))["version"] if proc.returncode == 0 else None
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        return None


def doctor(root: Path = HERE, repo: Path = REPO, version_info=sys.version_info) -> list[str]:
    """Problems with this machine or this copy of the kit; [] when all is well."""
    problems = []
    if tuple(version_info[:2]) < MIN_PYTHON:
        need, have = ".".join(map(str, MIN_PYTHON)), ".".join(map(str, version_info[:2]))
        problems.append(f"Python {need}+ is needed, this is {have}")
    version_file = root / "VERSION"
    version = version_file.read_text(encoding="utf-8").strip() if version_file.is_file() else None
    if version is None:
        problems.append(".ainative/VERSION is missing: run ainative.py init --upgrade")
    problems += _manifest_problems(root, repo)
    claude = plugin_version(repo)
    if claude is not None and version is not None and claude != version:
        problems.append(
            f"the Claude plugin is {claude} but .ainative/ is {version}: run ainative.py init --upgrade "
            "(or update the plugin) so both tools run the same guard rules"
        )
    problems += _ac_trace_smoke(root)
    problems += _guard_smoke(root, repo)
    return problems


# A JSON string, or a `//` line comment or `/* */` block comment outside one.
JSON_TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/', re.DOTALL)


def _strip_json_comments(text: str) -> str:
    """text without its comments: the Copilot CLI writes config.json as JSON with comments."""
    return JSON_TOKEN.sub(lambda m: m.group(0) if m.group(0).startswith('"') else "", text)


def copilot_trust_warnings(repo: Path = REPO, home: Path | None = None) -> list[str]:
    """Warnings, not problems: Copilot (the CLI and VS Code's agent host) runs the hooks in
    HOOK_FILES["copilot"] only for a folder listed, or inside one listed, in trustedFolders of
    ~/.copilot/config.json; elsewhere it skips them, and the guardrails are off on this machine. A CI
    machine never trusts the repo, so doctor does not fail on it."""
    if not (repo / HOOK_FILES["copilot"]).is_file():
        return []
    config = (home or Path.home()) / ".copilot" / "config.json"
    fix = (
        f"Copilot skips this repo's hooks (the guardrails) until {repo} is in trustedFolders of {config}: "
        "run `copilot` in the repo once and choose to trust the folder, or add the path there"
    )
    try:
        folders = (
            json.loads(_strip_json_comments(config.read_text(encoding="utf-8"))).get("trustedFolders") or []
        )
    except FileNotFoundError:
        return [fix]
    except (OSError, ValueError, AttributeError) as error:
        return [f"cannot read {config} ({error}). {fix}"]
    here = os.path.normcase(os.path.realpath(repo))
    for folder in folders if isinstance(folders, list) else []:
        if not isinstance(folder, str) or not folder.strip():
            continue
        trusted = os.path.normcase(os.path.realpath(os.path.expanduser(folder)))
        if here == trusted or here.startswith(trusted.rstrip(os.sep) + os.sep):
            return []
    return [fix]


# Files in .ainative/ that init does not record: the manifest itself and the hooks' debug log.
UNRECORDED = {".ainative/manifest.json", ".ainative/hooks/hook-debug.log"}
# What the kit cannot run without (the hooks .cursor/hooks.json runs, the tools skills call): reported when
# missing even if the manifest lost their entries too.
REQUIRED = (
    "run.py",
    "VERSION",
    "hooks/guard_files.py",
    "hooks/guard_shell.py",
    "hooks/format_file.py",
    "tools/ac_trace.py",
    "tools/check_spec_gate.py",
    "tools/coverage_gate.py",
    "tools/ado_pr.py",
    "tools/gh_pr.py",
    "tools/gh_pr_metrics.py",
    "tools/pr_metrics.py",
)


def _manifest_problems(root: Path, repo: Path) -> list[str]:
    manifest = root / "manifest.json"
    if not manifest.is_file():
        return [".ainative/manifest.json is missing: run ainative.py init --upgrade"]
    try:
        files = json.loads(manifest.read_text(encoding="utf-8"))["files"]
        if not isinstance(files, dict) or not all(isinstance(v, str) for v in [*files, *files.values()]):
            raise ValueError("files must map paths to hashes")
    except (ValueError, KeyError, TypeError) as error:
        return [f".ainative/manifest.json is unreadable ({error}): run ainative.py init --upgrade"]
    problems = []
    for rel, digest in sorted(files.items()):
        path = repo / rel
        if not rel.startswith(".ainative/") or ".." in Path(rel).parts:
            continue  # repo files (AGENTS.md, rules) are the team's to edit; only the runtime is checked
        if not path.is_file():
            problems.append(f"{rel} is missing: run ainative.py init --upgrade")
        elif _sha256(path) != digest:
            problems.append(f"{rel} differs from the kit's copy: run ainative.py init --upgrade or keep it")
    for rel in REQUIRED:
        if f".ainative/{rel}" not in files and not (root / rel).is_file():
            problems.append(f".ainative/{rel} is missing: run ainative.py init --upgrade")
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = f".ainative/{path.relative_to(root).as_posix()}"
        if rel not in files and rel not in UNRECORDED and "__pycache__" not in path.parts:
            problems.append(f"{rel} is not in the manifest: run ainative.py init --upgrade")
    return problems


def _ac_trace_smoke(root: Path) -> list[str]:
    """ac_trace finds an AC ID in a test name on this machine."""
    tool = root / "tools" / "ac_trace.py"
    if not tool.is_file():
        return [".ainative/tools/ac_trace.py is missing: run ainative.py init --upgrade"]
    with tempfile.TemporaryDirectory() as tmp:
        spec = Path(tmp) / "specs" / "001-smoke"
        spec.mkdir(parents=True)
        (spec / "spec.md").write_text("# Smoke\n\n- **AC-1** works\n", encoding="utf-8")
        tests = Path(tmp) / "tests"
        tests.mkdir()
        (tests / "test_smoke.py").write_text("def test_ac1_works():\n    pass\n", encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(tool), "specs/001-smoke"],
            cwd=tmp,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    if proc.returncode != 0:
        output = (proc.stdout + proc.stderr).strip()[:300]
        return [f"ac_trace self-check failed (exit {proc.returncode}): {output}"]
    return []


# Each tool's hook file in the repo, and how its guard is asked and answers.
HOOK_FILES = {"cursor": ".cursor/hooks.json", "copilot": ".github/hooks/ainative.json"}


def _smoke_payload(tool: str, command: str, repo: Path) -> str:
    if tool == "copilot":
        return json.dumps({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(repo)})
    return json.dumps({"command": command, "workspace_roots": [str(repo)]})


def _smoke_denied(tool: str, proc: subprocess.CompletedProcess) -> bool:
    try:
        reply = json.loads(proc.stdout)
    except ValueError:
        return False
    if tool == "copilot":
        return proc.returncode == 2 and reply.get("permissionDecision") == "deny"
    return reply.get("permission") == "deny"


def _guard_smoke(root: Path, repo: Path) -> list[str]:
    """The shell guard denies a force push to the integration branch, as each tool with a hook file in the
    repo would run it (Cursor when there is none, as before Copilot)."""
    hook = root / "hooks" / "guard_shell.py"
    if not hook.is_file():
        return [".ainative/hooks/guard_shell.py is missing: run ainative.py init --upgrade"]
    command = "git push --force origin AINative_Develop"
    tools = [tool for tool, rel in HOOK_FILES.items() if (repo / rel).is_file()] or ["cursor"]
    problems = []
    for tool in tools:
        proc = subprocess.run(
            [sys.executable, str(hook), "--tool", tool],
            input=_smoke_payload(tool, command, repo),
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        if not _smoke_denied(tool, proc):
            output = (proc.stdout + proc.stderr)[:300]
            problems.append(f"the shell guard ({tool}) did not block a force push: {output}")
    return problems


def run(argv: list[str]) -> int:
    if not argv:
        raise UsageError("usage: python .ainative/run.py <tool> [args...] | show <path> | root | doctor")
    command, args = argv[0], argv[1:]
    if command == "root":
        print(HERE)
        return 0
    if command == "show":
        if len(args) != 1:
            raise UsageError("usage: python .ainative/run.py show <path>")
        try:
            text = resolve_inside(args[0]).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            raise UsageError(f"cannot show {args[0]!r}: {error}") from error
        _write(sys.stdout, text)
        return 0
    if command == "doctor":
        problems = doctor()
        for warning in copilot_trust_warnings():
            print(f"[warning] {warning}")
        for problem in problems:
            print(f"[problem] {problem}")
        print("doctor: ok" if not problems else f"doctor: {len(problems)} problem(s)")
        return 1 if problems else 0
    path = resolve_tool(command)
    if command == "pr_metrics":
        check_pr_metrics_args(args)
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    try:
        return subprocess.run([sys.executable, str(path), *args], env=env, check=False).returncode
    except KeyboardInterrupt:
        return EXIT_INTERRUPTED


def main() -> int:
    try:
        return run(sys.argv[1:])
    except UsageError as error:
        print(f"run.py: {error}", file=sys.stderr)
        return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main())
