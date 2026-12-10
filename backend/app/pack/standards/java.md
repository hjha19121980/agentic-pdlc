# Java coding standard (baseline)

Applies to: `*.java` (Maven/Gradle, Spring and plain Java). Precedence: the repository's own config (Checkstyle, Spotless, PMD, SpotBugs, team guide) overrides this file.
Severity: **MUST** = block the review, **SHOULD** = medium finding, **MAY** = suggestion.

## Style & structure
- **JV-1 (MUST)** Follow the project's formatter/Checkstyle (Google or Oracle style if none). Do not reformat untouched code.
- **JV-2 (SHOULD)** PascalCase classes, camelCase methods/variables, UPPER_SNAKE constants, lowercase package names (`com.company.module`).
- **JV-3 (SHOULD)** Small classes and methods (≈ ≤ 30 lines per method); single responsibility; prefer composition over inheritance; program to interfaces.
- **JV-4 (SHOULD)** Prefer immutability (`final`, records, unmodifiable collections); avoid public mutable fields.
- **JV-5 (SHOULD)** Javadoc on public APIs; use `Optional` for return values, never for fields or parameters; never return `null` collections.

## Correctness & safety
- **JV-6 (MUST)** Never catch `Throwable`/`Exception` just to ignore it; don't swallow `InterruptedException`; wrap with context and rethrow or log once.
- **JV-7 (MUST)** Close resources with try-with-resources; compare strings/objects with `equals`; override `hashCode` with `equals`.
- **JV-8 (MUST)** Parameterised queries only (PreparedStatement / JPA parameters); validate and encode untrusted input; no deserialisation of untrusted data; no secrets in code or config files in the repo.
- **JV-9 (SHOULD)** Use SLF4J with parameterised messages (no string concatenation); no `System.out`/`printStackTrace`; never log secrets or personal data.
- **JV-10 (SHOULD)** Thread safety is explicit: prefer `java.util.concurrent`, avoid shared mutable state, document thread-safety.
- **JV-11 (SHOULD)** Spring: constructor injection (not field injection), keep controllers thin, put transactions on the service layer, validate request DTOs (`@Valid`), do not expose entities directly in APIs.

## Testing & tooling
- **JV-12 (MUST)** Unit tests (JUnit 5, Mockito) for each business rule; no tests depending on order, time or network; fix failing tests before finishing.
- **JV-13 (SHOULD)** Run `mvn verify` / `gradle check`, SpotBugs/PMD, and OWASP dependency-check; keep dependencies current.

Tools: Checkstyle, Spotless, SpotBugs, PMD, JUnit 5, JaCoCo, OWASP Dependency-Check.
