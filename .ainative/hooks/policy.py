"""The adlc guard rules, shared by every tool's hooks (M1, docs/plans/2026-12-03-m1-guard-convergence.md).

Pure: no stdin, no stdout, no exit and no tool payloads. Each check takes an adapters.base.Call and returns a
Decision; the tool's adapter (adapters/claude.py) reads the payload and writes the reply. Rules may read the
project's files (front matter, links, globs), never the payload.
"""

import glob
import os
import posixpath
import re
import stat

from adapters.base import ALLOW, Call, Decision, denied
from shell_parse import (
    CD_COMMANDS,
    SEPARATORS,
    UNKNOWN_CWD,
    UNQUOTED_EXPANSION,
    QuotedBraces,
    command_name,
    defined_words,
    git_runs,
    join_continuations,
    join_escaped_spaces,
    native_path,
    next_cwd,
    positionals,
    posix_tokenize,
    resolve_word,
    segments,
    strip_block_comments,
    strip_comments,
    tokenize,
    unescape,
    without_git_globals,
)

# --- Protected paths and approval -------------------------------------------------------------------------
# Protected secret and system paths (relative, forward slashes), shared by guard_files.py (Read, Grep, Glob,
# edits) and guard_shell.py (shell readers). The presets' Read(...) deny rules mirror them.
SECRET_PATHS = [
    r"(^|/)\.env(?!\.(example|sample|template)$)(\.[^/]*)?$",
    r"\.pem$",
    r"\.key$",
    r"\.pfx$",
    r"\.p12$",
    r"(^|/)secrets?/",
    r"(^|/)id_(rsa|ed25519)",
    r"(^|/)\.git/",
    r"(^|/)local\.settings\.json$",
    r"\.publishsettings$",
    r"(^|/)appsettings\.[^/]*\.?local\.json$",
]


GATED = re.compile(r"(^|/)specs/[^/]+/(spec|design)\.md$")


# Hook configuration (relative, forward slashes): the files that wire the guards into each tool and the hook
# scripts they run. An agent that could change them could switch the guards off, so edit tools and shell
# writes, moves and removals may not touch them; reads stay allowed. `(^|/)` also matches the user-level
# copies (~/.claude/settings.json, ~/.cursor/hooks.json), which a project-relative view reaches as `../`.
# Humans write them with `ainative.py init --upgrade` and `.ainative/setup-local.ps1`, which run outside the
# agent's hooks, and the Claude skills through `render_settings --write`, which writes only the kit's merge.
# Claude's guard scripts live in the installed plugin (~/.claude/plugins/), and the runner .claude/adlc.py is
# what runs `render_settings --write`, so both are protected too. So is the branch file
# (ainative-branches.txt, BRANCH_FILES below): the shell guard refuses pushes to the branches it names, and
# `render_settings --write --branches` (Claude) or `ainative.py init` (a human) writes it.
HOOK_CONFIG_PATHS = [
    r"(^|/)\.claude/settings(\.local)?\.json$",
    r"(^|/)\.claude/adlc\.py$",
    r"(^|/)\.claude/plugins(/|$)",
    r"(^|/)\.cursor/hooks\.json$",
    r"(^|/)\.github/hooks(/|$)",
    r"(^|/)\.ainative/hooks(/|$)",
    r"(^|/)\.(azuredevops|github)/ainative-branches\.txt$",
]


# Module tool folders (relative, forward slashes): format_file.py runs formatters (prettier, eslint, ruff,
# pint) found in TOOL_BIN_DIRS of the project (format_rules.BIN_DIRS is that list), and a tool there is a shim
# that runs package code from the rest of its module folder (node_modules/prettier/...). A file an agent put
# anywhere in those module folders would so run with the hook's rights after its next edit, so edit tools may
# not write into node_modules, .venv or vendor at all; package managers (npm install, pip install, composer
# install) fill them through the shell, where a write needs the user's approval. Reads stay allowed.
TOOL_BIN_DIRS = ("node_modules/.bin", ".venv/Scripts", ".venv/bin", "vendor/bin")
MODULE_DIRS = ("node_modules", ".venv", "vendor")
TOOL_BIN_PATHS = [r"(^|/)" + re.escape(folder) + r"/" for folder in MODULE_DIRS]
TOOL_BIN_REASON = (
    "{path} is in a module folder the after-edit formatter runs tools from; agents may not write there "
    "with edit tools. Install tools with the package manager (npm install, pip install, composer install)"
)


# Where hook configuration lives under the project root and under the user's home folder; a removed or moved
# folder that holds one of these (`rm -r .github`, `mv .claude x`, `rm -rf ~`) is refused.
HOOK_CONFIG_ITEMS = (
    ".claude/settings.json",
    ".claude/settings.local.json",
    ".claude/adlc.py",
    ".cursor/hooks.json",
    ".github/hooks",
    ".ainative/hooks",
    ".azuredevops/ainative-branches.txt",
    ".github/ainative-branches.txt",
)
HOME_HOOK_CONFIG_ITEMS = (
    ".claude/settings.json",
    ".claude/settings.local.json",
    ".claude/plugins",
    ".cursor/hooks.json",
)


# Names refused when their folder cannot be resolved (`cd ~/.claude && echo x > settings.json`), as
# UNRESOLVED_NAMES is for specs.
HOOK_CONFIG_NAMES = {
    "settings.json",
    "settings.local.json",
    "adlc.py",
    "plugins",
    "hooks.json",
    "hooks",
    "ainative-branches.txt",
}


# A shell word whose folder cannot be resolved (`~/.claude`, `$HOME/.cursor/`, `$DIR/.github`) and that names
# a folder holding hook configuration, or the home folder itself.
UNRESOLVED_HOOK_FOLDER = re.compile(
    r"(^|/)\.(claude|cursor|github|ainative|azuredevops)(/hooks|/plugins)?/*$"
    r"|^(~|\$\{?(home|pwd|userprofile)\}?|\$\(pwd\)|\$env:(userprofile|home)|%userprofile%|%cd%)/*$",
    re.IGNORECASE,
)


# A command that names a hook configuration folder or file and hands text to another shell, an interpreter's
# inline code (`python -c`, `node -e`, `perl -e`), `xargs`, `find -delete`/`-exec`, a variable assignment or a
# git command that rewrites work-tree files (`git checkout -- x`, `git restore`, `git apply`): the write
# cannot be followed, so it is refused.
HOOK_NAMED = re.compile(
    r"\.(claude|cursor|github|ainative|azuredevops)\b|settings(\.local)?\.json|hooks\.json|ainative-branches",
    re.IGNORECASE,
)
INDIRECT = re.compile(
    r"\b(ba|z|da|k)?sh(\.exe)?\s+-\w*c\b"
    r"|\b(pwsh|powershell)(\.exe)?\b[^|;&]*\s-(c|command|e|ec|encodedcommand)\b"
    r"|\bcmd(\.exe)?\s+/[ck]\b"
    r"|\b(xargs|eval|iex|invoke-expression|start-process)\b"
    r"|\b(python[\d.]*|py|pythonw)(\.exe)?\b[^|;&]*\s-[a-z]*c"
    r"|\b(node|bun)(\.exe)?\b[^|;&]*\s(-[a-z]*[ep]|--(eval|print)\b)"
    r"|\bdeno(\.exe)?\s+eval\b"
    r"|\b(perl|ruby)(\.exe)?\b[^|;&]*\s-[a-z]*e"
    r"|\bphp(\.exe)?\b[^|;&]*\s-[a-z]*r"
    r"|\|\s*(python[\d.]*|py|pythonw|node|bun|deno|perl|ruby|php)(\.exe)?\b"
    r"|\b(python[\d.]*|py|pythonw|node|bun|deno|perl|ruby|php)(\.exe)?\b[^|;&]*(\s-(?=\s|$)|<<|<<<)"
    r"|\bgit\b[^|;&]*\s(checkout|checkout-index|switch|restore|apply|am|stash|cherry-pick|revert)\b"
    r"|\s-(delete|exec|execdir|ok)\b"
    r"|(^|[\s;&|(])\$?(env:)?[a-z_][\w]*\s*=(?!=)",
    re.IGNORECASE,
)


HOOK_CONFIG_REASON = (
    "{path} is or holds hook configuration (the guards' wiring or scripts); agents may not change it. A "
    "human runs `ainative.py init --upgrade` or `.ainative/setup-local.ps1`; Claude settings are written "
    "with `render_settings --write`"
)


# A front-matter line that looks like an approval: `status: approved`, quoted or not, any case, optionally
# followed by a comment, after any BOM. Deliberately broader than the pinned CI rule in check_spec_gate.py
# (ruling R41): the guards protect every spelling, while lifecycle progression (scripts/adlc_state.py)
# accepts only what CI accepts.
APPROVED = re.compile(r"""^status[ \t]*:[ \t]*["']*approved\b""", re.IGNORECASE | re.MULTILINE)


BOM = "\ufeff"


def front_matter_of(text: str) -> str:
    """The leading --- block of a text, after any UTF-8 BOM; the rest of the text when it is never closed,
    and "" when the text does not start with ---."""
    text = text.removeprefix(BOM)
    if not text.startswith("---"):
        return ""
    end = text.find("\n---", 3)
    return text[: end if end > 0 else len(text)]


class UnreadableFrontMatter(OSError):
    """The front matter cannot be judged: it is not valid UTF-8, or it is not closed within the size cap.
    An OSError, so callers deny a gated edit ("approval status is unknown") rather than call it a draft."""


# Largest file prefix read to find the closing --- of the front matter (CI and lifecycle read whole files).
FRONT_MATTER_CAP = 1024 * 1024


def front_matter(path: str) -> str:
    """Return the complete YAML front matter block of a file, or "" when the file is absent or has none.

    Raise OSError when the path exists but cannot be read, and UnreadableFrontMatter when the block is not
    valid UTF-8 or no closing --- appears within FRONT_MATTER_CAP bytes of a larger file, so a gated edit is
    never treated as unapproved because the approval could not be seen. Bytes after the block are ignored.
    """
    if not os.path.lexists(path):
        return ""
    with open(path, "rb") as f:
        raw = f.read(FRONT_MATTER_CAP + 1)
    raw = raw.removeprefix(BOM.encode("utf-8"))
    if not raw.startswith(b"---"):
        return ""
    end = raw.find(b"\n---", 3)
    if end < 0 and len(raw) > FRONT_MATTER_CAP:
        raise UnreadableFrontMatter(f"front matter of {path} is not closed within {FRONT_MATTER_CAP} bytes")
    try:
        block = raw[: end if end > 0 else len(raw)].decode("utf-8")
    except UnicodeDecodeError as e:
        raise UnreadableFrontMatter(f"front matter of {path} is not valid UTF-8 ({e.reason})") from e
    return front_matter_of(block)


def norm(path: str) -> str:
    """Path with backslashes turned into forward slashes."""
    return path.replace("\\", "/")


def resolve(path: str, root: str) -> str:
    """Absolute path for a hook path that may be relative to the project root."""
    return path if os.path.isabs(path) else os.path.join(root, path)


def rel(path, root):
    """The path relative to the project root, with forward slashes."""
    try:
        return norm(os.path.relpath(os.path.abspath(path), root))
    except ValueError:
        return norm(path)


def real_rel(path, root):
    """The canonical target of path (symlinks and junctions resolved) relative to the canonical project root,
    with forward slashes; None when it cannot be resolved."""
    try:
        return norm(os.path.relpath(os.path.realpath(path), os.path.realpath(root)))
    except (OSError, ValueError):
        return None


def views(path, root):
    """Every name the rules must judge for path: as requested, and its canonical target when that differs,
    so a link such as `notes.txt -> .env` or `link/ -> secrets/` cannot alias a protected file (CWE-59)."""
    requested = rel(path, root)
    target = real_rel(path, root)
    return [requested] if target in (None, requested) else [requested, target]


def is_gated(r):
    """True for a spec.md/design.md path; case-insensitive because Windows file systems are."""
    return bool(GATED.search(r.lower()))


def gated_view(path, root):
    """The first view of path that is a spec.md/design.md artifact, or None."""
    return next((view for view in views(path, root) if is_gated(view)), None)


def described(path, root, view):
    """The requested path, naming the link target when the protected view is the target."""
    requested = rel(path, root)
    return requested if view == requested else f"{requested} (links to {view})"


def approval_block(path: str, root: str) -> str | None:
    """Why path may not be written because it is (or links to) an approved spec/design, or None.

    The requested path and its realpath target are both judged (see views). A gated artifact whose front
    matter cannot be judged (unreadable, not UTF-8, not closed within the cap) is blocked too, so an
    approval is never missed. Shared by guard_files.py and guard_shell.py.
    """
    gated = gated_view(path, root)
    if not gated:
        return None
    label = described(path, root, gated)
    try:
        matter = front_matter(path)
    except OSError:
        return f"{label} cannot be read; approval status is unknown"
    if APPROVED.search(matter):
        return f"{label} is approved; only a human may reopen it (set status: draft)"
    return None


def content_block(path: str) -> str | None:
    """ "approved" or "unknown" when the front matter of the existing file at path approves a gate or cannot
    be judged, else None. Used for a copy source: copying it onto a spec/design would approve that file."""
    if not os.path.isfile(path):
        return None
    try:
        matter = front_matter(path)
    except OSError:
        return "unknown"
    return "approved" if APPROVED.search(matter) else None


# A drive (`C:`) at the start of a path, which keeps its colon.
DRIVE_PART = re.compile(r"^[A-Za-z]:$")


def windows_name(path):
    """path as Windows opens it: each part without an NTFS stream (`settings.json::$DATA`,
    `.claude:x`) and without trailing dots and spaces (`settings.json.`), with forward slashes. Applied on
    every platform: on POSIX it only makes a few odd names count as their Windows twins."""
    parts = norm(path).split("/")
    out = []
    for i, part in enumerate(parts):
        if not (i == 0 and DRIVE_PART.match(part)):
            part = part.split(":", 1)[0]
            if part not in (".", ".."):
                part = part.rstrip(". ") or part
        out.append(part)
    return "/".join(out)


def is_hook_config(r):
    """True for a hook configuration file or hook script folder, in any Windows name form (windows_name);
    case-insensitive as for secrets."""
    r = windows_name(r)
    return any(re.search(p, r, re.IGNORECASE) for p in HOOK_CONFIG_PATHS)


def is_tool_bin(r):
    """True for a path inside a module folder (MODULE_DIRS), in any Windows name form, any case."""
    r = windows_name(r)
    return any(re.search(p, r, re.IGNORECASE) for p in TOOL_BIN_PATHS)


def plugin_root(root):
    """The folder Claude Code runs this plugin from (CLAUDE_PLUGIN_ROOT, set for plugin hooks) relative to the
    project root, lower case, when it lies outside the project: a directory marketplace elsewhere holds the
    guard code there instead of `~/.claude/plugins/`. Inside the project (developing the kit itself) it is
    ordinary source, gated by review; None then, or when unset."""
    found = os.environ.get("CLAUDE_PLUGIN_ROOT")
    if not found:
        return None
    where = windows_name(rel(found, root)).lower().rstrip("/")
    return where if where == ".." or where.startswith("../") or os.path.isabs(where) else None


def in_plugin_root(view, root):
    """True when view (relative to the project root) is the live plugin root or inside it."""
    found = plugin_root(root)
    low = windows_name(view).lower().rstrip("/")
    return bool(found) and (low == found or low.startswith(found + "/"))


def hook_config_view(path, root):
    """The first view of path (requested or link target) that is hook configuration, or the hook configuration
    file it is a hard link to; None otherwise."""
    found = next((v for v in views(path, root) if is_hook_config(v) or in_plugin_root(v, root)), None)
    return found or hook_config_alias(path, root)


# Most files searched for one that a multiply linked file is the same file as; past it the file is refused.
ALIAS_LIMIT = 5000


def hook_config_files(root):
    """Every existing hook configuration file, absolute: the files, and the files in the hook folders (links
    to other folders not followed). Of `~/.claude/plugins` only the live plugin folder is searched: the whole
    cache holds every plugin (thousands of files), and these guards' own code is in that one."""
    for place in hook_config_places(root):
        yield from place_files(place)


