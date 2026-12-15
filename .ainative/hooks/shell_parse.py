"""Shell command parsing for the adlc guards: tokens, segments, the working directory a command moves to,
the git runs inside a command line. Syntax only - which commands are refused is policy.py's business.

Pure: no stdin, no stdout, no exit.
"""

import os
import re

SEPARATORS = {";", "&&", "||", "|", "&", "\n"}


REDIRECTS = {">", ">>", "&>", "&>>", ">|", "1>", "1>>", "2>", "2>>", "*>", "*>>"}


# `>&2`, `2>&1`: descriptor duplication, which writes a file only when followed by a name (`>& out.log`).
DUPLICATES = {">&", "1>&", "2>&"}


# Longest first, so `&&` wins over `&` and `>>` over `>`.
OPERATORS = sorted(SEPARATORS | REDIRECTS | DUPLICATES | {"<"}, key=len, reverse=True)


CD_COMMANDS = {"cd", "chdir", "set-location", "sl", "pushd", "push-location"}


UNKNOWN_CWD = re.compile(r"[$`*?\[]|^~|^-$")


# Characters that the shell expands when they are not quoted: variables, command substitution, cmd's `%X%`,
# globs (`*`, `?`, `[...]`, which can match a file named `-XDELETE`) and braces (`x{,' -XDELETE'}`).
UNQUOTED_EXPANSION = "$`%*?[{"


class QuotedBraces(str):
    """A word whose `{` characters were all inside quotes: bash does not brace-expand it."""


def tokenize(cmd, expanded=None):
    """Words and operators of a command line. Quotes group text (their content is kept literally); there are
    no backslash escapes, so Windows paths keep their separators. Raise ValueError on an unclosed quote.
    When expanded is a list, one flag per word is appended to it: True when the word holds an unquoted `$`,
    backtick, `%`, glob or brace character (UNQUOTED_EXPANSION), which the shell may expand into several
    words. A word with `{` only inside quotes is returned as QuotedBraces."""
    tokens, word, i, bare, bare_brace = [], None, 0, False, False

    def end_word():
        nonlocal word, bare, bare_brace
        tokens.append(("word", QuotedBraces(word) if "{" in word and not bare_brace else word))
        if expanded is not None:
            expanded.append(bare)
        word, bare, bare_brace = None, False, False

    while i < len(cmd):
        char = cmd[i]
        if char in " \t\r":
            if word is not None:
                end_word()
            i += 1
            continue
        if char in "'\"":
            close = cmd.find(char, i + 1)
            if close < 0:
                raise ValueError("unclosed quote")
            word = (word or "") + cmd[i + 1 : close]
            i = close + 1
            continue
        op = next((o for o in OPERATORS if cmd.startswith(o, i)), None)
        if op and op[0] in "12*" and word is not None:
            op = None  # `file2>x` is a word followed by `>`, not the `2>` operator
        if op:
            if word is not None:
                end_word()
            tokens.append(("op", op))
            i += len(op)
            continue
        word = (word or "") + char
        bare = bare or char in UNQUOTED_EXPANSION
        bare_brace = bare_brace or char == "{"
        i += 1
    if word is not None:
        end_word()
    return tokens


def segments(tokens):
    """Each simple command as (argv, redirect targets, input files, pipeline number); commands joined by
    `|` share a pipeline number."""
    result, argv, targets, inputs, pending, pipeline = [], [], [], [], None, 0
    for kind, value in tokens + [("op", "\n")]:
        if kind == "op" and value in SEPARATORS:
            if argv or targets or inputs:
                result.append((argv, targets, inputs, pipeline))
            argv, targets, inputs, pending = [], [], [], None
            if value != "|":
                pipeline += 1
        elif kind == "op":
            pending = value
        elif pending in REDIRECTS or (pending in DUPLICATES and not re.fullmatch(r"\d+|-", value)):
            targets.append(value)
            pending = None
        elif pending == "<":
            inputs.append(value)
            pending = None
        elif pending:
            pending = None  # `>&2` descriptor: nothing written
        else:
            argv.append(value)
    return result


