"""Which formatter commands to run on a file an agent edited (M1 T-05: the Claude and Cursor kits' union).

Pure: no stdin, no stdout, no exit, no subprocess; format_file.py runs the commands. A tool is used only if
it is already installed: first in a module bin folder (``node_modules/.bin``, ``.venv``, ``vendor/bin``) of
the file's folder or any parent up to the project root, so a nested module (``web/``, ``api/``) uses its own
tools; else on PATH. eslint and pint run only from a module bin folder, so the owning module's config and
plugins apply.
"""

import os
import re
from collections.abc import Callable

from policy import TOOL_BIN_DIRS, is_tool_bin, real_rel

WINDOWS = os.name == "nt"
BIN_DIRS = TOOL_BIN_DIRS  # policy write-protects exactly these folders
WEB_EXT = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".json", ".css", ".scss", ".html", ".yml", ".yaml"}
ESLINT_EXT = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
CPP_EXT = {".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".hh"}

# A Windows batch shim runs through cmd.exe, which re-parses its whole command line: a file name such as
# `a&md,x&.ts` would run `md,x` (BatBadBut), and a quoted path with parentheses fails. npm and pnpm shims are
# run as `node <script>` instead (unshim). Any other batch command is never run when any part of it holds one
# of these characters; quoting cannot make cmd.exe safe for all of them.
BATCH_SUFFIXES = (".cmd", ".bat")
CMD_SPECIAL = set('&|<>^%!"()\r\n')
# The script an npm (`"%dp0%\..\x\cli.js"`) or pnpm (`"%~dp0\..\x\cli.js"`) shim runs.
SHIM_TARGET = re.compile(r'"%~?dp0%?\\([^"%]+)"')

# Extension -> formatters to try in order, as (tool, arguments before the path, may come from PATH).
SINGLE = {
    ".go": [("gofmt", ["-w"], True)],
    ".rs": [("rustfmt", [], True)],
    ".java": [("google-java-format", ["-i"], True)],
    ".kt": [("ktlint", ["-F"], True)],
    ".php": [("pint", [], False), ("php-cs-fixer", ["fix"], True)],
    ".swift": [("swiftformat", [], True), ("swift-format", ["format", "-i"], True)],
    **{ext: [("clang-format", ["-i"], True)] for ext in CPP_EXT},
}


def inside_project(path: str, root: str) -> bool:
    """True when path's real target is inside the project. A file in another repo is left alone, since this
    project's formatter and settings are not that repo's style."""
    inside = real_rel(path, root)
    return inside is not None and inside != ".." and not inside.startswith("../")


def module_dirs(path: str, root: str) -> list[str]:
    """path's folder, then each parent up to and including the project root (the root alone when path is
    outside it)."""
    root = os.path.abspath(root)
    folder = os.path.dirname(os.path.abspath(path))
    try:
        inside = os.path.commonpath([folder, root]) == root
    except ValueError:  # another drive
        inside = False
    found = []
    folder = folder if inside else root
    while True:
        found.append(folder)
        parent = os.path.dirname(folder)
        if os.path.normcase(folder) == os.path.normcase(root) or parent == folder:
            return found
        folder = parent


def bin_suffixes(windows: bool) -> tuple[str, ...]:
    """File names a tool may have in a bin folder. On Windows the extensionless file npm writes is a shell
    script Windows cannot run, so only .exe, .cmd and .bat count there."""
    return (".exe", ".cmd", ".bat") if windows else ("",)


def module_tool(name: str, path: str, root: str, windows: bool = WINDOWS) -> tuple[str, str] | None:
    """(tool, owning module folder) for name from the nearest module bin folder of path, or None. The owner
    is the folder whose node_modules/.bin, .venv or vendor/bin holds the tool."""
    for folder in module_dirs(path, root):
        for sub in BIN_DIRS:
            for suffix in bin_suffixes(windows):
                candidate = os.path.join(folder, *sub.split("/"), name + suffix)
                if os.path.isfile(candidate):
                    return candidate, folder
    return None


def module_bin(name: str, path: str, root: str, windows: bool = WINDOWS) -> str | None:
    """name from the nearest module bin folder of path, or None."""
    found = module_tool(name, path, root, windows)
    return found[0] if found else None


def shim_script(exe: str) -> str | None:
    """The script an npm or pnpm .cmd shim runs (it may not exist), or None when exe is not such a shim."""
    if not exe.lower().endswith(".cmd"):
        return None
    try:
        with open(exe, encoding="utf-8", errors="replace") as f:
            text = f.read(8192)
    except OSError:
        return None
    targets = [t for t in SHIM_TARGET.findall(text) if not t.lower().endswith("node.exe")]
    if not targets:
        return None
    return os.path.normpath(os.path.join(os.path.dirname(exe), *targets[-1].replace("\\", "/").split("/")))


def own_module_file(path: str, root: str) -> bool:
    """True when the formatter may run the file at path: outside the project (installed tools, PATH), or a
    module-folder file - its real path inside node_modules, .venv or vendor, which agents may not write
    (policy.MODULE_DIRS). A package folder or tool linked to an ordinary project folder fails (CWE-59).

    Defence in depth, not a boundary: hard links are not checked (pnpm installs every file as one), nor is
    the code a tool loads or its config. Edit tools cannot make links; the rest is the documented limit and
    AINATIVE_FORMAT_ON_EDIT=off turns the formatter off (docs/setup/copilot.md)."""
    try:
        real, top = os.path.realpath(path), os.path.realpath(root)
        if os.path.commonpath([os.path.normcase(real), os.path.normcase(top)]) != os.path.normcase(top):
            return True
        if not os.path.isfile(path):
            return False
        return is_tool_bin(os.path.relpath(real, top))
    except ValueError:  # another drive: outside the project
        return True
    except OSError:
        return False


def runnable(exe: str, prefix: list[str], root: str) -> bool:
    """True when every file a tool's command prefix runs is own_module_file: the tool, node and the script
    of an npm shim, and the script a kept shim would run through cmd.exe. A relative name is refused: on
    Windows shutil.which searches the working directory (the project root) first and returns one, as does a
    relative PATH entry, and it could name a file an agent wrote (CWE-427)."""
    # Rooted (`\x`, `/x`) counts: Windows resolves it against the drive, not the working directory.
    if not all(os.path.isabs(p) or p.startswith(("/", "\\")) for p in [exe, *prefix]):
        return False
    script = shim_script(exe) if prefix == [exe] else None
    return all(own_module_file(f, root) for f in [*prefix, *([script] if script else [])])


def unshim(exe: str, root: str, which: Callable[[str], str | None]) -> list[str]:
    """How to run exe: ``[node, script]`` for an npm or pnpm .cmd shim whose script is a file in the project
    (node from the shim's folder, else PATH), so cmd.exe never parses the command line; else ``[exe]``."""
    script = shim_script(exe)
    if script is None:
        return [exe]
    folder = os.path.dirname(exe)
    if not os.path.isfile(script) or not inside_project(script, root):
        return [exe]
    node = os.path.join(folder, "node.exe")
    node = node if os.path.isfile(node) else which("node")
    return [node, script] if node else [exe]


def batch_safe(cmd: list[str]) -> bool:
    """False for a batch-shim command whose command line holds a character cmd.exe would interpret."""
    if not cmd[0].lower().endswith(BATCH_SUFFIXES):
        return True
    return not any(CMD_SPECIAL & set(part) for part in cmd)


def format_plan(
    path: str,
    root: str,
    which: Callable[[str], str | None],
    python_ruff: Callable[[], list[str] | None] = lambda: None,
    windows: bool = WINDOWS,
) -> list[tuple[list[str], str]]:
    """The commands that format path, in order, each with the folder to run it in; [] when none applies or
    none is installed. npm and pnpm shims run as ``node <script>``; any other batch command cmd.exe would
    re-interpret is left out.

    A tool from a module bin folder runs in that module (module_tool's owner): ESLint's flat config and Pint
    look for their config in the working directory. Any other tool runs in the project root.

    which(name) finds a tool on PATH (shutil.which); python_ruff() is ``[python, -m, ruff]`` when ruff is
    installed as a module, else None. Called only when needed, so a missing tool costs nothing.
    """
    return [(cmd, cwd) for cmd, cwd in _plan(path, root, which, python_ruff, windows) if batch_safe(cmd)]


def format_commands(
    path: str,
    root: str,
    which: Callable[[str], str | None],
    python_ruff: Callable[[], list[str] | None] = lambda: None,
    windows: bool = WINDOWS,
) -> list[list[str]]:
    """format_plan's commands without their folders."""
    return [cmd for cmd, _ in format_plan(path, root, which, python_ruff, windows)]


def _plan(path, root, which, python_ruff, windows):
    def tool(name, path_ok=True):
        """(command prefix, folder to run in), or None; None too for a tool runnable refuses, with no fallback
        to PATH (the project chose that tool)."""
        found = module_tool(name, path, root, windows)
        exe, cwd = found if found else (which(name) if path_ok else None, root)
        if not exe:
            return None
        prefix = unshim(exe, root, which)
        return (prefix, cwd) if runnable(exe, prefix, root) else None

    ext = os.path.splitext(path)[1].lower()
    if ext == ".py":
        ruff = tool("ruff")
        if not ruff:
            module = python_ruff()
            ruff = (module, root) if module else None
        if not ruff:
            return []
        prefix, cwd = ruff
        # --force-exclude: honour pyproject excludes even though the path is passed explicitly
        return [
            ([*prefix, "format", "--force-exclude", path], cwd),
            ([*prefix, "check", "--fix", "--quiet", "--force-exclude", path], cwd),
        ]
    if ext in WEB_EXT:
        plan = []
        prettier = tool("prettier")
        if prettier:
            plan.append(([*prettier[0], "--write", "--log-level", "warn", path], prettier[1]))
        eslint = tool("eslint", path_ok=False) if ext in ESLINT_EXT else None
        if eslint:
            plan.append(([*eslint[0], "--fix", "--quiet", path], eslint[1]))
        return plan
    if ext == ".cs":
        dotnet = which("dotnet")  # from PATH only, with the checks every tool gets (runnable)
        if not dotnet or not runnable(dotnet, [dotnet], root):
            return []
        # --folder: works without a .sln/.csproj in the working directory
        folder, name = os.path.split(os.path.abspath(path))
        return [([dotnet, "format", "whitespace", folder, "--folder", "--include", name], root)]
    for name, args, path_ok in SINGLE.get(ext, []):
        found = tool(name, path_ok)
        if found:
            return [([*found[0], *args, path], found[1])]
    return []