def hook_config_places(root):
    """The files and folders hook_config_files lists from, existing or not. A project in the home folder
    has the user's plugin cache as its .claude/plugins: that is left out as it is for every other project
    (only this plugin's own root is listed, though it lies inside that project), so its thousands of files
    do not refuse every write."""
    home = os.path.expanduser("~")
    at_home = os.path.normcase(os.path.realpath(root)) == os.path.normcase(os.path.realpath(home))
    items = HOOK_CONFIG_ITEMS + (() if at_home else (".claude/plugins",))
    places = [os.path.join(root, item) for item in items]
    places += [os.path.join(home, item) for item in HOME_HOOK_CONFIG_ITEMS if item != ".claude/plugins"]
    live = os.environ.get("CLAUDE_PLUGIN_ROOT")
    return places + ([live] if live and (at_home or plugin_root(root)) else [])


def place_files(place):
    """The file a place is, or the files in the folder it is (links to other folders not followed)."""
    if os.path.isfile(place):
        yield place
    elif os.path.isdir(place):
        for here, dirs, files in os.walk(place):
            dirs[:] = [d for d in dirs if not _is_link(os.path.join(here, d))]
            for name in files:
                yield os.path.join(here, name)


# Windows and macOS file systems usually ignore letter case.
CASE_BLIND = os.name == "nt" or (hasattr(os, "uname") and os.uname().sysname == "Darwin")


def folded(path):
    """A path for comparing: case-folded where file systems usually ignore case."""
    path = os.path.normcase(path)
    return path.casefold() if CASE_BLIND else path


def real_name(path):
    return folded(os.path.realpath(path))


def unlinked_name(place, root):
    """Where a hook configuration place would resolve to if nothing under the project or home folder were a
    link: a project reached by another spelling (a short Windows name, a linked temp or home folder) is not
    a link to somewhere else."""
    for base in (root, os.path.expanduser("~")):
        inside = (
            os.path.relpath(place, base)
            if lexical_name(place).startswith(lexical_name(base) + os.sep)
            else None
        )
        if inside:
            return folded(os.path.join(os.path.realpath(base), inside))
    return lexical_name(place)  # the live plugin folder elsewhere: as spelled, so a link there is seen


def lexical_name(path):
    return folded(os.path.abspath(path))


_LINK_TARGETS = {}
# Key under which hook_config_link_targets notes that a link led into more files than it could walk: a link
# in there may point anywhere, so no write can be cleared (hook_config_alias refuses them all).
UNCHECKED_LINKS = ""


def hook_config_link_targets(root):
    """{resolved path: hook configuration file} for each hook configuration file that is a symbolic link, or
    lies under a folder that is a link: the file it resolves to is the hook configuration the client reads,
    whatever name it is written by. Found once per run; a plain file costs one lstat."""
    if root not in _LINK_TARGETS:
        found = {}
        for place in hook_config_places(root):
            # A place under a linked folder (`.claude` itself a link) resolves elsewhere, existing or not; it
            # may be or become a folder, so what lies under it counts too (the key ending in a separator).
            if real_name(place) != unlinked_name(place, root):
                found[real_name(place)] = found[real_name(place).rstrip(os.sep) + os.sep] = place
            # Linked folders are followed (each real folder once), so a link inside a link's target counts.
            visited, seen, beyond = set(), 0, {place: False}
            for here, dirs, files in os.walk(place, followlinks=True) if os.path.isdir(place) else ():
                seen += len(dirs) + len(files)
                # Past the limit nothing beyond a link is walked (what a link points to is protected whole
                # already; only links inside it go unseen), and the hook folders' own links are still found.
                if real_name(here) in visited:
                    dirs[:] = []
                    continue
                if beyond.get(here, True) and seen > ALIAS_LIMIT:
                    found[UNCHECKED_LINKS] = place
                    dirs[:] = []
                    continue
                visited.add(real_name(here))
                for name in dirs + files:
                    path = os.path.join(here, name)
                    linked = _is_link(path)
                    if linked:
                        found.setdefault(real_name(path), path)
                        found.setdefault(real_name(path).rstrip(os.sep) + os.sep, path)
                    if name in dirs:
                        beyond[path] = beyond.get(here, True) or linked
                if seen > ALIAS_LIMIT and any(beyond[os.path.join(here, d)] for d in dirs):
                    found[UNCHECKED_LINKS] = place
                    dirs[:] = [d for d in dirs if not beyond[os.path.join(here, d)]]
        _LINK_TARGETS[root] = found
    return _LINK_TARGETS[root]


def hook_config_alias(path, root):
    """The hook configuration file that path is the same file as (a hard link: `cp -l`, `ln`, `mklink /H`, or
    one a script made), relative to the root; None when it is not one. However the second name was made, a
    write through it changes the hook configuration. Only a regular file with more than one link is compared,
    so ordinary files cost one stat. The file a symbolic hook configuration link points to, or a file in the
    folder a hook folder link points to, counts the same way (hook_config_link_targets)."""
    targets = hook_config_link_targets(root)
    if UNCHECKED_LINKS in targets:
        held = rel(targets[UNCHECKED_LINKS], root)
        return f"{rel(path, root)} (links under {held} lead into more files than can be checked)"
    if targets:
        real = real_name(path)
        linked = targets.get(real) or next(
            (v for k, v in targets.items() if k[-1:] == os.sep and real.startswith(k)), None
        )
        if linked and lexical_name(linked) != lexical_name(path):
            return rel(linked, root)
    try:
        own = os.stat(path)
    except (OSError, ValueError):
        return None
    if not stat.S_ISREG(own.st_mode) or own.st_nlink < 2:
        return None
    for seen, other in enumerate(hook_config_files(root)):
        if seen >= ALIAS_LIMIT:
            return f"{rel(path, root)} (a hard link that cannot be checked against all hook configuration)"
        try:
            found = os.stat(other)
        except OSError:
            continue
        if (found.st_dev, found.st_ino) == (own.st_dev, own.st_ino) and os.path.normcase(
            os.path.abspath(other)
        ) != os.path.normcase(os.path.abspath(path)):
            return rel(other, root)
    return None


def hook_config_locations(root):
    """Every place hook configuration lives, relative to the project root, lower case."""
    home = os.path.expanduser("~")
    found = list(HOOK_CONFIG_ITEMS) + [rel(os.path.join(home, item), root) for item in HOME_HOOK_CONFIG_ITEMS]
    found += [plugin_root(root)] if plugin_root(root) else []
    return [item.lower() for item in found]


def with_folders(locations):
    """The locations and every folder above them (`.github/hooks` gives `.github` too)."""
    parts = [loc.split("/") for loc in locations]
    return sorted({"/".join(p[:i]) for p in parts for i in range(1, len(p) + 1)})


def hook_glob_matches(pattern, candidates):
    """True when a shell glob (braces expanded) or a leading run of its parts could match one of the relative
    candidate paths, so `.clau*`, `.github/*/x.json` and `.ainative/h*/*.py` count. Unknown folders count as
    `**`; a run of only such parts is not judged, so `$DIR/*.txt` stays allowed. Too many alternatives to
    check count as a match."""
    try:
        patterns = expand_braces(pattern)
    except BraceLimit:
        return True
    for expanded in patterns:
        words = [p for p in norm(expanded).split("/") if p not in ("", ".")]
        parts = ["**" if UNKNOWN_PART.search(p) else p for p in words]
        for i in range(1, len(parts) + 1):
            if all(p == "**" for p in parts[:i]):
                continue
            regex = glob_regex("/".join(parts[:i]))
            if any(regex.fullmatch(c) for c in candidates):
                return True
    return False


def hook_config_written(path, spelled, root, holds=True):
    """The hook configuration a shell write, removal or move of path would change, as named, or None.

    The path itself (and its link target) is judged; with holds, a folder that holds a hook configuration
    location (the project root, the home folder, `.claude`, `.github`, `.github/hooks`, ...) counts too,
    existing or not; a glob counts when it could match one. A word whose folder is unknown is judged by its
    spelling, normalised (`~/.claude/./settings.json`): a hook configuration name (`settings.json`, `hooks`)
    there is refused, since it may be in a hook configuration folder (`cd ~/.claude && rm settings.json`).
    """
    locations = hook_config_locations(root)
    if path is None:
        word = posixpath.normpath(windows_name(spelled)) if spelled else spelled
        base = word.rstrip("/").rsplit("/", 1)[-1].lower()
        if is_hook_config(word) or UNRESOLVED_HOOK_FOLDER.search(word) or base in HOOK_CONFIG_NAMES:
            return spelled
        items = HOOK_CONFIG_ITEMS + HOME_HOOK_CONFIG_ITEMS
        if GLOB_CHARS.search(word) and hook_glob_matches(word, with_folders(items)):
            return spelled
        return None
    for view in views(path, root):
        low = windows_name(view).lower().rstrip("/")
        held = holds and any(low in (".", loc) or loc.startswith(low + "/") for loc in locations)
        if is_hook_config(view) or held or in_plugin_root(view, root):
            return described(path, root, view)
        if GLOB_CHARS.search(view) and hook_glob_matches(view, with_folders(locations)):
            return described(path, root, view)
    alias = hook_config_alias(path, root) or (holds and above_link_target(path, root))
    return described(path, root, alias) if alias else None


def above_link_target(path, root):
    """The hook configuration whose link target lies under the folder path, relative to the root, or None:
    removing or moving that folder takes the target with it."""
    above = real_name(path).rstrip(os.sep) + os.sep
    return next(
        (rel(v, root) for k, v in hook_config_link_targets(root).items() if k.startswith(above)), None
    )


def is_contents_word(spelled):
    """True when a copy source is spelled as a folder's contents (`.`, `x/.`, or `x/`, which BSD and macOS
    `cp -R` read as the contents): it lands as many names in the destination, not as one."""
    word = norm(spelled or "")
    return word in (".", "./") or word.endswith(("/.", "/"))


def lands_as_one_name(src, spelled):
    """True when a copy or move of src into a folder lands as that folder/basename(src) only: src is spelled
    without a glob and not as a folder's contents (`x/.`, `x/*`, `.`, or `x/`, which BSD and macOS `cp -R`
    read as the contents)."""
    return bool(src) and not is_contents_word(spelled) and not GLOB_CHARS.search(norm(spelled or ""))


def transfer_words(args):
    """Every word a copy, move or link argument list could name as a file, without deciding which one is the
    destination: each argument as spelled, a value bound to an option (`--target-directory=x`, `-Dest:x`), and
    each tail of a short option cluster, since any of them may be an attached value (`-tDIR`, `-rtDIR`)."""
    words = []
    for arg in args:
        words.append(arg)
        if arg[:1] in "-" + PS_DASHES and len(arg) > 1:
            body = arg.lstrip("-" + PS_DASHES)
            words += [body.split(sep, 1)[1] for sep in "=:" if sep in body]
            words += [] if arg.startswith("--") else [arg[i:] for i in range(2, len(arg))]
    return [w for w in dict.fromkeys(words) if w]


def no_target_option(args):
    """True when an argument may be GNU `-T` / `--no-target-directory` (the destination folder is replaced,
    not added to): any short option cluster holding a T, or an abbreviation of the long option."""
    return any(
        (a[:1] in "-" + PS_DASHES and not a.startswith("--") and "T" in a)
        or is_long_option(a, "--no-target-directory")
        for a in args
    )


def hard_link_option(args):
    """True when an argument may be GNU cp's `-l` / `--link` (hard links instead of copies): any short option
    cluster holding an l (`-rl`, `-al`), or an abbreviation of the long option (`--li`)."""
    return any(
        (a[:1] in "-" + PS_DASHES and not a.startswith("--") and "l" in a) or is_long_option(a, "--link")
        for a in args
    )


def recursive_option(args):
    """True when an argument may make a copy recursive: a short option cluster holding r, R or a (`-rl`, `-a`,
    PowerShell's `-Recurse`), or an abbreviation of `--recursive` or `--archive`."""
    return any(
        (a[:1] in "-" + PS_DASHES and not a.startswith("--") and set(a[1:]) & set("rRa"))
        or is_long_option(a, "--recursive")
        or is_long_option(a, "--archive")
        for a in args
    )


def second_name_of_hook_config(root):
    """A hook configuration file that has a name outside hook configuration (a hard link somewhere), relative
    to the root, or None. Asked from the protected side it is exact and cheap: a file's link count against the
    names found for it among the hook configuration files. No hard link to hook configuration can be written
    through unless this names one, however the write is spelled."""
    names = {}
    for seen, path in enumerate(hook_config_files(root)):
        if seen >= ALIAS_LIMIT:
            return "hook configuration (too many files to check for hard links)"
        try:
            own = os.stat(path)
        except OSError:
            continue
        # A symbolic link to a file with several names: which of them are meant to be hook configuration
        # cannot be told (two links to two names of one file look complete), so it counts as a second name.
        if os.path.islink(path) and stat.S_ISREG(own.st_mode) and own.st_nlink > 1:
            return rel(path, root)
        # Real names count, each once, by resolved path: a symbolic link stands for the one name of the file
        # it points to, and one file listed twice (a project in the home folder) is one name.
        if stat.S_ISREG(own.st_mode) and own.st_nlink > 1:
            found = names.setdefault((own.st_dev, own.st_ino), (own.st_nlink, path, set()))
            found[2].add(real_name(path))
    return next((rel(path, root) for links, path, real in names.values() if links > len(real)), None)


SECOND_NAME_REASON = (
    "{word} cannot be checked file by file while {path} has a second name (a hard link) outside hook "
    "configuration; a person removes that link first"
)


UNCHECKED_REASON = (
    "{word} cannot be checked file by file while links under {path} lead into more files than can be checked"
)


# Writers that only take content, never file names, from pipeline input.
PIPED_CONTENT_WRITERS = {"tee", "tee-object", "out-file"}


def inexact_write_refusal(name, args, cwd, words, root, fed=False):
    """Why a write whose files cannot be listed exactly is refused, or None: only while some hook
    configuration file has a second name (second_name_of_hook_config) or the links under hook configuration
    could not all be followed (UNCHECKED_LINKS). Inexact are a glob or unresolved
    write word, a writer that may take file names from a pipeline (fed), and a copy that takes pipeline
    input, an unresolved word, or folders recursively or with `-T`.
    A write to named files is judged exactly, by file identity, so it is not refused here."""
    inexact = next((w for w in words if GLOB_CHARS.search(w) or resolve_word(cwd, w) is None), None)
    if not inexact and fed and name in WRITES_ALL_ARGS and name not in PIPED_CONTENT_WRITERS:
        inexact = "pipeline input"  # `Get-ChildItem x | Set-Content -Value y`: the files come down the pipe
    if not inexact and name in COPIES:
        copied = transfer_words(args)
        plain = [a for a in args if not (a[:1] in "-" + PS_DASHES and len(a) > 1)]
        folders = [w for w in copied if os.path.isdir(resolve_word(cwd, w) or "")]
        merges = folders and (recursive_option(args) or no_target_option(args))
        inexact = next((w for w in copied if GLOB_CHARS.search(w) or resolve_word(cwd, w) is None), None)
        inexact = inexact or (folders[0] if merges else None) or (None if plain else "pipeline input")
    if not inexact:
        return None
    second = second_name_of_hook_config(root)
    if second:
        return SECOND_NAME_REASON.format(word=inexact, path=second)
    # Link discovery that stopped short clears no write (hook_config_alias); one that cannot be listed
    # exactly never reaches that check, so it is refused here.
    unchecked = hook_config_link_targets(root).get(UNCHECKED_LINKS)
    return UNCHECKED_REASON.format(word=inexact, path=rel(unchecked, root)) if unchecked else None