def command_name(argv):
    """The command word (lower case, no folder or .exe) and its arguments, skipping sudo/env/assignments."""
    i = 0
    while i < len(argv) and (argv[i] in ("sudo", "env", "command") or re.fullmatch(r"\w+=.*", argv[i])):
        i += 1
    if i == len(argv):
        return "", []
    name = re.sub(r"\.exe$", "", argv[i].replace("\\", "/").rsplit("/", 1)[-1].lower())
    return name, argv[i + 1 :]


def option_value(arg):
    """The value of a PowerShell `-Name:value` argument, else None."""
    match = re.fullmatch(r"-\w+:(.+)", arg)
    return match.group(1) if match else None


def positionals(args):
    """Arguments that are not options (a `-Name:value` contributes its value)."""
    result = []
    for arg in args:
        if arg.startswith("-") and len(arg) > 1:
            value = option_value(arg)
            if value:
                result.append(value)
        else:
            result.append(arg)
    return result


# A Git Bash or Cygwin drive path (`/c/src`, `/cygdrive/c/src`), which Claude Code's shell on Windows uses.
MSYS_DRIVE = re.compile(r"^/(?:cygdrive/)?([A-Za-z])(?:/|$)")


def native_path(word):
    """word with a Git Bash drive path spelled as Windows names it (`/c/src` is `C:/src`), on Windows only."""
    if os.name != "nt" or not word:
        return word
    return MSYS_DRIVE.sub(lambda m: m.group(1).upper() + ":/", word, count=1)


def next_cwd(cwd, args):
    """The working directory after a cd-like command, or None when it cannot be known."""
    target = native_path(next((a for a in positionals(args)), None))
    if cwd is None or target is None or UNKNOWN_CWD.search(target):
        return None
    return target if os.path.isabs(target) else os.path.join(cwd, target)


def resolve_word(cwd, spelled):
    """The path a command word names, or None when its folder cannot be known."""
    spelled = native_path(spelled)
    if os.path.isabs(spelled):
        return spelled
    if cwd is None or UNKNOWN_CWD.search(spelled):
        return None
    return os.path.join(cwd, spelled)


# Git's global options that take their value as the next word (`-C <dir>`); any other option is one word.
GIT_VALUED_GLOBALS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env"}


# How deep a word holding a whole command line (`bash -c "git ..."`) is scanned again.
GIT_SCAN_DEPTH = 3


def unescape(word):
    """word as a POSIX shell reads its backslashes (`\\-c` is `-c`, `g\\it` is `git`)."""
    return re.sub(r"\\(.)", r"\1", word, flags=re.DOTALL)


def is_git(word):
    """True when a word names git: by file name (any folder, `.exe`, any case), with backslashes read both as
    Windows folder separators and as escapes, after the last `$(`, backtick, `<(` or `>(` in the word
    (`x$(git`) and a leading `(` or `{`, and without quotes (the parse-failure fallback keeps them:
    `'git`)."""
    word = re.split(r"\$\(|`|[<>]\(", word)[-1].lstrip("({\"'").rstrip("`)}\"'")
    names = {w.replace("\\", "/").rsplit("/", 1)[-1].lower() for w in (word, unescape(word))}
    return bool(names & {"git", "git.exe"})


