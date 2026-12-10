# Coding standards library

Baseline coding standards that the **Development**, **Code Review** and **Technical Architect** agents apply. Each rule has an ID
(for example `PY-6`) and a severity: **MUST** (blocks the review), **SHOULD** (medium finding), **MAY** (suggestion).

| Language / framework | File | Rule prefix | Applies to |
|---|---|---|---|
| Python | `python.md` | PY | `*.py` |
| Java | `java.md` | JV | `*.java` (Maven/Gradle, Spring) |
| C# / .NET | `csharp.md` | CS | `*.cs` |
| Go | `go.md` | GO | `*.go` |
| JavaScript | `javascript.md` | JS | `*.js`, `*.mjs`, `*.cjs` |
| TypeScript | `typescript.md` | TS | `*.ts`, `*.tsx` |
| Angular | `angular.md` | NG | Angular projects (on top of TypeScript) |
| React | `react.md` | RE | React projects (on top of JavaScript/TypeScript) |
| C | `c.md` | C | `*.c`, `*.h` |
| C++ | `cpp.md` | CPP | `*.cpp`, `*.cc`, `*.hpp` |

## Precedence (highest first)
1. `custom/` – your organisation's or client's own standards (this folder is never overwritten by the installer).
2. The repository's own configuration: linter / formatter / analyzer settings and its contributing or style guide.
3. The baseline files in this folder.

If two levels conflict, the higher one wins; the agent records the deviation in `pdlc-docs/00-context/conventions.md` (existing repositories) or in the technical specification (new projects).

## How the agents use them
- **Codebase Analyst** detects the languages and frameworks and lists the matching files in `codebase_inventory.json` → `standards`.
- **Technical Architect** selects the standards for the chosen stack and states them in the technical specification.
- **Development** reads them before coding and follows them.
- **Code Review** checks the diff against them and cites the rule ID in each finding (for example `PY-6 (MUST)`).

## Limits
These are generally accepted baselines drafted for this pack – **have your engineering leads review and adapt them** before relying on them.
Only Python code is checked by bundled tools; for other languages enforcement comes from the project's own linters, formatters and test runners
(listed at the end of each file) and from the reviewing agent.