def anchored_glob_hit(path, root):
    """The hook configuration a glob in a known folder could match (or a folder above one), as named, or None.
    Unlike hook_glob_matches it is anchored at that folder: `src/*.py` cannot match `.claude/adlc.py`."""
    view = windows_name(rel(path, root)).lower()
    parts = [p for p in view.split("/") if p not in ("", ".")]
    candidates = with_folders(hook_config_locations(root))
    for i in range(1, len(parts) + 1):
        pattern = glob_regex("/".join(parts[:i])).pattern.removeprefix("(?:.*/)?")
        if any(re.fullmatch(pattern, c, re.IGNORECASE) for c in candidates):
            return view
    return None


def word_hook_hit(cwd, word, root, holds=True):
    """hook_config_written for one shell word in cwd, with a glob in a known folder judged anchored there and
    by each file it matches (expanded_hook_hit)."""
    path = resolve_word(cwd, word)
    if GLOB_CHARS.search(word) and not UNKNOWN_PART.search(word) and (path or cwd):
        return anchored_glob_hit(path or os.path.join(cwd, word), root) or expanded_hook_hit(cwd, word, root)
    return hook_config_written(path, word, root, holds)


def is_junction(path):
    """True for a Windows junction (a folder link os.path.islink does not report); Python 3.12 has
    os.path.isjunction, earlier ones are asked through lstat's reparse tag."""
    if hasattr(os.path, "isjunction"):
        return os.path.isjunction(path)
    try:
        return getattr(os.lstat(path), "st_reparse_tag", 0) == getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", -1)
    except OSError:
        return False


# Most folder entries a write glob's reach is scanned for before the write is refused instead.
GLOB_SCAN_LIMIT = 5000


def expanded_hook_hit(cwd, word, root):
    """The hook configuration a file a glob in a known folder could match is a link to (hard or symbolic:
    `echo x > backup/*.txt` where backup/copy.txt is .claude/settings.json), or None. The shell expands the
    glob before it writes, and shells read patterns differently (`[^x]`, extglob, zsh's `**`), so no matcher
    is trusted: every entry the glob could reach, from its first folder without a glob down as many levels as
    it has parts (any depth for `**`), is judged. Names are judged by the spelling (anchored_glob_hit); here
    only links are, so a plain file costs one lstat. Past GLOB_SCAN_LIMIT entries the write is refused."""
    if cwd is None or not GLOB_CHARS.search(word) or UNKNOWN_PART.search(word):
        return None
    spelled = native_path(word)
    full = norm(spelled if os.path.isabs(spelled) else os.path.join(cwd, spelled))
    parts = full.split("/")
    first = next(i for i, part in enumerate(parts) if GLOB_CHARS.search(part))
    if ".." in parts[first:]:
        return f"{word} (climbs out of the folders a glob matches)"
    base = "/".join(parts[:first]) or "/"
    base += "/" if DRIVE_PART.match(base) else ""  # `C:` alone is the drive's current folder, not its root
    depth = None if "**" in "".join(parts[first:]) else len(parts) - first
    seen, visited = 0, {}
    # Folders reached through a link: a plain file in one may be hook configuration under another name.
    linked = {base: os.path.normcase(os.path.realpath(base)) != os.path.normcase(os.path.abspath(base))}
    # Linked folders are followed, since the shell's glob walks through them; each folder is walked once.
    for here, dirs, files in os.walk(base, followlinks=True):
        try:
            own = os.stat(here)
        except OSError:
            dirs[:] = []
            continue
        through = linked.get(here, True)
        # A folder seen directly is walked again when reached through a link: its files have other names.
        level = len(norm(os.path.relpath(here, base)).split("/")) if here != base else 0
        # Walked again too when reached nearer the top, where the glob reaches further into it.
        key = (own.st_dev, own.st_ino, through)
        if key in visited and (depth is None or visited[key] <= level):
            dirs[:] = []
            continue
        visited[key] = level
        for name in dirs + files:
            seen += 1
            if seen > GLOB_SCAN_LIMIT:
                return f"{word} (reaches more files than can be checked)"
            entry = os.path.join(here, name)
            if name in dirs:
                linked[entry] = through or os.path.islink(entry) or is_junction(entry)
            hit = link_hook_hit(entry, root, through)
            if hit:
                return hit
        if depth is not None and level + 1 >= depth:
            dirs[:] = []
    return None


def link_hook_hit(path, root, through=False):
    """The hook configuration path is a symbolic or hard link to, or (through a linked folder) is under
    another name, as named, or None; a plain file in a plain folder costs one lstat."""
    try:
        own = os.lstat(path)
    except OSError:
        return None
    if through:
        view = next((v for v in views(path, root) if is_hook_config(v) or in_plugin_root(v, root)), None)
        if view:
            return described(path, root, view)
    if stat.S_ISLNK(own.st_mode) or is_junction(path):
        view = hook_config_view(path, root)
        return described(path, root, view) if view else None
    if hook_config_link_targets(root):
        # A glob may match the place a hook configuration link points to, or a folder above it.
        alias = hook_config_alias(path, root) or above_link_target(path, root)
        return described(path, root, alias) if alias else None
    if stat.S_ISREG(own.st_mode) and own.st_nlink > 1:
        alias = hook_config_alias(path, root)
        return described(path, root, alias) if alias else None
    return None


def transfer_hook_refusal(name, args, cwd, root, cmd=""):
    """Why a copy, move or link may change hook configuration, or None. Judged without deciding which word is
    the destination, since GNU cp/mv/ln and PowerShell's Copy-Item/Move-Item (`cp` and `mv` are its aliases)
    read the same words differently:

    - every word, option values included (transfer_words), may be written: a move or link also removes or
      renames its sources, so for them a folder holding hook configuration counts too (`mv x .`);
    - a word naming an existing or unknown folder may receive the others: each lands there under its own
      name, and when the folder holds hook configuration every other word must land as one name, with no `-T`;
    - the current folder may receive each word (PowerShell copies there without a destination), and receives
      pipeline input when no word is given (`Get-ChildItem x | Copy-Item`).

    Copying from hook configuration is therefore refused too; reading it stays allowed."""
    words = transfer_words(args)
    plain = [a for a in args if not (a[:1] in "-" + PS_DASHES and len(a) > 1)]
    if not plain:
        hit = hook_config_written(cwd, ".", root)
        return HOOK_CONFIG_REASON.format(path=hit) if hit else None
    receivers = [(cwd, ".", False)]
    for word in words:
        path = resolve_word(cwd, word)
        folder = bool(path and os.path.isdir(path))
        if folder or (path is None and not GLOB_CHARS.search(word)):
            receivers.append((path, word, True))
        if folder and name in COPIES:
            # A hard-link copy of a folder (`cp -rl .claude backup`) gives each file in it a second name to
            # write through, so a folder that is or holds hook configuration counts as written.
            hit = hard_link_option(args) and hook_config_written(path, word, root)
            if hit:
                return HOOK_CONFIG_REASON.format(path=hit)
            continue
        hit = word_hook_hit(cwd, word, root)
        if hit:
            return HOOK_CONFIG_REASON.format(path=hit)
    for folder, spelled, named in receivers:
        for word in (w for w in words if w != spelled):
            hit = landing_hit(cwd, folder, word, root)
            if hit:
                return HOOK_CONFIG_REASON.format(path=hit)
        sources = [w for w in plain if w != spelled]
        hit = named and folder and name in COPIES and copied_link_hit(cwd, folder, sources, args, root)
        if hit:
            return HOOK_CONFIG_REASON.format(path=hit)
        if folder is None:
            # An unknown folder may hold hook configuration: anything landing there as many names, or in place
            # of the folder, cannot be judged.
            if no_target_option(args) or any(is_contents_word(w) or GLOB_CHARS.search(w) for w in sources):
                return HOOK_CONFIG_REASON.format(path=spelled)
            continue
        held = spelled != "." or folder != cwd
        if held and hook_config_written(folder, spelled, root):
            if not sources or no_target_option(args) or any(is_contents_word(w) for w in sources):
                return HOOK_CONFIG_REASON.format(path=hook_config_written(folder, spelled, root))
    if name in RENAMES:
        hit = rename_hit(name, cmd, cwd, args, words, root)
        if hit:
            return HOOK_CONFIG_REASON.format(path=hit)
    return None


def copied_link_hit(cwd, folder, sources, args, root):
    """A link to hook configuration a copy into a known folder may write through, or None. A copy writes an
    existing file in place, so a hard link already where a file lands is written: a contents copy (`x/.`),
    `-T` or a recursive glob copy lands anywhere under the folder, and a folder lands under its own name."""
    whole = no_target_option(args) or any(is_contents_word(w) for w in sources)
    if whole or (recursive_option(args) and any(GLOB_CHARS.search(w) for w in sources)):
        return expanded_hook_hit(folder, "**", root)
    for word in sources:
        path = resolve_word(cwd, word)
        if not (path and os.path.isdir(path)):
            continue
        landed = os.path.join(folder, posixpath.basename(norm(word).rstrip("/")))
        if os.path.isdir(landed) and os.path.normpath(landed) != os.path.normpath(path):
            hit = expanded_hook_hit(landed, "**", root)
            if hit:
                return hit
    return None


# Rename-Item (`ren`, `rni`) and cmd's `ren`: the new name is a name in the source's own folder, not a path.
# util-linux and perl `rename` rename each file by a pattern (`rename .bak '' x.bak`, `rename 's/a/b/' x`).
PATTERN_RENAMES = {"rename", "prename", "file-rename", "perl-rename"}
RENAMES = {"ren", "rename-item", "rni", "rename", "prename", "file-rename", "perl-rename"}


# A new name computed when the command runs: a PowerShell script block, expression, variable or splat (`@p`).
COMPUTED_NAME = re.compile(r"[{}()$`]|^@")


def hook_folder_of(cwd, word, root):
    """True when word (or, for ".", cwd) lies directly in a folder holding hook configuration other than the
    project root (`.claude`, `.github/hooks`, the home folder), or in an unknown folder."""
    path = resolve_word(cwd, word)
    if path is None and cwd is not None and not UNKNOWN_PART.search(word):
        path = os.path.join(cwd, word)
    folder = cwd if word == "." else (os.path.dirname(os.path.normpath(path)) if path else None)
    if folder is None or GLOB_CHARS.search(folder):
        return True
    view = windows_name(rel(folder, root)).lower().rstrip("/")
    folders = with_folders(hook_config_locations(root))
    return view not in (".", "") and (view in folders or in_plugin_root(view, root))


def rename_hit(name, cmd, cwd, args, words, root):
    """The hook configuration a rename could create, or None:
    - every word taken as the new name in the folder of every other word (`Rename-Item .claude/x
      settings.json`), and by the name alone, since the source may come from the pipeline (`Get-Item
      .claude/x | Rename-Item -NewName settings.json`);
    - a new name computed when it runs (`-NewName {...}`) or a util-linux/perl `rename` pattern, when the
      command names hook configuration, or the current folder or a renamed file lies in a folder holding
      it."""
    computed = name in PATTERN_RENAMES or any(COMPUTED_NAME.search(w) for w in words)
    if computed:
        plain = [
            a for a in args if not (a[:1] in "-" + PS_DASHES and len(a) > 1) and not COMPUTED_NAME.search(a)
        ]
        if HOOK_NAMED.search(marker_text(cmd)) or any(hook_folder_of(cwd, w, root) for w in plain + ["."]):
            return "the renamed files"
    for word in words:
        base = posixpath.basename(norm(word).rstrip("/"))
        hit = hook_config_written(None, base, root) if base not in ("", ".", "..") else None
        if hit:
            return hit
    for source in words:
        path = resolve_word(cwd, source)
        folder = os.path.dirname(os.path.normpath(path)) if path else None
        for word in (w for w in words if w != source):
            base = posixpath.basename(norm(word).rstrip("/"))
            if not base or base in (".", ".."):
                continue
            hit = hook_config_written(os.path.join(folder, base) if folder else None, base, root)
            if hit:
                return hit
    return None


def landing_hit(cwd, folder, word, root):
    """The hook configuration word would change by landing in folder under its own name, or None. A word
    already in that folder (or naming it) lands nowhere new; an unknown folder is judged by the name alone."""
    base = posixpath.basename(norm(word).rstrip("/"))
    if not base or base in (".", ".."):
        return None
    if folder is None:
        return hook_config_written(None, base, root)
    target = os.path.normpath(os.path.join(folder, base))
    here = resolve_word(cwd, word)
    if here and os.path.normpath(here) in (target, os.path.normpath(folder)):
        return None
    if GLOB_CHARS.search(base):
        # Which entries the glob lands on is the shell's call, so every link already in the folder counts.
        return anchored_glob_hit(target, root) or expanded_hook_hit(folder, "*", root)
    return hook_config_written(target, base, root)


# The one spelling of `render_settings --write` that the presets' `ask` rule
# `Bash(python .claude/adlc.py render_settings --write:*)` matches, as Claude Code compares it: text.
RENDER_WRITE_PREFIX = "python .claude/adlc.py render_settings --write "
# Characters that let the shell pass `--write` while the text differs (quotes, escapes, expansions), and
# separators that put a second command beside it.
RENDER_WRITE_UNSAFE = re.compile(r"""['"`$\\^%;&|<>\n\r\t]""")


def is_write_option(arg):
    """True for an argument argparse reads as render_settings' `--write` (it accepts abbreviations)."""
    name = arg.split("=", 1)[0].lower()
    return len(name) > 3 and "--write".startswith(name)


def render_write_reason(cmd):
    """Why a `render_settings --write` call is refused, or None. It must be spelled exactly as the presets'
    `ask` rule is (RENDER_WRITE_PREFIX, nothing quoted or expanded, one command), so Claude Code asks the
    user; any other spelling (`"--write"`, `--wr""ite`, another runner path) would match only the `allow`
    rule for the runner and write without asking."""
    if "render_settings" not in cmd.lower():
        return None
    try:
        parts = segments(tokenize(unescape(cmd)))
    except ValueError:
        parts = None
    writes = parts is None or any(
        any(is_write_option(a) for a in argv[i + 1 :])
        for argv, _, _, _ in parts
        for i, word in enumerate(argv)
        if "render_settings" in word.lower()
    )
    if not writes:
        return None
    text = cmd.strip()
    if text.startswith(RENDER_WRITE_PREFIX) and not RENDER_WRITE_UNSAFE.search(text):
        return None
    return (
        "render_settings --write changes hook configuration (.claude/settings.json) and runs only as one "
        "command spelled `python .claude/adlc.py render_settings --write --stacks <csv> --existing "
        ".claude/settings.json`, with nothing quoted, so Claude Code asks the user first"
    )


def hook_config_reason(cmd, writes, transfers, root):
    """Why a shell command may not run because it changes hook configuration, or None."""
    reason = render_write_reason(cmd)
    if reason:
        return reason
    if HOOK_NAMED.search(marker_text(cmd)) and INDIRECT.search(marker_text(cmd)):
        return "a command naming hook configuration runs through another shell, xargs, find or a variable"
    for path, spelled in writes:
        hit = hook_config_written(path, spelled, root)
        if hit:
            return HOOK_CONFIG_REASON.format(path=hit)
    return None


def is_secret_path(r):
    """True for a protected secret or system path; case-insensitive for the same reason."""
    return any(re.search(p, r, re.IGNORECASE) for p in SECRET_PATHS)


def secret_view(path, root):
    """The first view of path that is a protected secret/system path, or None. A directory (a Grep path)
    is judged with a trailing slash, so `secrets` itself counts."""
    is_dir = os.path.isdir(path)
    for view in views(path, root):
        if is_secret_path(view) or (is_dir and is_secret_path(view + "/")):
            return view
    return None


# --- Edits and searches -----------------------------------------------------------------------------------
TEST_PATH = re.compile(
    r"(^|/)(tests?|__tests__|src/test)/|(^|/)test_[^/]*\.py$|_test\.(py|go)$|\.(test|spec)\.[cm]?[jt]sx?$"
    r"|Tests?\.(cs|java|kt)$|(^|/)[^/]*\.Tests?/"
)


