# Preset: TypeScript / JavaScript (Node)

**Detected by:** `package.json`. Package manager from the lockfile: `package-lock.json` means npm, `pnpm-lock.yaml` means pnpm, `yarn.lock` means yarn.

## Commands (paste into AGENTS.md, replacing `npm` with `pnpm`/`yarn` if the lockfile says so)
```markdown
### typescript
- Install: `npm ci`
- Build: `npm run build --if-present`
- Unit tests: `npm test`
- Single test: `npm test -- -t "<name>"` (Jest/Vitest; for node:test use `npm test -- --test-name-pattern "<name>"`)
- Lint / format: `npm run lint`
- Type check: `npx tsc --noEmit`
- Coverage: `npm test && python .ainative/run.py coverage_gate --min 80 coverage/lcov.info`
```
Use the repo's own `package.json` scripts. If there's no `lint` script, use `npx eslint . && npx prettier --check .`.
If there's no `tsconfig.json`, set Type check to `n/a`.

## AC test naming
`it("AC-2 rejects a blank title", () => { … })` or `test("AC-2 …")`, in `*.test.ts`, `*.spec.ts` or `__tests__/`.

## Formatter (hook)
`prettier --write`, then `eslint --fix` if eslint is in the repo's `node_modules`.

## Coverage
CI fails below the stack's `coverageMin` in `.github/workflows/ai-native.yml` (`stackParameters.<stack>.coverageMin`, else the top-level `coverageMin`; default 80% lines); the gate is `.ainative/tools/coverage_gate.py`. Keep the `--min` in the Coverage command above on the same number.
Make the `test` script itself write `coverage/lcov.info`, so CI (which runs `npm test`) and agents agree: Jest `jest --coverage` (lcov is a default reporter); Vitest `vitest run --coverage --coverage.reporter=lcov` with `@vitest/coverage-v8`; `node:test` via `c8 --reporter=lcov node --test`.

## CI
The `typescript` job of the shared `ainative-pipelines` workflow; set its options through the `stackParameters` input of `.github/workflows/ai-native.yml`. It picks npm, pnpm or yarn from the lockfile, and the test script must write `coverage/lcov.info`. Keys: `workingDirectory`, `coverageMin`, `nodeVersion` (default `22.x`). Any other key fails the workflow's setup job.

## .gitignore
`node_modules/`, `dist/`, `coverage/`, `.next/`, `*.tsbuildinfo`