def git_runs(cmd, depth=0):
    """Each git command in cmd as (global options, words after them), read as a shell reads them: operators
    split the command line (tokenize), quotes are removed and backslash escapes resolved. A word holding a
    whole command line (`bash -c "git ..."`) is scanned again, GIT_SCAN_DEPTH deep. Linear in the length of
    the command, so no command can slow the hook past its timeout (Claude Code then runs it unchecked)."""
    try:
        tokens = tokenize(cmd)
    except ValueError:
        # The tokenizer does not model everything a shell accepts (an unmatched quote inside a `# comment` is
        # valid), so a parse failure is no proof that nothing runs: fall back to words split at whitespace
        # and `;`, `&`, `|`, as the old text rules read the command.
        tokens = [
            ("op" if part[0] in ";&|" else "word", part) for part in re.findall(r"[;&|]+|[^\s;&|]+", cmd)
        ]
    runs, command = [], []
    for kind, value in tokens + [("op", "\n")]:
        if kind == "word":
            command.append(value)  # every word in order, redirect targets and `<(...)` inputs included
            continue
        if value not in SEPARATORS:
            continue
        # git anywhere, not only as the command word: a runner (`timeout 5 git ...`, `xargs git ...`) or a
        # substitution (`echo $(git ...)`) starts it too. Each run ends at the next git word, so every word
        # is read once and the scan stays linear.
        starts = [k for k, word in enumerate(command) if is_git(word)]
        stops = [*starts[1:], len(command)] if starts else []
        for at, stop in zip(starts, stops, strict=True):
            args, i, options = command[at + 1 : stop], 0, []
            while i < len(args) and unescape(args[i]).startswith("-"):
                options.append(unescape(args[i]))
                i += 1
                if options[-1] in GIT_VALUED_GLOBALS:
                    while i < len(args) - 1 and args[i].endswith("\\"):
                        i += 1  # `-C my\ dir`: an escaped space keeps the value going into the next word
                    i += 1
            # A closing `)` or `}` sticks to the last word (`(git push origin main)`).
            runs.append((options, [unescape(a).rstrip(")}") for a in args[i:]]))
        if depth < GIT_SCAN_DEPTH:
            for word in command:
                if re.search(r"\s", word):
                    runs += git_runs(word, depth + 1)
        command = []
    return runs


def without_git_globals(cmd):
    """The git commands in cmd, each written `git <subcommand> ...` without its global options, so the push
    rules meet `git -C . push --force` as `git push --force`."""
    return " ; ".join(" ".join(["git", *rest]) for _, rest in git_runs(cmd))


def join_escaped_spaces(args, flags):
    """args with each word that ends in an escaped space joined to the next, as the shell joins
    `api\\ -X\\ DELETE` into one argument (tokenize keeps backslashes and splits there), with flags (one per
    arg) merged the same way: a joined word is flagged when any word it was made of is."""
    joined, joined_flags = [], []
    for arg, flag in zip(args, flags, strict=True):
        if joined and (len(joined[-1]) - len(joined[-1].rstrip("\\"))) % 2:
            joined[-1] = joined[-1][:-1] + " " + arg
            joined_flags[-1] = joined_flags[-1] or flag
        else:
            joined.append(arg)
            joined_flags.append(flag)
    return joined, joined_flags


def defined_words(args):
    """The words an alias definition sets (`gh alias set <name> '<expansion>'`, `az alias create ...`),
    split as a shell would; [] for any other command, so a quoted title is never read as options."""
    if [a.lower() for a in args[:1]] != ["alias"]:
        return []
    words = []
    for arg in args[1:]:
        if not re.search(r"\s", arg):
            continue
        try:
            words += [value for kind, value in tokenize(arg) if kind == "word"]
        except ValueError:
            words += arg.split()
    return words


def join_continuations(cmd):
    """cmd with POSIX line continuations removed as the shell removes them: a backslash before a newline goes,
    with the newline, outside single quotes (`gh api -X DE\\<newline>LETE` runs DELETE); inside single quotes
    both are literal text."""
    out, i, quote = [], 0, None
    while i < len(cmd):
        char = cmd[i]
        if quote != "'" and char == "\\":
            if cmd.startswith("\n", i + 1):
                i += 2
                continue
            if cmd.startswith("\r\n", i + 1):
                i += 3
                continue
            out.append(cmd[i : i + 2])
            i += 2
            continue
        if char in "'\"" and quote in (None, char):
            quote = None if quote else char
        out.append(char)
        i += 1
    return "".join(out)