SECRET_CONTENT = [
    (r"AKIA[0-9A-Z]{16}", "AWS access key"),
    (r"-----BEGIN (RSA |EC |OPENSSH |)PRIVATE KEY-----", "private key"),
    (r"\bgh[pousr]_[A-Za-z0-9]{36,}\b", "GitHub token"),
    (r"\bsk-(ant-)?[A-Za-z0-9_-]{32,}\b", "API key"),
    (r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b", "Slack token"),
    (r"AccountKey=[A-Za-z0-9+/=]{40,}", "Azure storage key"),
    (
        r"(?i)(Server|Data Source|Host)=[^\"'\n]*;\s*(Password|Pwd)=[^;\"'\s]{4,}",
        "connection string with a password",
    ),
    (r"_authToken=[A-Za-z0-9._\-]{8,}", "npm auth token"),
]


# Names a search glob is tried against: one or more per SECRET_PATHS rule (tests check each is protected).
SECRET_SAMPLES = (
    ".env",
    ".env.local",
    ".env.production",
    "secrets/x",
    "secrets/sub/x",
    "secret/x",
    "server.pem",
    "tls.key",
    "cert.pfx",
    "cert.p12",
    "id_rsa",
    ".ssh/id_ed25519",
    ".git/config",
    "local.settings.json",
    "app.publishsettings",
    "appsettings.Development.local.json",
)


# A glob must name one of these to count as aimed at secrets, so a bare `*` or `**/*` stays allowed.
SECRET_GLOB_WORDS = ("env", "secret", "pem", "key", "pfx", "p12", "id_rsa", "id_ed25519", ".git", "settings")


# Brace alternations multiply (`{a,b}` 30 times is a billion words), and a hook that runs past its timeout may
# let the command through. Past BRACE_LIMIT words the expansion stops and the caller refuses.
BRACE_LIMIT = 1024


class BraceLimit(Exception):
    """A brace expansion that would give more than BRACE_LIMIT words."""


def expand_braces(glob):
    """Every glob a ``{a,b}`` alternation expands to (nested braces included), in order. Raise BraceLimit past
    BRACE_LIMIT globs; the work done before that is bounded by the limit too."""
    done, pending = [], [glob]
    while pending:
        current = pending.pop()
        match = re.search(r"\{([^{}]*)\}", current)
        if not match:
            done.append(current)
        else:
            head, tail = current[: match.start()], current[match.end() :]
            pending += [head + option + tail for option in reversed(match.group(1).split(","))]
        if len(done) + len(pending) > BRACE_LIMIT:
            raise BraceLimit(glob)
    return done


def glob_regex(glob):
    """A regex for the paths a search glob can match, anchored anywhere below the search root (a glob without
    a slash matches a file name in any folder). ``[...]`` classes are widened to any one character."""
    glob = norm(glob).removeprefix("./").lstrip("/")
    out, i = "(?:.*/)?", 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif glob.startswith("**", i):
            out, i = out + ".*", i + 2
        elif glob[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif glob[i] == "?" or (glob[i] == "[" and "]" in glob[i + 1 :]):
            i = glob.index("]", i) + 1 if glob[i] == "[" else i + 1
            out += "[^/]"
        else:
            out, i = out + re.escape(glob[i]), i + 1
    return re.compile(out, re.IGNORECASE)


def is_secret_glob(glob):
    """True when a Grep ``glob`` or Glob ``pattern`` names secrets (``.env*``, ``secrets/**``, ``*.pem``,
    ``id_rsa*`` ...): it mentions a secret word and could match a protected file, or has too many brace
    alternatives to check."""
    if not isinstance(glob, str) or not any(word in glob.lower() for word in SECRET_GLOB_WORDS):
        return False
    try:
        globs = expand_braces(glob)
    except BraceLimit:
        return True
    return any(glob_regex(g).fullmatch(sample) for g in globs for sample in SECRET_SAMPLES)


# --- Shell commands ---------------------------------------------------------------------------------------
SECRET_FILE = r"""(secrets?[/\\]|\.(pem|key|pfx|p12)\b|\bid_(rsa|ed25519)\b)"""


# A command that names a folder holding hook configuration, refused when it cannot be parsed or its check
# crashes. Every folder counts, not only the hook files in it: such a command may remove or move the folder,
# or write the runner (.claude/adlc.py) or the plugins. Matched against the command as written and as bash
# reads its backslashes (marker_text).
HOOK_MARKER = r"""\.(claude|cursor|github|ainative)\b"""


def marker_text(cmd):
    """cmd in every reading a marker must see, one per line: as written; with bash's backslash escapes removed
    (`.clau\\de` is `.claude`); and both again with line continuations removed (`.clau\\<newline>de`)."""
    joined = re.sub(r"\\\r?\n", "", cmd)
    return "\n".join([cmd, unescape(cmd), joined, unescape(joined)])


# Anything that makes an unevaluable command too risky to let through unchecked.
PROTECTED_MARKER = r"\b(spec|design)\.md\b|\.env\b|" + SECRET_FILE + "|" + HOOK_MARKER


# Commands that print or copy a file, in POSIX shells and PowerShell (including common aliases).
READERS = (
    r"\b(cat|less|more|head|tail|type|bat|Get-Content|gc|Select-String|sls|Import-Csv|cp|copy|Copy-Item|"
    r"scp|base64|xxd|od|strings)\b"
)


# A destructive verb among the leading subcommand words of a cloud CLI (`az group delete`,
# `aws --profile p dynamodb delete-table`, `aws s3 rm`), never in an option value, branch name or title.
# An option and its unquoted value are skipped as one unit (lookahead + backreference = atomic group, as
# Python 3.10 has no `(?>...)`), so a value such as `--title remove-old` is never read as a subcommand.
_CLOUD_OPTION = r"""(?=(?P<opt>\s+--?[a-z][\w-]*(?:[ =][^\s"'-]\S*)?))(?P=opt)"""


_CLOUD_WORD = r"\s+[a-z]\w*(?:-\w+)*"


CLOUD_DELETE = (
    rf"\b(?:az|aws|gcloud)(?:{_CLOUD_WORD}|{_CLOUD_OPTION}){{0,8}}?"
    r"\s+(?:[a-z]\w*-)*(?:delete|remove|destroy|terminate)(?:-\w+)*(?:\s|$)"
    r"|\baws\s[^|;&]*?\bs3\s+rm\b"
)


# Git options that run a command, write a file or override config. The read-only git commands are allowed
# by prefix (`git fetch:*`, `git log:*`, ...), so these must be refused whatever subcommand carries them.
_GIT_ARG = r"(?<![\w./-])git\s(?:[^|;&]*\s)?"


_OPTION_END = r"(?=[\s=]|$)"


RULES = [
    (
        r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f?\s+(/|~|\$HOME|\*|\.)(\s|$)",
        "recursive delete of root, home or whole tree",
    ),
    (r"\bgit\s+push\b.*(--force\b|-f\b|--force-with-lease\b)", "force push"),
    # A short-option group carrying f (`-vf`, `-uf`, `-fq`) forces too.
    (r"\bgit\s+push\b[^|;&]*\s-[a-z]*f[a-z]*(?=[\s|;&]|$)", "force push (-f in a short-option group)"),
    (
        r"\bgit\s+push\b[^|;&]*:",
        "push with an explicit refspec (src:dst) - push your branch by name",
    ),
    (r"\bgit\s+push\b[^|;&]*\s\+\S", "force push (+ refspec)"),
    (
        r"\bgit\s+push\b[^|;&]*\s(--mirror|--all|--delete|--prune|-d)(?=[\s=|;&]|$)",
        "push with --mirror, --all, --delete or --prune",
    ),
    (
        r"""\bgit\s+push\b[^|;&]*\s["']?(refs/heads/)?(main|master|develop|AINative_Develop)["']?(?=[\s|;&]|$)""",
        "direct push to a protected branch (main / AINative_Develop); open a PR instead",
    ),
    (
        _GIT_ARG + r"--(upload-pack|receive-pack)" + _OPTION_END,
        "git --upload-pack / --receive-pack (runs a command)",
    ),
    (
        _GIT_ARG + r"--exec" + _OPTION_END + r"|" + _GIT_ARG + r"--exec-path=",
        "git --exec / --exec-path (runs a command)",
    ),
    (_GIT_ARG + r"--output" + _OPTION_END, "git --output (writes a file)"),
    (_GIT_ARG + r"--ext-diff" + _OPTION_END, "git --ext-diff (runs an external diff driver)"),
    (r"\bgit\s+reset\s+--hard\b", "git reset --hard (discards work)"),
    (r"\bgit\s+clean\s+-[a-zA-Z]*f", "git clean -f (deletes untracked files)"),
    (r"(curl|wget)[^|]*\|\s*(sudo\s+)?(ba|z)?sh\b", "piping a download into a shell"),
    (READERS + r"[^|;&]*\.env(?!\.(example|sample|template))(\.|\b)", "reading a .env file"),
    (
        READERS + r"[^|;&]*" + SECRET_FILE,
        "reading or copying a secret file (secrets/, *.pem, *.key, *.pfx, *.p12, SSH keys)",
    ),
    (r"\b(printenv|env)\s*$", "dumping all environment variables"),
    (r"\bDROP\s+(DATABASE|SCHEMA|TABLE)\b", "DROP statement"),
    (r"\bTRUNCATE\s+TABLE\b", "TRUNCATE statement"),
    (r"\bterraform\s+(apply|destroy)\b", "terraform apply/destroy (run via pipeline)"),
    (r"\bkubectl\s+(delete|drain)\b", "kubectl delete/drain"),
    (CLOUD_DELETE, "cloud resource deletion"),
    (r"\bchmod\s+-R\s+777\b", "chmod -R 777"),
    (
        r"\b(npm|pnpm|yarn)\s+publish\b|\bdotnet\s+nuget\s+push\b|\btwine\s+upload\b|\bcargo\s+publish\b"
        r"|\bmvn\b[^|;&]*\bdeploy\b|\bgradlew?\b[^|;&]*\bpublish\w*\b",
        "publishing a package",
    ),
    (r"\bdocker\s+(image\s+)?push\b", "pushing a container image"),
    (r"\bdotnet\s+ef\s+database\s+drop\b", "dropping a database"),
    (
        r"\bdotnet\s+ef\s+database\s+update\b[^|;&]*--connection\b",
        "migrating an explicit (possibly shared) database",
    ),
    (
        r"\bRemove-Item\b.*-Recurse\b.*\s(C:\\|~|\$HOME|\*|\.)(\s|$)",
        "recursive Remove-Item of drive, home or whole tree",
    ),
]


# --- Shell write targets (ruling R45) -------------------------------------------------------------------
# A command is split into segments (`;`, `&&`, `||`, `|`, `&`, newlines). The working directory is followed
# through `cd`/`Set-Location`/`pushd` segments, and every file a segment writes (redirects, tee, sed -i,
# perl -i, truncate, cp/mv/rm and the PowerShell file cmdlets) is resolved against it and judged like an
# edit: requested path and realpath target, approved or unjudgeable front matter (_common.approval_block).
# This is a guardrail, not a sandbox: interpreters (`python -c`), `git checkout -- <file>` and unusual
# syntax are not modelled; CI's spec gate and branch policies are the enforcement.

# Every non-option argument may be a written file (over-approximation: a value that is not a path never
# resolves to a gated artifact).
WRITES_ALL_ARGS = {
    "tee",
    "tee-object",
    "truncate",
    "rm",
    "unlink",
    "del",
    "erase",
    "ri",
    "remove-item",
    "set-content",
    "sc",
    "add-content",
    "ac",
    "out-file",
    "new-item",
    "ni",
    "clear-content",
    "clc",
    "rmdir",
    "rd",
}


# Commands whose file operands are read (a pattern argument is judged too, so a pattern spelled like a glob
# over secret files is refused).
READERS_BY_NAME = {
    "cat",
    "less",
    "more",
    "head",
    "tail",
    "type",
    "bat",
    "get-content",
    "gc",
    "select-string",
    "sls",
    "import-csv",
    "scp",
    "base64",
    "xxd",
    "od",
    "strings",
    "grep",
    "egrep",
    "fgrep",
    "rg",
    "findstr",
    "sort",
    "diff",
}


COPIES = {"cp", "copy", "cpi", "copy-item"}


# A move writes its destination and removes its sources.
MOVES = {
    "mv",
    "move",
    "mi",
    "move-item",
    "ren",
    "rename-item",
    "rni",
    "rename",
    "prename",
    "file-rename",
    "perl-rename",
}


# Most entries a removed or moved folder is searched for approved specs before giving up (and denying).
WALK_LIMIT = 5000


IN_PLACE = {"sed": re.compile(r"^(-[a-zA-Z]*i|--in-place)"), "perl": re.compile(r"^-[a-zA-Z]*i")}


# GNU coreutils commands, whose short option clusters (`-rt DIR`, `-T`) are read; PowerShell's are not.
GNU_TRANSFERS = {"cp", "mv", "ln"}


UNRESOLVED_NAMES = {"spec.md", "design.md"}


GLOB_CHARS = re.compile(r"[*?\[]")


# A path part that names an unknown folder (`$DIR`, `$(pwd)`, `~`), judged as any folders.
UNKNOWN_PART = re.compile(r"[$`~]")


PYTHONS = {"python", "python3", "py"}


# Folders whose every file is protected (`secrets/x`, `.ssh/id_ed25519`, `.git/config`).
SECRET_FOLDERS = sorted({sample.split("/")[0] for sample in SECRET_SAMPLES if "/" in sample})


def adds_to_folder(name, args, cwd, transfer):
    """True when this copy or move only adds names to an existing destination folder: every source lands as
    folder/basename(source) (lands_as_one_name) and no `-T` makes the destination the name written. Only then
    is the folder itself left out of the writes; a contents copy (`cp -r x/. .`) still writes the folder."""
    dest = resolve_word(cwd, transfer[0])
    if not transfer[2] or not (dest and os.path.isdir(dest)) or no_target_directory(name, args):
        return False
    if not transfer[1]:
        return False
    return all(lands_as_one_name(resolve_word(cwd, w), w) for w in transfer[1])


# GNU cp/mv/ln short options that take a value, attached (`-Sbak`, `-tDIR`) or as the next word.
GNU_VALUED = "St"
# GNU cp/mv/ln long options that take a value as the next word when no `=` is given.
GNU_VALUED_LONG = ("--suffix", "--target-directory", "--sparse", "--no-preserve")


def gnu_cluster(arg):
    """(flag letters, valued letter or "", attached value) of a GNU short option cluster such as `-sfSbak`:
    letters after a valued option (`S`, `t`) are its value, never flags (`-Ssettings` is not `-s`)."""
    flags = ""
    for i, char in enumerate(arg[1:], 1):
        if char in GNU_VALUED:
            return flags, char, arg[i + 1 :]
        flags += char
    return flags, "", ""


def gnu_options(args):
    """Each GNU option as (index, flag letters, valued letter, value, consumed words), skipping operands and
    the values options take; stops at `--`. A long option yields ("", name, value)."""
    i = 0
    while i < len(args):
        arg = args[i]
        nxt = args[i + 1] if i + 1 < len(args) else None
        if arg == "--":
            return
        if arg.startswith("--"):
            name, eq, value = arg.partition("=")
            takes = not eq and any(is_long_option(name, full) for full in GNU_VALUED_LONG)
            yield i, "", name, value if eq else (nxt if takes else ""), 2 if takes else 1
            i += 2 if takes else 1
        elif arg.startswith("-") and len(arg) > 1:
            flags, letter, value = gnu_cluster(arg)
            takes = bool(letter) and not value
            yield i, flags, letter, value if value else (nxt if takes else ""), 2 if takes else 1
            i += 2 if takes else 1
        else:
            i += 1


def gnu_operands(args):
    """The operands of a GNU cp/mv/ln argument list: every word that is neither an option nor the value an
    option takes as the next word (`-S x`, `--suffix x`, `-t x`), wherever it stands (GNU permutes, so
    `cp a b -S x` has operands a and b); every word after `--` is an operand."""
    skip = set()
    for i, _, _, _, used in gnu_options(args):
        skip.update(range(i, i + used))
    if "--" in args:
        skip.add(args.index("--"))  # gnu_options stops there: later words are operands
    return [a for i, a in enumerate(args) if i not in skip]


# Dashes PowerShell accepts before a parameter name besides `-`: en dash, em dash, horizontal bar.
PS_DASHES = "\u2013\u2014\u2015"


def split_ps_param(arg):
    """(parameter spelled with `-`, value bound with `:` or None) of a PowerShell argument: `-Dest:x` gives
    ("-Dest", "x"), and an en or em dash counts as `-`."""
    if arg[:1] in PS_DASHES:
        arg = "-" + arg[1:]
    if arg.startswith("-") and ":" in arg:
        name, value = arg.split(":", 1)
        return name, value
    return arg, None


# Copy-Item/Move-Item switches (and common parameters) that take no value; any other parameter is taken to
# consume the next word (`-Exclude x`, `-Filter x`, `-Path x`), so that word is never read as the destination.
PS_SWITCHES = (
    "-recurse",
    "-force",
    "-passthru",
    "-container",
    "-whatif",
    "-confirm",
    "-verbose",
    "-debug",
    "-usetransaction",
    "-usetx",
    "-vb",
    "-db",
    "-wi",
    "-cf",
)
# Copy-Item/Move-Item parameters whose value is a source (`-PSPath` and `-LP` are aliases of -LiteralPath).
PS_PATH_NAMES = ("-path", "-literalpath", "-pspath", "-lp")
# Parameters known to take a value that is neither a source nor the destination. Any other parameter of a
# PowerShell-named copy or move is unknown, and the command is judged on every word (see ps_unknown).
PS_VALUED = (
    "-exclude",
    "-include",
    "-filter",
    "-credential",
    "-fromsession",
    "-tosession",
    "-erroraction",
    "-warningaction",
    "-informationaction",
    "-errorvariable",
    "-warningvariable",
    "-informationvariable",
    "-outvariable",
    "-outbuffer",
    "-pipelinevariable",
    "-progressaction",
)


def is_ps_switch(name):
    """True when a PowerShell parameter name (with `-`) is a prefix of one of PS_SWITCHES."""
    low = name.lower()
    return len(low) >= 2 and any(switch.startswith(low) for switch in PS_SWITCHES)


def is_path_parameter(name):
    """True for `-Path` or `-LiteralPath` (or a prefix such as `-P`, `-Lit`): their value is a source. Checked
    before the switches, so an ambiguous `-P` (Path or PassThru) counts as a source rather than nothing."""
    low = name.lower()
    return len(low) >= 2 and any(full.startswith(low) for full in PS_PATH_NAMES)


def ps_unknown(args):
    """True when a Copy-Item/Move-Item argument list has a parameter that is not a known switch, source,
    destination or valued parameter: its value might be a source or the destination, so the guard cannot
    tell which word is written."""
    for arg in args:
        name, _ = split_ps_param(arg)
        if not (name.startswith("-") and len(name) > 1):
            continue
        low = name.lower()
        known = is_ps_switch(name) or is_path_parameter(name) or is_destination_parameter(name)
        if not known and not any(full.startswith(low) for full in PS_VALUED):
            return True
    return False


def ps_words(args):
    """(positional words, `-Path`/`-LiteralPath` values) of a Copy-Item/Move-Item argument list: every other
    parameter that is not a switch takes the next word (or its `:value`) as its value, so it is neither."""
    result, paths, i = [], [], 0
    while i < len(args):
        name, bound = split_ps_param(args[i])
        if name.startswith("-") and len(name) > 1:
            takes = bound == "" or (bound is None and (is_path_parameter(name) or not is_ps_switch(name)))
            value = bound if bound else (args[i + 1] if takes and i + 1 < len(args) else None)
            if is_path_parameter(name) and value:
                paths.append(value)
            i += 2 if takes else 1
            continue
        result.append(args[i])
        i += 1
    return result, paths


def ps_operands(args):
    """Every source and destination word of a Copy-Item/Move-Item argument list, `-Path` values first."""
    rest, paths = ps_words(args)
    return paths + rest


def is_destination_parameter(arg):
    """True for PowerShell's `-Destination` or an abbreviation of it (`-Dest`, `-D`): Copy-Item and Move-Item
    take any unique prefix, and no other of their parameters starts with D."""
    return len(arg) >= 2 and "-destination".startswith(arg.lower())


def target_directory(args, gnu=True):
    """(folder, other args) for GNU `-t DIR`, `-tDIR`, `-rt DIR`, `--target-directory[=]DIR` or PowerShell
    `-Destination DIR`; (None, args) without one. `-T` (no target directory) is not `-t`, and `-Stx` is a
    backup suffix, not `-t x`. The GNU forms are read only for GNU commands (gnu), so PowerShell's `-Path` is
    not `-t ath`."""
    if not gnu:
        for i, arg in enumerate(args):
            name, bound = split_ps_param(arg)
            if is_destination_parameter(name) and bound:  # `-Dest:x`; `-Dest: x` takes the next word
                return bound, args[:i] + args[i + 1 :]
            if is_destination_parameter(name) and i + 1 < len(args):
                return args[i + 1], args[:i] + args[i + 2 :]
        return None, args
    for i, _, letter, value, used in gnu_options(args):
        if (
            letter == "t" or (letter.startswith("--") and is_long_option(letter, "--target-directory"))
        ) and value:
            return value, args[:i] + args[i + used :]
    return None, args


def is_long_option(arg, full):
    """True when arg is full or a GNU abbreviation of it (`--t`, `--target`, `--no-target=`): getopt_long
    takes any unique prefix, so one letter after `--` counts. An ambiguous prefix (`--s`) matches every option
    it could name; the tool then refuses it, so nothing is written either way."""
    name = arg.split("=", 1)[0]
    return len(name) >= 3 and full.startswith(name)


def no_target_directory(name, args):
    """True for GNU `-T` / `--no-target-directory`: the destination is the name written, never a folder to
    add to. Read only for GNU commands."""
    return name in GNU_TRANSFERS and any(
        "T" in flags or (letter.startswith("--") and is_long_option(letter, "--no-target-directory"))
        for _, flags, letter, _, _ in gnu_options(args)
    )


def split_transfer(args, gnu=False, implicit=True):
    """(destination, sources) of a cp/mv-style argument list, as spelled; (None, []) without both. With
    implicit, PowerShell sources without a destination word go to the current folder (`.`)."""
    folder, rest_args = target_directory(args, gnu)
    if folder is not None:
        return folder, (gnu_operands if gnu else ps_operands)(rest_args)
    if not gnu:
        rest, paths = ps_words(args)
        # `-Path a b`: the first positional word is the destination. Without a destination word Copy-Item and
        # Move-Item copy into the current folder (`Copy-Item x`, `Copy-Item -Path x`).
        if paths:
            return (rest[0], paths + rest[1:]) if rest else ((".", paths) if implicit else (None, []))
        if len(rest) > 1:
            return rest[-1], rest[:-1]
        return (".", rest) if rest and implicit else (None, [])
    rest = gnu_operands(args)
    return (rest[-1], rest[:-1]) if len(rest) > 1 else (None, [])


# `{a,b}` with a comma: bash expands it into one word per alternative (`mv .claude{,.off}`).
BRACE_LIST = re.compile(r"\{[^{}]*,[^{}]*\}")


BRACE_LIMIT_REASON = f"a word expands to more than {BRACE_LIMIT} brace alternatives, too many to check"


def brace_expanded(words):
    """words with each bash brace alternation expanded, as bash passes them to the command. A word whose
    braces were all quoted (QuotedBraces) is literal to bash and kept as it is. Raise BraceLimit past
    BRACE_LIMIT words for one word."""
    out = []
    for word in words:
        bare = BRACE_LIST.search(word) and not isinstance(word, QuotedBraces)
        out += expand_braces(word) if bare else [word]
    return out


# Commands that make a link: a hard link gives a protected file a second name to write through, so every
# operand counts as written; a symbolic link writes only its link name (the last operand, mklink's first).
LINKERS = {"ln", "link", "mklink", "fsutil"}


def link_writes(name, args):
    """The operands a link command writes, as spelled."""
    operands = positionals(args)
    if name == "mklink":
        hard = any(a.lower() in ("/h", "/j") for a in operands)
        operands = [a for a in operands if not a.startswith("/") or len(a) > 2]
        return operands if hard else operands[:1]
    folder, rest_args = target_directory(args) if name == "ln" else (None, args)
    symbolic = name == "ln" and any(
        "s" in flags or (letter.startswith("--") and is_long_option(letter, "--symbolic"))
        for _, flags, letter, _, _ in gnu_options(rest_args)
    )
    if folder is not None:
        # `ln [-s] -t DIR a b`: the links are DIR/a and DIR/b, and DIR itself is judged as changed; a hard
        # link also gives a and b a second name, so they count as written too.
        named = gnu_operands(rest_args)
        links = [posixpath.join(norm(folder), posixpath.basename(norm(a).rstrip("/"))) for a in named]
        return [folder] + links + ([] if symbolic else named)
    operands = gnu_operands(args) if name == "ln" else operands
    if symbolic:
        return operands[-1:]
    return operands


def written_files(name, args):
    """(files written or removed, (destination, sources) of a copy or move) as spelled."""
    if name in WRITES_ALL_ARGS:
        return positionals(args), None
    if name in LINKERS:
        return link_writes(name, args), None
    if name in IN_PLACE:
        return (positionals(args), None) if any(IN_PLACE[name].match(a) for a in args) else ([], None)
    if name in COPIES or name in MOVES:
        # `cp` and `mv` are GNU tools in bash but Copy-Item and Move-Item aliases in PowerShell, and the shell
        # is not known: read them both ways and judge every destination and source either reading gives.
        dest, sources = split_transfer(args, name in GNU_TRANSFERS)
        # For cp/mv the PowerShell reading copies into the current folder (`cp -r x`) when GNU finds no
        # destination or no option is given; with GNU options and a GNU destination (`cp -a src dst`) it would
        # invent a destination bash never writes.
        plain = dest is None or not any(a.startswith("-") and len(a) > 1 for a in args)
        alt, alt_sources = split_transfer(args, False, plain) if name in GNU_TRANSFERS else (dest, sources)
        agreed = (alt, alt_sources) == (dest, sources)
        unknown = name not in GNU_TRANSFERS and ps_unknown(args)
        if dest is None and alt is None and not unknown:
            # No destination and no source word: in PowerShell the items come from the pipeline
            # (`Get-ChildItem x | Copy-Item`) and land in the current folder, which is judged as written.
            return ["."], (".", [], True, [])
        if dest is None:
            dest, sources, agreed = alt, alt_sources, True
        if (agreed or alt is None) and not unknown:
            return [dest] + (sources if name in MOVES else []), (dest, sources, True, [])
        extra = []
        if unknown:
            # A parameter the guard does not know: every word that is not a parameter name, bound values
            # included, may be a source or the destination.
            for arg in args:
                pname, bound = split_ps_param(arg)
                extra += [bound] if bound else ([] if pname.startswith("-") and len(pname) > 1 else [arg])
        # The readings disagree on which word is the destination, or cannot tell: fail closed. Every operand
        # is judged as written (and, for a copy, read), and every pair is judged as a transfer.
        words = [w for w in dict.fromkeys([dest] + sources + [alt] + alt_sources + extra) if w]
        if not words:
            return [], None
        return words, (words[-1], words[:-1], False, words)
    return [], None


GIT_GLOBAL_WITH_VALUE = {"-C", "--git-dir", "--work-tree", "--namespace"}


# git subcommands that print file contents; `log` only with a patch option.
GIT_CONTENT = {"diff", "show", "blame", "annotate", "cat-file", "grep", "log", "whatchanged"}


GIT_PATCH = re.compile(r"^(-p|-u|--patch|--patch-with-stat|--patch-with-raw|-p\S*)$")


# A directory spelled with a variable, substitution, glob, `~user` or `%VAR%` is unknown even when absolute.
GIT_UNKNOWN_DIR = re.compile(UNKNOWN_CWD.pattern + r"|%[^%]+%")


DRIVE = re.compile(r"^[A-Za-z]:[/\\]")


def git_reads(args, cwd, root=None):
    """(file paths read, object paths read, refusal) for a git command line after `git`.

    `git diff --no-index` diffs arbitrary files, so it is refused outright. For commands that print
    contents, operands after `--` and bare operands naming an existing file are reads; a `<rev>:<path>`
    operand names a file in git's object store, judged by its path.
    """
    i, work_tree = 0, None
    while i < len(args) and args[i].startswith("-"):
        option, equals, inline = args[i].partition("=")
        takes_value = args[i] in GIT_GLOBAL_WITH_VALUE
        value = inline if equals else (args[i + 1] if takes_value and i + 1 < len(args) else None)
        if option == "-C":
            cwd = git_directory(cwd, value)
        elif option == "--work-tree":
            work_tree = (value,)
        i += 2 if takes_value and not equals else 1
    if work_tree:
        cwd = git_directory(cwd, work_tree[0])
    if i >= len(args) or args[i] not in GIT_CONTENT:
        return [], [], None
    sub, rest = args[i], args[i + 1 :]
    if sub == "diff" and "--no-index" in rest:
        return [], [], "git diff --no-index reads files outside git's checks; use git diff on tracked paths"
    if sub in ("log", "whatchanged") and not any(GIT_PATCH.match(a) for a in rest):
        return [], [], None
    files, objects, after_dashes = [], [], False
    for arg in rest:
        if arg == "--" and not after_dashes:
            after_dashes = True
            continue
        if arg.startswith("-") and not after_dashes:
            continue
        if not after_dashes and ":" in arg and not DRIVE.match(arg):
            objects.append(arg.rsplit(":", 1)[1])
            continue
        path = resolve_word(cwd, arg)
        if (path is None or GLOB_CHARS.search(arg)) and unresolved_secret(arg, cwd, root):
            return [], [], f"git operand {arg} may be a secret and its folder cannot be determined"
        if path and (after_dashes or os.path.isfile(path)):
            files.append(path)
    return files, objects, None


def git_directory(cwd, value):
    """The directory a git `-C <dir>` / `--work-tree` option selects from cwd, or None when unknown."""
    if value is None or GIT_UNKNOWN_DIR.search(value):
        return None
    if os.path.isabs(value):
        return value
    return None if cwd is None else os.path.join(cwd, value)


def secret_operand(arg):
    """True when an operand's path or basename matches a protected secret pattern."""
    path = arg.replace("\\", "/")
    return is_secret_path(path) or is_secret_path(path.rsplit("/", 1)[-1])


def unresolved_secret(word, cwd=None, root=None):
    """True when an operand the guard cannot resolve to one file could name a protected secret.

    Its spelling may name one (secret_operand). A glob (braces expanded) is refused when a trailing run of
    its parts could match a secret sample (guard_files.SECRET_SAMPLES: `.en*`, `*.pe?`, `.gi?/config`).
    In a known folder its matches on disk are judged like reads (`secre*/db.txt`, dot files included);
    in an unknown one (`$DIR`, `~`, after `popd`) a folder part that could match a secret folder is refused.
    """
    if secret_operand(word):
        return True
    if not GLOB_CHARS.search(word):
        return False
    try:
        patterns = expand_braces(word.replace("\\", "/"))
    except BraceLimit:
        return True  # too many alternatives to check
    for pattern in patterns:
        parts = ["**" if UNKNOWN_PART.search(p) else p for p in pattern.split("/") if p]
        tails = ("/".join(parts[-k:]) for k in range(1, len(parts) + 1))
        if any(glob_regex(tail).fullmatch(sample) for tail in tails for sample in SECRET_SAMPLES):
            return True
        base = pattern if os.path.isabs(pattern) else os.path.join(glob.escape(cwd), pattern) if cwd else None
        if base is None or UNKNOWN_PART.search(pattern):
            if any(glob_regex(part).fullmatch(folder) for part in parts[:-1] for folder in SECRET_FOLDERS):
                return True
        elif any(secret_view(m, root) if root else secret_operand(m) for m in expand_glob(base)):
            return True
    return False


def expand_glob(pattern):
    """The existing paths a shell glob matches, dot files included (PowerShell lists them)."""
    try:
        return glob.glob(pattern, include_hidden=True)
    except TypeError:  # Python 3.10: `*` skips dot files, so also try each `*` part spelled `.*`
        return glob.glob(pattern) + glob.glob(re.sub(r"(^|[/\\])\*", r"\1.*", pattern))


def unresolved_refusal(word, cwd, root):
    """The refusal for an operand that may name a secret but cannot be resolved to one file, else None."""
    if unresolved_secret(word, cwd, root):
        return f"{word} may match a protected secret file and cannot be resolved; name the file explicitly"
    return None


RUNNERS = (".claude/adlc.py", ".ainative/run.py")  # the Claude plugin's runner and the Cursor kit's


def find_runner(args, cwd, root):
    """(index, is run.py) of the argument naming a kit runner, else None.

    A runner is named by its spelling in any letter case (`adlc.py`, `run.py`, as Windows file systems
    ignore case) or by where the argument resolves (a link named `x.py` to .ainative/run.py).
    """
    real = {os.path.normcase(os.path.realpath(os.path.join(root, r))): r for r in RUNNERS} if root else {}
    for i, arg in enumerate(args):
        path = resolve_word(cwd, arg)
        target = real.get(os.path.normcase(os.path.realpath(path))) if path else None
        spelled = target or arg.replace("\\", "/").lower()
        if spelled.endswith(("adlc.py", "run.py")):
            return i, spelled.endswith("run.py")
    return None


def runner_refusal(name, args, cwd, root):
    """Why a runner call is refused: an argument (or `--opt=value`) names a secret, as spelled or through
    a link. run.py's `show <path>` reads a path in the runner's own folder (.ainative/), so for run.py each
    argument is also judged as a path there.
    """
    found = find_runner(args, cwd, root) if name in PYTHONS else None
    if found is None:
        return None
    index, is_run_py = found
    script = resolve_word(cwd, args[index])
    folder = os.path.dirname(os.path.realpath(script)) if is_run_py and script else None
    for i, arg in enumerate(args):
        if i == index:
            continue
        value = arg.split("=", 1)[1] if arg.startswith("-") and "=" in arg else arg
        words = [value] + ([os.path.join(folder, value)] if folder and value else [])
        for word in words:
            path = resolve_word(cwd, word)
            if unresolved_secret(word, cwd, root) or (path and root and secret_view(path, root)):
                return f"runner argument {value} names a protected secret file"
    return None


def plan(cmd, root):
    """What the command writes and reads: (writes, transfers, pipelines, reads, refusals).

    writes: (resolved path or None, spelled) for every file written, removed or moved away;
    transfers: (source path or None, spelled source, effective destination path) for cp/mv;
    pipelines: (input file paths, written paths) per `|`-joined pipeline, for `cat src > dest`;
    reads: resolved paths of reader operands, `<` inputs, copy sources and git path operands (unknown
    folders left out); refusals: reasons found while parsing (a git object path naming a secret, a glob or
    unresolvable operand that could name one, a runner argument naming one, ...).

    The command is judged in every reading, and the results are joined: as written; with bash's comments
    removed (strip_comments: a quote in `# it's` is not a quote); with PowerShell's `<# ... #>` removed
    (strip_block_comments); each of those with bash's line continuations
    joined (`.clau\\<newline>de`, join_continuations); and each with a backslash also read as bash's escape
    (`.clau\\de` is `.claude`) beside the Windows separator (`.claude\\settings.json`); and, when the command
    holds a backslash, as bash lexes it in one pass (posix_tokenize: `echo \\'` is a literal quote, not the
    start of a quoted string that hides the next line), as written and without `<# ... #>`. A reading that
    cannot be tokenized adds unparsed_reason's refusal; ValueError only when none can be.
    """
    texts = list(dict.fromkeys([cmd, strip_comments(cmd), strip_block_comments(cmd)]))
    texts = list(dict.fromkeys(texts + [join_continuations(t) for t in texts if "\\" in t]))
    readings, failed = [], False
    for text in texts:
        try:
            tokens = tokenize(text)
        except ValueError:
            failed = True
            continue
        readings.append(tokens)
        if "\\" in text:
            readings.append([(k, posix_word(v) if k == "word" else v) for k, v in tokens])
    for text in dict.fromkeys([cmd, strip_block_comments(cmd)]) if "\\" in cmd else ():
        try:
            readings.append(posix_tokenize(text))
        except ValueError:
            failed = True
    if not readings:
        raise ValueError("cannot tokenize the command")
    results = [plan_tokens(reading, root, cmd) for reading in readings]
    planned = tuple([item for result in results for item in result[k]] for k in range(5))
    reason = unparsed_reason(cmd) if failed else None
    return (*planned[:4], planned[4] + ([reason] if reason else []))


def posix_word(word):
    """word with bash's backslash escapes removed, still QuotedBraces when it was."""
    plain = unescape(word)
    return QuotedBraces(plain) if isinstance(word, QuotedBraces) else plain


def plan_tokens(tokens, root, cmd):
    """plan() for one reading of cmd's tokens."""
    cwd, writes, transfers, pipelines, reads, refusals = root, [], [], {}, [], []
    for argv, redirects, input_words, pipeline in segments(tokens):
        name, args = command_name(argv)
        try:
            args, redirects = brace_expanded(args), brace_expanded(redirects)
        except BraceLimit:
            refusals.append(BRACE_LIMIT_REASON)
            continue
        if name in CD_COMMANDS:
            cwd = next_cwd(cwd, args)
            continue
        if name in ("popd", "pop-location"):
            cwd = None
            continue
        if name in COPIES or name in MOVES or name in LINKERS:
            refusal = transfer_hook_refusal(name, args, cwd, root, cmd)
            refusals += [refusal] if refusal else []
        files, transfer = written_files(name, args)
        if transfer and adds_to_folder(name, args, cwd, transfer):
            files = files[1:]  # the destination folder: each file is judged where it lands (below)
        written = [(resolve_word(cwd, w), w) for w in redirects + files]
        found = len(refusals)
        for word in redirects + files:
            hit = expanded_hook_hit(cwd, word, root)
            refusals += [HOOK_CONFIG_REASON.format(path=hit)] if hit else []
        # The scans above name the link they find; this covers every link they cannot reach or list.
        named = len(refusals) > found
        fed = pipeline in pipelines
        refusal = None if named else inexact_write_refusal(name, args, cwd, redirects + files, root, fed)
        refusals += [refusal] if refusal else []
        writes += written
        if transfer:
            words = transfer[3]
            readings = (
                [(transfer[0], transfer[1])]
                if transfer[2]
                else [(d, [w for w in words if w != d]) for d in words]
            )
            for dest_word, sources in readings:
                dest = resolve_word(cwd, dest_word)
                for spelled in sources:
                    src = resolve_word(cwd, spelled)
                    into = bool(dest and src and os.path.isdir(dest)) and not no_target_directory(name, args)
                    effective = os.path.join(dest, os.path.basename(os.path.normpath(src))) if into else dest
                    if into:
                        writes.append((effective, spelled))
                    transfers.append((src, spelled, effective))
        read_words = input_words + (positionals(args) if name in READERS_BY_NAME else [])
        read_words += (transfer[1] if transfer[2] else transfer[3]) if transfer and name in COPIES else []
        for word in read_words:
            path = resolve_word(cwd, word)
            reads += [path] if path else []
            refusal = unresolved_refusal(word, cwd, root) if path is None or GLOB_CHARS.search(word) else None
            refusals += [refusal] if refusal else []
        refusal = runner_refusal(name, args, cwd, root)
        refusals += [refusal] if refusal else []
        if name == "git":
            git_files, objects, refusal = git_reads(args, cwd, root)
            reads += git_files
            refusals += [refusal] if refusal else []
            refusals += [
                f"git object {o} is a protected secret/system path" for o in objects if secret_object(o)
            ]
        inputs, outputs = pipelines.setdefault(pipeline, ([], []))
        inputs += [resolve_word(cwd, w) for w in positionals(args) + input_words]
        outputs += [path for path, _ in written if path]
    return writes, transfers, list(pipelines.values()), reads, refusals


def secret_object(path):
    """True when a repo-relative object path (`HEAD:<path>`) names a protected secret/system file."""
    path = path.replace("\\", "/")
    while path.startswith("./"):
        path = path[2:]
    return is_secret_path(path)


def walk_block(folder, root):
    """Why a folder may not be removed or moved: it holds an approved or unjudgeable spec/design, it is too
    large to search (WALK_LIMIT entries) or part of it cannot be read; None when it is safe. Links to other
    folders inside it are not followed (removing or moving a link leaves its target in place)."""
    seen, errors = 0, []
    for here, dirs, files in os.walk(folder, onerror=errors.append):
        dirs[:] = [d for d in dirs if not _is_link(os.path.join(here, d))]
        seen += len(dirs) + len(files)
        if seen > WALK_LIMIT:
            return f"{rel(folder, root)} has too many files to check for approved specs"
        for name in files:
            if name.lower() in UNRESOLVED_NAMES:
                reason = approval_block(os.path.join(here, name), root)
                if reason:
                    return reason
    if errors:
        return f"{rel(folder, root)} cannot be fully read; approval status is unknown"
    return None


def _is_link(path):
    return os.path.islink(path) or is_junction(path)


def transfer_block(src, spelled, effective, root):
    """Why copying or moving src to effective would approve a spec/design, or None."""
    if not effective:
        return None
    if src is None:
        return (
            f"cannot resolve source {spelled} of a copy onto {rel(effective, root)}"
            if gated_view(effective, root)
            else None
        )
    if os.path.isdir(src):
        return copied_folder_block(src, effective, root)
    if gated_view(effective, root):
        state = content_block(src)
        if state:
            return f"copying {spelled} ({state} front matter) onto {rel(effective, root)} would approve it"
    return None


def copied_folder_block(src, effective, root):
    """Why copying the folder src to effective would create an approved spec/design, or None."""
    seen = 0
    for here, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if not _is_link(os.path.join(here, d))]
        seen += len(dirs) + len(files)
        if seen > WALK_LIMIT:
            return f"{rel(src, root)} has too many files to check for approved specs"
        for name in files:
            source = os.path.join(here, name)
            target = os.path.join(effective, os.path.relpath(source, src))
            if is_gated(rel(target, root)) and content_block(source):
                return f"copying {rel(source, root)} to {rel(target, root)} would approve it"
    return None


def unparsed_reason(cmd):
    """Why a command that cannot be tokenized (in some reading) may not run: it names a spec or design, a
    folder holding hook configuration, or writes the settings through render_settings. None otherwise."""
    if re.search(r"(spec|design)\.md", marker_text(cmd), re.IGNORECASE):
        return "cannot parse the command to check whether it writes a spec or design"
    if re.search(HOOK_MARKER, marker_text(cmd), re.IGNORECASE):
        return "cannot parse the command to check whether it writes hook configuration"
    return render_write_reason(cmd)


def spec_write_reason(cmd, root):
    """Why a shell command may not write where it writes, or None if it is fine.

    Shell writes bypass guard_files.py, so each resolved write target is judged like an edit: an approved
    (or unjudgeable) spec/design, directly or through a link, is refused; a removed or moved folder is
    searched for one; a copy or move whose source is approved may not land on a spec/design, nor may a
    pipeline that reads an approved file and writes a spec/design; writing a spec/design while the command
    mentions `approved` is refused; and a spec.md/design.md in an unknown folder is refused because it
    cannot be resolved. Drafts may still be created and changed by shell (cp template).
    """
    try:
        writes, transfers, pipelines, reads, refusals = plan(cmd, root)
    except ValueError:
        return unparsed_reason(cmd)
    if refusals:
        return refusals[0]
    for path in reads:
        view = secret_view(path, root)
        if view:
            return f"reading {described(path, root, view)}: a protected secret/system path"
    reason = hook_config_reason(cmd, writes, transfers, root)
    if reason:
        return reason
    mentions_approved = re.search(r"\bapproved\b", cmd, re.IGNORECASE)
    for path, spelled in writes:
        if path is None:
            base = spelled.replace("\\", "/").rsplit("/", 1)[-1].lower()
            if base in UNRESOLVED_NAMES:
                return f"cannot resolve target directory of {spelled}; run the write from a known folder"
            continue
        if mentions_approved and gated_view(path, root):
            return "agents may not set status: approved; a human approves gates"
        reason = approval_block(path, root) or (walk_block(path, root) if os.path.isdir(path) else None)
        if reason:
            return reason
    for transfer in transfers:
        reason = transfer_block(*transfer, root)
        if reason:
            return reason
    for inputs, outputs in pipelines:
        for out in (o for o in outputs if gated_view(o, root)):
            for source in (i for i in inputs if i and os.path.normcase(i) != os.path.normcase(out)):
                state = content_block(source)
                if state:
                    origin = f"{rel(source, root)} ({state} front matter)"
                    return f"writing {rel(out, root)} from {origin} would approve it"
    return None


def git_config_override(cmd):
    """True when a git command sets config before its subcommand (`git -c core.sshCommand=... fetch`, `-cX`,
    `--config-env`): the read-only git commands are allowed by prefix, so this must be refused.
    Case-sensitive: `-C <dir>` is harmless."""
    return any(o.startswith(("-c", "--config-env")) for options, _ in git_runs(cmd) for o in options)


# --- HTTP DELETE through a cloud CLI's raw API command ----------------------------------------------------
# `az rest --method delete`, `az devops invoke --http-method DELETE` and `gh api -X DELETE` delete resources
# like `az group delete` does, but the verb is an option value, which CLOUD_DELETE deliberately skips so that
# titles such as `--title "remove old flag"` stay allowed. Here only the method options count: the value
# DELETE, or a value the guard cannot know before the command runs (`$M`, a backtick, `%M%`, `@file`), is
# refused. az/gh is found the way git is (git_runs): in any word position (`timeout 5 az`, `xargs gh`,
# `$(gh ...)`), with backslash escapes read, any folder, and a Windows launcher extension (`az.cmd`).
# Short-option clusters (`-iX DELETE`) and argparse abbreviations (`--meth`) count as the method option. A raw
# API command whose options may come from the shell (`gh api $OPT DELETE x`) is refused, since its method is
# unknown. An alias definition is judged by the words it defines, and refused outright when it names a raw
# API command, reads from stdin or a file, has a placeholder (`$1`), or is a shell alias. A raw API command
# with an unquoted expansion (`gh api repos/o/$R`) is refused because the shell may split it into options;
# quote it (`"repos/o/$R"`). An expansion in az's command path (`az devops $SUB`) is refused too.
# This is a best-effort L1 check: a shell-text guard cannot know what a variable holds when the command runs,
# so it refuses what it cannot read. The gates that must hold are L3/L4 (CI and host protection).
# curl is left alone: `curl -X DELETE http://localhost/...` is how a local app is tested.
HTTP_CLIS = {"az", "gh"}


METHOD_LONG = {"--method", "--http-method"}


METHOD_SHORT = {"-m", "-X"}  # case-sensitive: az uses -m, gh uses -X


LAUNCHER_EXT = re.compile(r"\.(exe|cmd|bat|com|ps1)$", re.IGNORECASE)


UNKNOWN_METHOD = re.compile(r"[$`*?\[{]|%[^%]+%|^@")


HTTP_SCAN_DEPTH = 3


# A short-option cluster with the method letter (`-iX DELETE`, `-iXDELETE`), as pflag and argparse read it.
METHOD_CLUSTER = re.compile(r"^-(?!-)[A-Za-z]*?[Xm](.*)$")


# A word the shell replaces before az/gh sees it, so its options cannot be known: a variable, a command
# substitution, a PowerShell splat, a cmd variable, or brace or glob characters in an option name.
OPAQUE_WORD = re.compile(r"^[$`@{\[]|^%[^%]+%")


OPAQUE_OPTION = re.compile(r"[$`{}\[\]*?%]")


# Any expansion inside a word, quoted or not (`re$X`, `"de${X}ops"`), and one that makes several words
# even inside double quotes (`"$@"`, `"${ARGS[@]}"`, `"${A[@]:0}"`, `"${!GH_@}"`).
EXPANSION = re.compile(r"[$`]|%[^%]+%")


SPLAT = re.compile(r"\$\{?[@*]|\$\{[^}]*\[[@*]\]|\$\{!")


# The raw API commands, and the options of theirs that take a value: an opaque word right after one of these
# is that option's value (`--url $URL`, `--body @body.json`); anywhere else it may carry options.
RAW_API_WORDS = {"api", "rest", "invoke"}


# az's global options that take a value; az accepts them between command words too.
AZ_GLOBAL_VALUE_OPTIONS = {"--subscription", "--output", "-o", "--query"}


# Flags of the raw API commands and of az's global options that take no value: the word after one is read.
BOOLEAN_OPTIONS = {
    *("-i", "--include", "--paginate", "--silent", "--verbose", "--slurp", "--debug", "--only-show-errors"),
    *("--skip-authorization-header", "--yes", "-y", "--no-wait", "-h", "--help"),
    "--draft",  # gh pr create, az repos pr create: written first, so a title after it stays data (T-03)
}


VALUE_OPTIONS = {
    # gh api
    *("-X", "--method", "-f", "--raw-field", "-F", "--field", "-H", "--header", "-q", "--jq", "-t"),
    *("--template", "--input", "--hostname", "--cache", "-p", "--preview"),
    # az rest, az devops invoke, and az's global options
    *("-m", "--url", "-u", "--uri", "--body", "-b", "--headers", "--uri-parameters", "--url-parameters"),
    *("--resource", "--output-file", "--area", "--route-parameters", "--query-parameters", "--api-version"),
    *("--http-method", "--in-file", "--out-file", "--org", "--organization", "--media-type", "--encoding"),
    *("--accept-media-type", "--subscription", "--output", "-o", "--query"),
}


def cli_name(word):
    """The HTTP-capable CLI a word names (`az`, `gh`), or None: any folder, a launcher extension,
    backslashes read both as folder separators and as escapes, after the last `$(`, backtick or `<(`, and
    without a leading `(`/`{` or quotes (as is_git reads git)."""
    word = re.split(r"\$\(|`|[<>]\(", word)[-1].lstrip("({\"'").rstrip("`)}\"'")
    for form in (word, unescape(word)):
        name = LAUNCHER_EXT.sub("", form.replace("\\", "/").rsplit("/", 1)[-1].lower())
        if name in HTTP_CLIS:
            return name
    return None


def method_refused(args):
    """True when an argument list sets an HTTP method option to DELETE or to a value that cannot be known
    statically (`--method DELETE`, `--method=delete`, `--meth delete`, `-m delete`, `-XDELETE`, `-iX DELETE`,
    `--method $M`). The words are read left to right as pflag and argparse read them: an option that takes a
    value consumes the next word (takes_value), so a value such as `--title "--method=delete"` is data, never
    an option, and `-H --method -X DELETE` still finds `-X`. In a raw API command (raw_api_command) every
    option is known, so only a known value option consumes a word there (strict)."""
    strict = raw_api_command(args)
    i = 0
    while i < len(args):
        arg = unescape(args[i])
        option, equals, inline = arg.partition("=")
        following = args[i + 1] if i + 1 < len(args) else ""
        cluster = METHOD_CLUSTER.match(arg)
        if is_method_long(option):
            value, used = (inline, 1) if equals else (following, 2)
        elif arg in METHOD_SHORT:
            value, used = following, 2
        elif cluster:
            inline = cluster.group(1).removeprefix("=")
            value, used = (inline, 1) if inline else (following, 2)
        else:
            i += 2 if takes_value(arg, strict) else 1
            continue
        if UNKNOWN_METHOD.search(value):
            return True
        if unescape(value).strip().strip("\"'").lower() == "delete":
            return True
        i += used
    return False


def raw_api_command(args):
    """True when args (the words after az or gh, or an alias definition) may run a raw API command (`gh api`,
    `az rest`, `az devops invoke`), judged by the command path, not by any word: a title or label equal to
    `api` comes after an option and is not a command word (`gh pr create --title api`). Leading options are
    skipped as takes_value reads them in a raw API command (`az --subscription s1 rest`); the path runs up to
    the next option. It fails closed: any path word that is api, rest or invoke counts, so a misread leading
    option (`az --subscrip s1 rest`, `az --bogus s1 rest`) still leaves `rest` in the path, and `rest` right
    after a leading option that is not an exact value option counts as the command (`az --out rest`)."""
    path, i = [], 0
    while i < len(args):
        word = unescape(args[i]).lower()
        if word.startswith("-"):
            if path:
                # az takes global options between command words (`az devops --debug invoke`): a flag or a
                # global value option, spelled as argparse takes it, is skipped; any other option (`--title`)
                # ends the path.
                if word in BOOLEAN_OPTIONS or (
                    word.startswith("--") and any(f.startswith(word) for f in BOOLEAN_OPTIONS)
                ):
                    i += 1
                    continue
                global_value = az_global_value(word)
                if global_value:
                    i += global_value
                    continue
                break
            following = unescape(args[i + 1]).lower() if i + 1 < len(args) else ""
            if following in RAW_API_WORDS and word not in VALUE_OPTIONS:
                return True  # an abbreviation may swallow `rest` as its value (`--out rest`): fail closed
            i += 2 if takes_value(unescape(args[i]), strict=True) else 1
            continue
        path.append(word)
        i += 1
    return bool(RAW_API_WORDS & set(path))


def az_global_value(word):
    """Words an az global value option takes up, as argparse reads it: 2 for `--subscription s1` or an
    abbreviation (`--subscr s1`), 1 with the value attached (`--subscription=s1`, `-ojson`, `-o=json`); 0 when
    word is not one (AZ_GLOBAL_VALUE_OPTIONS)."""
    name, equals, _ = word.partition("=")
    if name.startswith("--"):
        known = len(name) > 2 and any(
            g.startswith(name) for g in AZ_GLOBAL_VALUE_OPTIONS if g.startswith("--")
        )
        return (1 if equals else 2) if known else 0
    short = [g for g in AZ_GLOBAL_VALUE_OPTIONS if not g.startswith("--") and word.startswith(g)]
    if short:
        return 1 if len(word) > len(short[0]) else 2
    return 0


def takes_value(arg, strict=False):
    """True when an option word consumes the next word as its value. A known flag (BOOLEAN_OPTIONS), or a long
    prefix of one that argparse would expand (`--deb` for `--debug`), never does. strict (a raw API command,
    whose options are all known): only a value option (VALUE_OPTIONS) or an argparse prefix of one that is not
    also a prefix of a flag; an unknown option consumes nothing. Otherwise: any other long or two-letter short
    option, so a title stays data. A cluster (`-iq`) is read as self-contained, so the next word is
    still checked; reading too much as options can only refuse more."""
    if not arg.startswith("-") or arg in {"-", "--"} or "=" in arg or arg in BOOLEAN_OPTIONS:
        return False
    if arg.startswith("--") and any(flag.startswith(arg) for flag in BOOLEAN_OPTIONS):
        return False
    if strict:
        return arg in VALUE_OPTIONS or (
            arg.startswith("--") and any(v.startswith(arg) for v in VALUE_OPTIONS if v.startswith("--"))
        )
    return arg.startswith("--") or len(arg) == 2


def is_method_long(option):
    """True when a long option names the method: `--method`, `--http-method`, or a prefix of one that argparse
    would accept as an abbreviation (`--meth`)."""
    return len(option) > 2 and option.startswith("--") and any(m.startswith(option) for m in METHOD_LONG)


def opaque_options(cli, args, expanded):
    """True when a run of az/gh may get a command or options the guard cannot read before it runs:
    - the command path holds an expansion anywhere in a word, quoted or not, or an opaque option before it:
      for az every command word up to the first option after one (`az $CMD`, `az re$X`, `az "de${X}ops"`,
      `az --debug $X`), for gh its one command word (`gh $SUB`, `gh --verbose $SUB`), so `gh pr view $PR`
      stays allowed; a known option's value is skipped (`az --subscription $S rest`);
    - a raw API command (`gh api`, `az rest`, `az devops invoke`) has a word with an unquoted expansion, which
      the shell may split into options (`gh api repos/o/$R`, `--url $URL`), an expansion that makes several
      words even when quoted (`"$@"`, `"${ARGS[@]}"`), or an opaque word that is not a known option's value
      (`gh api "$OPT" DELETE x`, `gh api $ENDPOINT`, `gh api -$F`).
    expanded holds tokenize's unquoted-expansion flag for each word of args."""
    words = [unescape(a) for a in args]
    after_value = [i > 0 and words[i - 1] in VALUE_OPTIONS for i in range(len(words))]
    named = False
    for i, word in enumerate(words):  # the command path: az's command words, gh's one command word
        if word.startswith("-"):
            if named:
                break
            if OPAQUE_OPTION.search(word.partition("=")[0]):
                return True
            continue
        if after_value[i]:
            continue
        if OPAQUE_WORD.search(word) or EXPANSION.search(word) or expanded[i]:
            return True
        named = True
        if cli == "gh":
            break
    if not raw_api_command(args):  # the same command-path decision as method_refused
        return False
    if any(expanded) or any(SPLAT.search(w) for w in words):
        return True
    for i, raw in enumerate(args):
        arg = unescape(raw)
        if arg.startswith("-") and OPAQUE_OPTION.search(arg.partition("=")[0]):
            return True
        if OPAQUE_WORD.search(arg) and (i == 0 or unescape(args[i - 1]) not in VALUE_OPTIONS):
            return True
    return False


def alias_refused(args):
    """True for an alias definition the guard cannot judge or that reaches a raw API command: `alias import`
    (a file), an expansion read from stdin (`-`), a shell alias (`--shell`/`-s`), a placeholder or expansion
    (`$1`, `$X`, a backtick, `%X%`), or any word that names `api`, `rest` or `invoke`. Quoting and escapes
    cannot hide the name: every word is read unescaped, and as the definition's own words."""
    words = [unescape(a).lower() for a in args]
    if words[:1] != ["alias"]:
        return False
    if "import" in words[1:2] or any(w in {"-", "--shell", "-s"} for w in words):
        return True
    if any(re.search(r"[$`%]", w) for w in words):
        return True  # a placeholder (`$1`) or expansion fills the definition in later: `'a$1 -$2'`
    words += [w.lower() for w in defined_words(args)]
    return any(name in w for w in words[1:] for name in RAW_API_WORDS)


def http_delete(cmd):
    """True when cmd runs az or gh (cli_runs) with a refused HTTP method (method_refused), in an alias it
    defines, or with options the guard cannot read (alias_refused, opaque_options)."""
    return any(
        method_refused(args)
        or method_refused(defined_words(args))
        or alias_refused(args)
        or opaque_options(cli, args, bare)
        for cli, args, bare in cli_runs(cmd)
    )


def cli_runs(cmd, depth=0):
    """Every run of az or gh in cmd as ``(cli, args, bare)``: the words after the CLI name and, for each,
    whether it holds an unquoted expansion. Continuations are joined two ways, quote-aware
    (join_continuations) and by removing every backslash-newline, since a quote the guard misreads (`# it's`
    in a comment, `$'...'`) would change the first: both forms' runs are given."""
    plain = re.sub(r"\\\r?\n", "", cmd)
    yield from scan_cli_runs(join_continuations(cmd), depth)
    yield from scan_cli_runs(plain, depth)


def scan_cli_runs(cmd, depth):
    """The az and gh runs anywhere in cmd (any word position, after any separator), and inside a word that
    holds a whole command line (`bash -c "..."`), HTTP_SCAN_DEPTH deep. A command that cannot be tokenized is
    read as words split at whitespace and `;&|`, as git_runs does, so a quote that is never closed cannot
    hide a run. cmd has its line continuations joined."""
    flags = []
    try:
        tokens = tokenize(cmd, flags)
    except ValueError:
        tokens = [
            ("op" if part[0] in ";&|" else "word", part) for part in re.findall(r"[;&|]+|[^\s;&|]+", cmd)
        ]
        flags = [any(c in UNQUOTED_EXPANSION for c in value) for kind, value in tokens if kind == "word"]
    flags = iter(flags)
    command, expanded = [], []
    for kind, value in tokens + [("op", "\n")]:
        if kind == "word":
            command.append(value)
            expanded.append(next(flags))
            continue
        if value not in SEPARATORS:
            continue
        starts = [k for k, word in enumerate(command) if cli_name(word)]
        stops = [*starts[1:], len(command)] if starts else []
        for at, stop in zip(starts, stops, strict=True):
            raw_args = [a.rstrip(")}`") for a in command[at + 1 : stop]]
            args, bare = join_escaped_spaces(raw_args, expanded[at + 1 : stop])
            yield cli_name(command[at]), args, bare
        if depth < HTTP_SCAN_DEPTH:
            for word in command:
                if re.search(r"\s", word):
                    yield from cli_runs(word, depth + 1)
        command, expanded = [], []


# --- Publishing and merging pull requests (M6 T-03) ------------------------------------------------------
# An agent opens pull requests as drafts; a person marks one ready, completes or merges it. Refused for every
# az and gh run cli_runs finds (and in alias definitions): `gh pr create` without `--draft`, `gh pr ready`
# (`--undo` turns a PR back into a draft and is allowed), `gh pr merge`, `gh repo delete`, `az repos pr
# create` without `--draft` or with a false one, and `az repos pr update` without `--draft true` (an update
# clears the draft flag otherwise, skills/ship), or that completes (`--status completed`) or sets
# auto-complete. Copilot's cloud agent has no permission rules, so
# this is the only gate before the host's branch policies (L4) there. A raw API call (`gh api -X PUT
# .../merge`) is not modelled: branch protection holds.

# Values az reads as false for a boolean or three-state option.
FALSE_WORDS = {"false", "no", "n", "0", "off", "f"}


def command_path(args, length):
    """The first length command words of args (lower case), as az and gh read them: options before the path
    are skipped (a value option with its value), and az's global options between command words too; any
    other option after the first word ends the path."""
    path, i = [], 0
    while i < len(args) and len(path) < length:
        word = unescape(args[i]).lower()
        if not word.startswith("-"):
            path.append(word)
            i += 1
        elif az_global_value(word):
            i += az_global_value(word)
        elif word in BOOLEAN_OPTIONS:
            i += 1
        elif not path:
            i += 2 if takes_value(word) else 1
        else:
            break
    return path


def option_values(args, name, short=None):
    """The values given to the long option name (or its short form) in args, one per use, in order: the
    attached value (`--draft=false`), else the next word unless it is an option, else None (a bare flag).
    A long option matches as argparse abbreviates it (`--stat` for `--status`), so a misspelling the CLI
    would still accept is found."""
    values = []
    for i, raw in enumerate(args):
        option, equals, inline = unescape(raw).partition("=")
        if option == short or (len(option) > 3 and name.startswith(option) and option.startswith("--")):
            following = unescape(args[i + 1]) if i + 1 < len(args) else ""
            if equals:
                values.append(inline)
            else:
                values.append(None if not following or following.startswith("-") else following)
    return values


def is_false(value):
    """True when an option value is false as az reads it, or cannot be known before the command runs."""
    if value is None:
        return False
    return bool(EXPANSION.search(value)) or value.strip("\"'").lower() in FALSE_WORDS


# gh options that take a value: the global ones, and those of `gh pr create` (pflag gives a value option the
# next word even when it starts with `-`, so `--title --draft` is a title, not the flag).
GH_GLOBAL_VALUE = {"-R", "--repo", "--hostname"}
GH_CREATE_VALUE = {
    *GH_GLOBAL_VALUE,
    *("-t", "--title", "-b", "--body", "-F", "--body-file", "-B", "--base", "-H", "--head", "-l", "--label"),
    *("-a", "--assignee", "-r", "--reviewer", "-m", "--milestone", "-p", "--project", "-T", "--template"),
    "--recover",
}


def gh_paths(args):
    """Every two-word command path gh may read from args (lower-case tuples). pflag takes options between
    command words (`gh pr -R o/r merge`): a known value option's value is skipped, an option with its value
    attached (`--x=y`) or `--help` is skipped alone, and any other option is read both ways, with and without
    a value, so a misread option can only add paths (fail closed). Each (position, path) state is visited
    once."""
    words = [unescape(a) for a in args]
    paths, seen, todo = set(), set(), [(0, ())]
    while todo:
        i, path = todo.pop()
        if (i, path) in seen:
            continue
        seen.add((i, path))
        if len(path) == 2 or i >= len(words):
            paths.add(path)
            continue
        word = words[i]
        if not word.startswith("-") or word == "-":
            todo.append((i + 1, (*path, word.lower())))
        elif "=" in word or word in ("--", "-h", "--help"):
            todo.append((i + 1, path))
        elif word in GH_GLOBAL_VALUE:
            todo.append((i + 2, path))
        else:
            todo += [(i + 1, path), (i + 2, path)]
    return paths


def opaque_word(word):
    """True when the shell fills a command word in before the CLI sees it (`$X`, a backtick, `%X%`, a glob or
    brace), so which subcommand runs cannot be known."""
    return bool(EXPANSION.search(word) or OPAQUE_WORD.search(word) or OPAQUE_OPTION.search(word))


def gh_flag_set(args, names, value_options=GH_CREATE_VALUE, short_flags="dfwh"):
    """True when a boolean flag (one of names, long or short) is set in gh args, read as pflag reads them:
    left to right, a value option takes the next word whatever it holds, and the last use wins. An attached
    value (`--draft=false`, `-d=0`, `--undo=$X`) that is false or cannot be known (is_false) unsets it.
    A short cluster (`-fd`, `-ft x`, `-fd=false`) is read letter by letter: a value option takes the rest of
    the cluster, or the next word when it ends the cluster; a flag letter followed by `=` takes the rest as
    its value. A letter that is neither a value option nor one of short_flags (the command's short flags)
    is an error to gh: it is read as not setting the flag (fail closed)."""
    short_values = {o[1] for o in value_options if len(o) == 2}
    short_names = {n[1] for n in names if not n.startswith("--")}
    words = [unescape(a) for a in args]
    found, i = False, 0
    while i < len(words):
        word = words[i]
        i += 1
        if word in ("-", "--") or not word.startswith("-"):
            continue
        if word.startswith("--"):
            option, equals, inline = word.partition("=")
            if option in value_options and not equals:
                i += 1
            elif option in names:
                found = not (equals and is_false(inline))
            continue
        for k, letter in enumerate(word[1:], start=1):
            rest = word[k + 1 :]
            if letter in short_values:
                i += 0 if rest else 1  # the rest of the cluster, or the next word, is its value
                break
            if letter not in short_flags and letter not in short_names:
                return False
            if rest.startswith("="):
                if letter in short_names:
                    found = not is_false(rest[1:])
                break
            if letter in short_names:
                found = True
    return found


# Why a PR command whose options the shell may still add to is refused (pr_args_reason).
SHELL_FILLED = (
    "an argument the shell fills in (an unquoted variable, a splat, or a variable that is not an option's "
    "value), which may become an option such as `--draft=false` after the guard has read the command: give "
    'it as a gh option\'s value (--body "$BODY") or write the values out (az takes no variables here)'
)


CMD_VARIABLE = re.compile(r"%[^%\s]+%")
# Expansions that make several words even inside quotes, beyond SPLAT: zsh parameter flags (`${(s: :)X}`,
# `${=X}`), and a PowerShell splat of a variable (`@opts`), which stays one splat in an option's value too
# (`--body @opts`), while `@file.md` is az's read-a-file value.
MANY_WORDS = re.compile(r"\$\{[(=^~]|^@[A-Za-z_]\w*$")
# A PowerShell array: a comma before an element that is not plain literal text (`'x','--draft=false'`,
# `'x',$o`, `'x',[string]$o`, `'x',{...}`), or `@(...)`. A list of plain words (`bug,docs`) stays allowed.
PS_ARRAY = re.compile(r",\s*[^\sA-Za-z0-9_./:]|@\(")
# Commands that run a CLI with arguments the guard never sees (read from stdin or found files).
ARG_APPENDERS = re.compile(r"\b(xargs|parallel)\b|-exec(dir)?\b[^;|&]*\+")


def filled(text):
    """True when the shell fills text in: a variable, a command substitution or a PowerShell splat."""
    return bool(EXPANSION.search(text) or OPAQUE_WORD.search(text))


def filled_argument(args, value_options=None, run=True):
    """True when an argument the shell fills in may become an option the guard never read (`"$OPT"` or
    `"--$OPT"` holding `--draft=false`). Refused anywhere: a cmd `%X%` (it expands inside quotes, and its
    value may close them), a word that makes several (MANY_WORDS, a PowerShell array PS_ARRAY), and an
    expansion in an option's name (before `=`, or before a short cluster's value letter).
    gh (value_options, pflag's sets): pflag gives a value option the next word whatever it holds, so an
    expansion there (`--body "$BODY"`), attached (`--title="$T"`) or in a cluster's value (`-t"$T"`) is data.
    az (value_options None): no expansion is data. argparse reads any option-like argument as an option even
    where a value is expected, and on Windows az is a .cmd shim that cmd.exe parses again, so a quote in a
    value can end `--title="$T"` early. A literal `@file` is az's read-a-file value.
    run: args are the words of a command line (cli_runs), so a word that starts with a brace or bracket is
    text (`--query "{id:pullRequestId}"`): args have their quotes removed, and an unquoted brace or bracket is
    already refused through pr_args_reason's `expands` (cli_runs marks it bare). The words of an alias
    definition (run False) keep them refused: az fills an alias's `{{ name }}` placeholders when it runs."""
    words = [unescape(a) for a in args]
    if any(CMD_VARIABLE.search(w) or MANY_WORDS.search(w) or PS_ARRAY.search(w) for w in [*words, *args]):
        return True
    if value_options is None:
        text = ("@", "{", "[") if run else ("@",)
        return any(EXPANSION.search(w) or (OPAQUE_WORD.search(w) and not w.startswith(text)) for w in words)
    short_values = {o[1] for o in value_options if len(o) == 2}
    i = 0
    while i < len(words):
        word = words[i]
        i += 1
        if not word.startswith("-") or word in ("-", "--"):
            if filled(word):
                return True  # standing on its own
            continue
        name, equals, _ = word.partition("=")
        if word.startswith("--"):
            if filled(name):
                return True
            i += 1 if not equals and word in value_options else 0
            continue
        at = next((k for k, c in enumerate(name[1:], 1) if c in short_values), None)
        if filled(name[:at] if at else name):
            return True
        i += 1 if at == len(word) - 1 else 0  # a value letter that ends the cluster takes the next word
    return False


def pr_args_reason(cli, args, expands=False, run=True):
    """Why a run of cli (az or gh) with args publishes, completes or merges a pull request, or None.
    expands: some word of args holds an unquoted expansion or a splat (`$OPTS`, `"$@"`), which the shell turns
    into words the guard never sees, so a create, ready or update that may get options that way is refused:
    a later `--draft=false` would win. run: args are a command line's words, not an alias's definition
    (filled_argument)."""
    if cli == "gh":
        for path in gh_paths(args):
            if (path and opaque_word(path[0])) or (
                path[:1] in (("pr",), ("repo",)) and any(opaque_word(w) for w in path[1:])
            ):
                return "gh with a command the shell fills in, which cannot be read before it runs"
            if path == ("pr", "merge"):
                return "gh pr merge: a person merges pull requests"
            if path == ("pr", "ready") and not gh_flag_set(args, ("--undo",), GH_GLOBAL_VALUE, "h"):
                return "gh pr ready: a person marks a draft pull request ready for review"
            if path == ("repo", "delete"):
                return "gh repo delete deletes a repository"
            if path in (("pr", "create"), ("pr", "new"), ("pr", "ready")) and (
                expands or filled_argument(args, GH_GLOBAL_VALUE if path[1] == "ready" else GH_CREATE_VALUE)
            ):
                return f"gh {' '.join(path)} with {SHELL_FILLED}"
            if path in (("pr", "create"), ("pr", "new")) and not gh_flag_set(args, ("--draft", "-d")):
                return "gh pr create without --draft: open the pull request as a draft"
        return None
    path = command_path(args, 3)
    if (path and opaque_word(path[0])) or (path[:1] == ["repos"] and any(opaque_word(w) for w in path[1:])):
        return "az with a command the shell fills in, which cannot be read before it runs"
    publishes = path in (["repos", "pr", "create"], ["repos", "pr", "update"])
    if publishes and (expands or filled_argument(args, run=run)):
        return f"az {' '.join(path)} with {SHELL_FILLED}"
    if path == ["repos", "pr", "create"]:
        drafts = option_values(args, "--draft")
        if not drafts or any(is_false(v) for v in drafts):
            return "az repos pr create without --draft: open the pull request as a draft"
    if path == ["repos", "pr", "update"]:
        drafts = option_values(args, "--draft")
        if not drafts or any(is_false(v) for v in drafts):
            return (
                "az repos pr update without --draft true publishes a draft (the update clears it): pass "
                "--draft true; a person marks a pull request ready"
            )
        if any(
            v is None or EXPANSION.search(v) or v.strip("\"'").lower() == "completed"
            for v in option_values(args, "--status")
        ):
            return "az repos pr update --status completed merges the pull request: a person completes it"
        if any(not is_false(v) or v is None for v in option_values(args, "--auto-complete")):
            return "az repos pr update --auto-complete merges when policies pass: a person completes it"
    return None


def pr_publish_reason(cmd):
    """Why cmd publishes, completes or merges a pull request (pr_args_reason), in any az or gh run or in an
    alias it defines (`gh alias set m 'pr merge'`), or None."""
    for cli, args, bare in cli_runs(cmd):
        defined = defined_words(args)
        expands = bool(any(bare) or any(SPLAT.search(unescape(a)) for a in args) or ARG_APPENDERS.search(cmd))
        reason = pr_args_reason(cli, args, expands) or (defined and pr_args_reason(cli, defined, run=False))
        if reason:
            return reason
    return None


# --- The checks an adapter calls --------------------------------------------------------------------------
NO_PATH = "edit has no file path; cannot check it"


def check_read(call: Call) -> Decision:
    """A Read of a file, or a search (Grep/Glob) of a folder or with a file-name glob."""
    # A search glob aims a bulk search at file names. A glob naming secrets is denied; a search of the root or
    # a folder with no such glob is allowed and relies on the presets' Read(...) deny rules, which Claude Code
    # applies to Grep and Glob too.
    if is_secret_glob(call.glob):
        return denied(f"search glob {call.glob!r} targets protected secret files")
    for path in call.paths:
        full = resolve(path, call.root)
        view = secret_view(full, call.root)
        if view:
            return denied(f"{described(full, call.root, view)} is a protected secret/system path")
    return ALLOW


def check_write(calls: list[Call]) -> Decision:
    """One edit tool call, as one Call per file it edits (a Call without a path carries only text)."""
    # Edit tools always name their file, so a pathless edit is malformed and cannot be checked.
    if not any(call.paths for call in calls):
        return denied(NO_PATH)
    for call in calls:
        if call.paths:
            reason = edit_reason(resolve(call.paths[0], call.root), call)
        else:
            reason = secret_content_reason(call.text())
        if reason:
            return denied(reason)
    return ALLOW


def edit_reason(path, call: Call):
    """Why the edit of one file is refused, or None."""
    root = call.root
    r = rel(path, root)
    view = secret_view(path, root)
    if view:
        return f"{described(path, root, view)} is a protected secret/system path"
    view = hook_config_view(path, root)
    if view:
        return HOOK_CONFIG_REASON.format(path=described(path, root, view))
    view = next((v for v in views(path, root) if is_tool_bin(v)), None)
    if view:
        return TOOL_BIN_REASON.format(path=described(path, root, view))

    gated = gated_view(path, root)
    if gated:
        r = described(path, root, gated)
        reason = approval_block(path, root)
        if reason:
            return reason

    if call.agent_type == "test-writer" and not all(TEST_PATH.search(v) for v in views(path, root)):
        return f"test-writer may only write test files; {r} is not one"

    text = call.text()
    if gated and (APPROVED.search(text) or APPROVED.search(front_matter_of(call.edited_text_fn()))):
        return "agents may not set status: approved; a human approves gates"
    return secret_content_reason(text)


def secret_content_reason(text):
    """Why text looks like it carries a secret, or None."""
    for pattern, name in SECRET_CONTENT:
        if re.search(pattern, text):
            return f"content looks like a {name}; use an environment variable or secret store"
    return None


# PR D: the repo's integration and release branches, from the branch file init writes (one line
# <integration>:<release>, `#` comments skipped). They add to the branches the push rule in RULES names; a
# file cannot take a branch off that list. A missing or malformed file adds nothing.
BRANCH_FILES = (".azuredevops/ainative-branches.txt", ".github/ainative-branches.txt")
FIXED_BRANCHES = {"main", "master", "develop", "ainative_develop"}
# The alphabet init and render_settings accept (kit/init.py BRANCH_NAME): every name they write is read here.
BRANCH_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._/-]*")


