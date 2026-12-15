---
name: adopt-stack
description: Wire this kit to a repo's language stack(s) — detect Python, C#/.NET, TypeScript/JavaScript, Java/Kotlin, Go, Rust, C/C++, PHP or Swift, fill AGENTS.md commands, set the CI stacks, and prove each command runs. Use once when the kit is dropped into a repo, or when a stack is added.
disable-model-invocation: true
argument-hint: "[stack ...]  (python csharp typescript java go rust cpp php swift; empty = detect)"
---

# /adopt-stack — make the kit speak this repo's language(s)

Input: the text given with the command.

Presets live in `docs/stacks/<stack>.md` (commands, AC naming, CI template, .gitignore lines), and the language rules in `.github/instructions/<stack>.instructions.md`. `ainative.py init` writes both only for the stacks it was given. To add a stack, first run `python ainative.py init --repo <this repo> --upgrade --stacks <the repo's stacks>,<new stack>` from a clone of the kit (`docs/setup/cursor.md`); it writes that stack's preset and rules file.

## Steps
1. **Detect.** If no stacks were given, look for each preset's "Detected by" markers from the repo root. Skip `node_modules`, `bin`, `obj`, `target`, `vendor`, `.build`, `DerivedData` and `.git`. For each hit, note the folder it lives in. For TypeScript, note the package manager implied by the lockfile. For Java, note Maven or Gradle. For C#, note the solution file and whether `global.json` exists. For C/C++, note CMake, Meson, Make, or a `.vcxproj`. For PHP, note Composer. For Swift, note Swift Package Manager or an Xcode scheme.
   A stack init was not given has no preset here: use its row in the table of `docs/stacks/README.md`.
   Report what you found as a table (stack, folder, tool), then **ask the user to confirm** before changing anything.
2. **Read the repo's own truth.** Before copying a preset, read the repo's build files (`package.json` scripts, `pyproject.toml` tool config, `*.sln`/`Directory.Build.props`, `pom.xml`/`build.gradle` plugins, `.golangci.yml`, `rust-toolchain.toml`, `CMakeLists.txt`, `composer.json`, `Package.swift`).
   Adapt the preset commands to what the repo already uses, for example `pnpm` instead of `npm`, `uv run pytest`, or a specific `.sln`. Never add a tool the repo doesn't have. If a preset command has no equivalent, write `n/a` and say why.
3. **AGENTS.md → Commands.** Write the Commands section with one `### <stack>` block per confirmed stack. Put the folder in the heading when it isn't the root, e.g. `### typescript (web/)`. Update the `Stack:` line in the Project section.
   Keep the existing `### <stack>` blocks, floors and pipeline settings as they are unless the user asks to redo them; add blocks only for stacks that have none. Steps 4 and 5 then measure and set floors, keys and lines only for the stacks being added (or redone). Before changing a file that exists, show the user the diff and write it only after they agree.
   Keep the universal lines in "Coding conventions" as they are; the language rules live in `.github/instructions/<stack>.instructions.md`.
4. **CI.** `.github/workflows/ai-native.yml` only calls the shared reusable workflow (repo `ainative-pipelines`). Set its `stacks` input (a JSON list in single quotes) to the confirmed stacks that have a GitHub job: python and typescript only, for now.
   The rest of this step sets the pipeline for the listed stacks only; set nothing in it for the others.
   Put each listed stack's folder, floor and version in the `stackParameters` input, a JSON object in single quotes, for example `'{"typescript": {"workingDirectory": "web", "nodeVersion": "24.x"}}'`. Its keys are `workingDirectory`, `coverageMin` and the stack's version key (python `pythonVersion`, typescript `nodeVersion`); any other key fails the workflow's setup job. Never copy workflow jobs into this repo.
   
   **Coverage.** Check whether each stack already emits the report its preset's "Coverage" section needs. If it does, measure that stack alone with its Coverage command (one `coverage_gate.py` run per stack; do not feed two languages' reports to one run). Set that stack's floor to 80 when its baseline reaches it; otherwise propose the baseline, rounded down, as its floor. If a stack emits no report, don't add the tool: set its floor to 0 and list "enable coverage" under the decisions in step 8.
   The floor is the `--min` of the stack's Coverage command in AGENTS.md, and for a stack in the pipeline's `stacks` list also `stackParameters.<stack>.coverageMin`. Set the top-level `coverageMin` to the lowest floor among the listed stacks so a stack without its own key still has a fallback. cpp, php and swift have only the `--min`.
5. **.gitignore.** Append the preset's lines that are missing. Don't reorder or remove existing ones.
6. **Rules.** List the stacks init wrote files for (`.github/instructions/*.instructions.md`, `docs/stacks/*.md`) that the repo doesn't use. Deleting them by hand does not last: the next `init --upgrade` writes them back. Offer instead `python ainative.py init --repo <this repo> --upgrade --stacks <the stacks in use>`, after which init lists them as obsolete for the user to delete; do nothing unless the user agrees.
7. **Prove the commands.** Run every command you wrote into `AGENTS.md` once, in order (install, build, tests, coverage, lint/format, type check), from the right folder.
   Record pass or fail and the first error line for each. A command that fails because of the repo's own existing problems is still correct; report it as "pre-existing failure", don't fix it.
   Then run `python .ainative/run.py doctor` to confirm traceability works on this machine.
8. **Reply** with: the stacks wired, a table of each command and its result, the files changed, each adapted command that CI runs differently (the shared template runs its own fixed commands, see the preset's CI section), and anything the user must decide (missing formatter, no lint config, failing baseline).

## Rules
- Never touch `specs/`, approved artifacts, `.github/hooks/ainative.json` or `.github/agents/`.
- Don't install global tools or add dependencies. If a toolchain (dotnet, node, java, go, cargo, cmake, php, swift) is missing, report it.
- Keep `AGENTS.md` under ~200 lines.