def strip_comments(cmd):
    """cmd with POSIX shell comments removed as bash removes them: an unquoted `#` that starts a word (at the
    start, or after whitespace or `;&|()<>`) runs to the end of the line, and quotes inside it mean nothing
    (`echo ok # it's`). A backslash escapes the next character outside single quotes, so `\\#` is text. The
    newline itself is kept. PowerShell's `<# ... #>` can end mid-line, so callers judge this reading beside
    the unstripped one and one without block comments (strip_block_comments), never instead of them."""
    out, i, quote = [], 0, None
    while i < len(cmd):
        char = cmd[i]
        if quote != "'" and char == "\\":
            out.append(cmd[i : i + 2])
            i += 2
            continue
        if char in "'\"" and quote in (None, char):
            quote = None if quote else char
        elif char == "#" and quote is None and (i == 0 or cmd[i - 1] in " \t\r\n;&|()<>"):
            end = cmd.find("\n", i)
            i = len(cmd) if end < 0 else end
            continue
        out.append(char)
        i += 1
    return "".join(out)


def strip_block_comments(cmd):
    """cmd with PowerShell block comments (`<# ... #>`, across lines) replaced by a space."""
    return re.sub(r"<#.*?#>", " ", cmd, flags=re.DOTALL)


def posix_tokenize(cmd):
    """Words and operators of cmd as bash reads them, in one pass: a backslash outside single quotes escapes
    the next character (so `\\'` is a literal quote and `\\<newline>` joins lines); inside double quotes it
    escapes only `$`, backtick, `"`, `\\` and the newline; single quotes keep everything; an unquoted `#` that
    starts a word comments out the rest of the line. Raise ValueError on an unclosed quote. A word with `{`
    only quoted or escaped is QuotedBraces. tokenize() keeps backslashes as Windows separators; plan() judges
    both."""
    tokens, word, i, bare_brace, n = [], None, 0, False, len(cmd)

    def end_word():
        nonlocal word, bare_brace
        tokens.append(("word", QuotedBraces(word) if "{" in word and not bare_brace else word))
        word, bare_brace = None, False

    while i < n:
        char = cmd[i]
        if char == "\\":
            if cmd.startswith("\n", i + 1):
                i += 2
            elif cmd.startswith("\r\n", i + 1):
                i += 3
            else:
                word = (word or "") + cmd[i + 1 : i + 2]
                i += 2
            continue
        if char == "'":
            close = cmd.find("'", i + 1)
            if close < 0:
                raise ValueError("unclosed quote")
            word = (word or "") + cmd[i + 1 : close]
            i = close + 1
            continue
        if char == '"':
            j, text = i + 1, []
            while j < n and cmd[j] != '"':
                if cmd[j] == "\\" and j + 1 < n and cmd[j + 1] in '$`"\\\n':
                    text.append("" if cmd[j + 1] == "\n" else cmd[j + 1])
                    j += 2
                    continue
                text.append(cmd[j])
                j += 1
            if j >= n:
                raise ValueError("unclosed quote")
            word = (word or "") + "".join(text)
            i = j + 1
            continue
        if char in " \t\r":
            if word is not None:
                end_word()
            i += 1
            continue
        if char == "#" and word is None:
            end = cmd.find("\n", i)
            i = n if end < 0 else end
            continue
        op = next((o for o in OPERATORS if cmd.startswith(o, i)), None)
        if op and op[0] in "12*" and word is not None:
            op = None
        if op:
            if word is not None:
                end_word()
            tokens.append(("op", op))
            i += len(op)
            continue
        word = (word or "") + char
        bare_brace = bare_brace or char == "{"
        i += 1
    if word is not None:
        end_word()
    return tokens