def configured_branches(root):
    """The branch names the repo's branch files add to the protected list."""
    names = set()
    for rel_path in BRANCH_FILES if root else ():
        try:
            with open(os.path.join(root, rel_path), encoding="utf-8") as f:
                text = f.read(4096)
        except (OSError, UnicodeDecodeError):
            continue
        lines = [
            line.strip() for line in text.splitlines() if line.strip() and not line.strip().startswith("#")
        ]
        integration, colon, release = lines[0].partition(":") if len(lines) == 1 else ("", "", "")
        for name in (integration.strip(), release.strip()) if colon else ():
            if BRANCH_NAME.fullmatch(name) and not name.startswith("-") and ".." not in name:
                names.add(name)
    return {name for name in names if name.lower() not in FIXED_BRANCHES}


def configured_push_reason(cmd, normalized, root):
    """Why a push names a branch the repo's branch file protects, or None."""
    for name in sorted(configured_branches(root)):
        pattern = (
            r"""\bgit\s+push\b[^|;&]*\s["']?(refs/heads/)?""" + re.escape(name) + r"""["']?(?=[\s|;&]|$)"""
        )
        if re.search(pattern, cmd, re.IGNORECASE) or re.search(pattern, normalized, re.IGNORECASE):
            return (
                f"direct push to a protected branch ({name}, named in the repo's branch file);"
                " open a PR instead"
            )
    return None


