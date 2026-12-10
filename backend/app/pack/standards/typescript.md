# TypeScript coding standard (baseline)

Applies to: `*.ts`, `*.tsx`. Precedence: the repository's own `tsconfig`, ESLint/Prettier config and team guide override this file. Also apply `javascript.md`; framework files (`angular.md`, `react.md`) add rules on top.
Severity: **MUST** = block the review, **SHOULD** = medium finding, **MAY** = suggestion.

## Types
- **TS-1 (MUST)** `strict` mode stays on; do not weaken `tsconfig` to make code compile.
- **TS-2 (MUST)** No `any` (use `unknown` + narrowing); no `@ts-ignore` (use `@ts-expect-error` with a reason); no non-null `!` assertions without a justification.
- **TS-3 (SHOULD)** Type public function signatures and exported APIs explicitly; let inference handle locals.
- **TS-4 (SHOULD)** Model data with discriminated unions, `readonly`, and `interface`/`type` aliases; prefer `unknown` + type guards for external data; use `enum` sparingly (prefer union literals or `as const`).
- **TS-5 (SHOULD)** Validate data at runtime boundaries (API responses, `JSON.parse`, forms) – types are erased at runtime.

## Style & structure
- **TS-6 (SHOULD)** PascalCase types/interfaces/classes (no `I` prefix), camelCase values, UPPER_SNAKE constants; one main export per file; barrel files only where they help.
- **TS-7 (SHOULD)** Prefer pure functions and immutability; avoid large classes; no circular imports.
- **TS-8 (SHOULD)** Handle `null`/`undefined` explicitly (optional chaining, nullish coalescing); never rely on truthiness for numbers/strings that may be `0`/`''`.

## Safety & testing
- **TS-9 (MUST)** Same security rules as JavaScript: no unsanitised HTML/SQL/shell/URL building, no secrets in source or client bundles.
- **TS-10 (MUST)** Unit tests for business rules (Jest/Vitest/Jasmine); `tsc --noEmit` and lint pass; fix failing tests before finishing.
- **TS-11 (SHOULD)** Run `npm audit`; keep `@types/*` aligned with runtime library versions.

Tools: `tsc --noEmit`, `typescript-eslint`, Prettier, Jest/Vitest.
