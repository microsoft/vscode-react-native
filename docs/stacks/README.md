# Stack presets

Each preset is the source of truth for one language stack: how to detect it, the exact commands agents
and CI run, how tests name acceptance criteria, and which CI template and rule file go with it.
`/adopt-stack` reads these files to wire a repo; you can also copy a preset by hand.

| Stack | Preset | Detected by | Rule file (Cursor; Copilot) | CI template (shared repo) |
| --- | --- | --- | --- | --- |
| Python | [python.md](python.md) | `pyproject.toml`, `setup.py`, `setup.cfg`, `requirements*.txt` | `.cursor/rules/python.mdc`; `.github/instructions/python.instructions.md` | `stacks/python.yml` (AINativePipelines) |
| C# / .NET | [csharp.md](csharp.md) | `*.sln`, `*.slnx`, `*.csproj` | `.cursor/rules/csharp.mdc`; `.github/instructions/csharp.instructions.md` | `stacks/csharp.yml` (AINativePipelines) |
| TypeScript / JavaScript | [typescript.md](typescript.md) | `package.json` | `.cursor/rules/typescript.mdc`; `.github/instructions/typescript.instructions.md` | `stacks/typescript.yml` (AINativePipelines) |
| Java / Kotlin | [java.md](java.md) | `pom.xml`, `build.gradle`, `build.gradle.kts` | `.cursor/rules/java.mdc`; `.github/instructions/java.instructions.md` | `stacks/java.yml` (AINativePipelines) |
| Go | [go.md](go.md) | `go.mod` | `.cursor/rules/go.mdc`; `.github/instructions/go.instructions.md` | `stacks/go.yml` (AINativePipelines) |
| Rust | [rust.md](rust.md) | `Cargo.toml` | `.cursor/rules/rust.mdc`; `.github/instructions/rust.instructions.md` | `stacks/rust.yml` (AINativePipelines) |
| C / C++ | [cpp.md](cpp.md) | `CMakeLists.txt`, `meson.build`, `Makefile`, `compile_commands.json`, `*.vcxproj` | `.cursor/rules/cpp.mdc`; `.github/instructions/cpp.instructions.md` | none yet (see the preset's CI section) |
| PHP | [php.md](php.md) | `composer.json` | `.cursor/rules/php.mdc`; `.github/instructions/php.instructions.md` | none yet (see the preset's CI section) |
| Swift | [swift.md](swift.md) | `Package.swift`, `*.xcodeproj`, `*.xcworkspace` | `.cursor/rules/swift.mdc`; `.github/instructions/swift.instructions.md` | none yet (see the preset's CI section) |

**One change, several modules.** A task may list files from more than one stack, and they ship in one pull request.
Map each changed path to a stack with the table below (or with a file named in that stack's "Detected by" list).
`/implement` and `/verify` run the `AGENTS.md` command block for every stack the change touches: its tests, lint,
type check, and coverage. Call `coverage_gate.py` once per stack. A high result in one language does not offset a low result in another.

| Extensions or names | Stack |
| --- | --- |
| `.py` | python |
| `.cs`, `.csproj` | csharp |
| `.ts`, `.tsx`, `.js`, `.jsx`, `.mjs`, `.cjs` | typescript |
| `.java`, `.kt` | java |
| `.go` | go |
| `.rs` | rust |
| `.c`, `.h`, `.cc`, `.cpp`, `.cxx`, `.hpp`, `.hh` | cpp |
| `.php` | php |
| `.swift` | swift |

**AC traceability.** A test proves `AC-n` when its test file contains the ID in the stack's naming style.
In `design.md`, the `Tests in` column lists test directories that must each contain such a test. An empty cell means any test in the repo is enough. `python .ainative/run.py ac_trace specs/<id>-slug` prints the matrix; the CI spec gate enforces it.

**CI.** List every stack that has a GitHub job (python, typescript) in the `stacks` input of `.github/workflows/ai-native.yml`
(any other stack fails the workflow's setup job). Give each stack its own folder and floor in the `stackParameters` input, a JSON object. The top-level `workingDirectory` and `coverageMin` are the fallback when every stack shares one folder and one floor.

```yaml
with:
  stacks: '["python", "typescript"]'
  stackParameters: '{"python": {"workingDirectory": "api", "coverageMin": 80}, "typescript": {"workingDirectory": "web", "coverageMin": 70}}'
```

**Adding a stack:** copy a preset, write its rule file (`.cursor/rules/<stack>.mdc` for Cursor, `.github/instructions/<stack>.instructions.md` with `applyTo:` globs for Copilot), add `stacks/<stack>.yml` in the AINativePipelines repo, extend `TEST_FILE` in `.ainative/tools/ac_trace.py` when its test files are named differently, add a formatter in `.ainative/hooks/format_file.py` when one exists, and add a row to the extension table above. Reviewers cover the new language by reading its rule file.
