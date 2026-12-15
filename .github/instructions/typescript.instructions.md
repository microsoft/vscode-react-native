---
description: TypeScript / JavaScript rules — source, typing and test conventions for typescript files
applyTo: "**/*.ts,**/*.tsx,**/*.js,**/*.jsx,**/*.mjs,**/*.cjs"
---

# TypeScript / JavaScript rules

## Source
- TypeScript in `strict` mode; no `any` (use `unknown` and narrow), no non-null `!` without a comment saying why.
- Throw `Error` subclasses with a clear message (or return a typed result if the codebase does); never swallow a rejected promise — `await` it or handle it.
- Prefer `const`, pure functions and explicit return types on exported functions.
- JSDoc/TSDoc on exported functions, types and components.
- Use the package manager the lockfile implies (`package-lock.json` npm, `pnpm-lock.yaml` pnpm, `yarn.lock` yarn); never mix.

## Tests (`*.test.ts`, `*.spec.ts`, `__tests__/`)
- Use the runner the repo already uses (Vitest, Jest, node:test, Playwright for e2e).
- jsdom has no layout: a criterion about what is visible (sizes, items shown, what is cut or sticky) or a time is
  checked in a real browser on the built UI, on data at least the size the criterion names. Text that wraps or is
  cut is also checked with the longest realistic value and with one that has no spaces.
- Put the AC ID at the start of the test name: `it("AC-2 rejects a blank title", …)`.
- One behaviour per test; Arrange / Act / Assert.
- Data-driven cases with `it.each` / `test.each` — no loops in tests.
- Assert on rendered output or public API, not implementation details; use `expect(() => …).toThrow(…)` / `rejects.toThrow` for errors.
- Fake timers and network (`vi.useFakeTimers`, `msw`, injected clients); no real HTTP in unit tests.
