# JavaScript coding standard (baseline)

Applies to: `*.js`, `*.mjs`, `*.cjs` (Node.js and browser). Precedence: the repository's own config (ESLint, Prettier, team guide) overrides this file. TypeScript projects also follow `typescript.md`.
Severity: **MUST** = block the review, **SHOULD** = medium finding, **MAY** = suggestion.

## Style & structure
- **JS-1 (MUST)** Code passes the project's ESLint and Prettier config. Do not reformat untouched code.
- **JS-2 (SHOULD)** `const` by default, `let` when reassigned, never `var`; strict equality (`===`); ES modules (`import`/`export`).
- **JS-3 (SHOULD)** camelCase for variables/functions, PascalCase for classes/components, UPPER_SNAKE for constants; descriptive names; small pure functions.
- **JS-4 (SHOULD)** Prefer `async/await` over nested callbacks; always handle promise rejection (`try/catch`, `.catch`); never leave floating promises.
- **JS-5 (SHOULD)** No deep nesting, no magic numbers, no dead code or leftover `console.log`.

## Correctness & safety
- **JS-6 (MUST)** Never build HTML, SQL, shell commands or URLs from unsanitised input; avoid `eval`, `new Function`, `innerHTML` with untrusted data (use `textContent` or a sanitiser).
- **JS-7 (MUST)** No secrets or tokens in source or client bundles; read config from environment; validate all external input (schema validation such as zod/joi).
- **JS-8 (MUST)** Node: don't block the event loop with sync I/O or heavy CPU in request paths; handle `unhandledRejection` deliberately; set timeouts on outbound calls.
- **JS-9 (SHOULD)** Avoid mutating arguments and shared state; copy with spread/`structuredClone`; guard against prototype pollution when merging untrusted objects.
- **JS-10 (SHOULD)** Use a structured logger on the server; never log secrets or personal data.

## Testing & tooling
- **JS-11 (MUST)** Unit tests (Jest/Vitest/Mocha) for business rules; deterministic; fix failing tests before finishing.
- **JS-12 (SHOULD)** Commit the lock file; run `npm audit` (or `pdlc_tools.py secrets` for secret scanning); remove unused dependencies.

Tools: ESLint, Prettier, Jest/Vitest, `npm audit`.