def check_shell(call: Call) -> Decision:
    """Apply every rule to one command, as written and without git's global options."""
    cmd = call.command or ""
    normalized = None
    for pattern, reason in RULES:
        if re.search(pattern, cmd, re.IGNORECASE):
            return denied(reason)
        if normalized is None:
            normalized = without_git_globals(cmd)
        if re.search(pattern, normalized, re.IGNORECASE):
            return denied(reason)
    reason = configured_push_reason(cmd, normalized or without_git_globals(cmd), call.root)
    if reason:
        return denied(reason)
    if git_config_override(cmd):
        return denied(
            "git -c / --config-env before the subcommand (overrides config such as core.sshCommand)"
        )
    if http_delete(cmd):
        return denied(
            "HTTP DELETE, or a method that cannot be known before the command runs, through az or gh "
            "(az rest / az devops invoke / gh api / an alias) deletes a resource"
        )
    reason = pr_publish_reason(cmd)
    if reason:
        return denied(reason)
    reason = spec_write_reason(cmd, call.root)
    if reason:
        return denied(reason)
    return ALLOW


def shell_crash_is_protected(command) -> bool:
    """Whether a command whose check crashed mentions a spec or a secret, so the crash must deny."""
    return bool(re.search(PROTECTED_MARKER, marker_text(str(command)), re.IGNORECASE))


def crash_is_protected(paths, root) -> bool:
    """Whether a file call whose check crashed names a secret or gated path, so the crash must deny."""
    for path in paths:
        full = resolve(path, root)
        if any(
            is_secret_path(v) or is_gated(v) or is_hook_config(v) or in_plugin_root(v, root)
            for v in views(full, root)
        ):
            return True
    return False
