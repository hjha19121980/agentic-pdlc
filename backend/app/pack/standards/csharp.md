# C# / .NET coding standard (baseline)

Applies to: `*.cs` (.NET, ASP.NET Core). Precedence: the repository's own `.editorconfig`, analyzers and team guide override this file.
Severity: **MUST** = block the review, **SHOULD** = medium finding, **MAY** = suggestion.

## Style & structure
- **CS-1 (MUST)** Follow `.editorconfig` and Microsoft C# conventions; run `dotnet format`. Do not reformat untouched code.
- **CS-2 (SHOULD)** PascalCase for types, methods, properties; camelCase for locals/parameters; `_camelCase` private fields; interfaces start with `I`; async methods end with `Async`.
- **CS-3 (SHOULD)** Enable nullable reference types and treat warnings as errors where the project allows; avoid `!` null-forgiving without a reason.
- **CS-4 (SHOULD)** Small methods and classes, single responsibility; prefer records/immutable types for DTOs; avoid static mutable state.

## Correctness & safety
- **CS-5 (MUST)** Async all the way: no `.Result`/`.Wait()` on tasks; no `async void` except event handlers; pass and honour `CancellationToken`.
- **CS-6 (MUST)** Dispose resources with `using`/`await using`; use `HttpClientFactory`, never `new HttpClient()` per request.
- **CS-7 (MUST)** Parameterised queries / EF Core only; validate input (data annotations/FluentValidation); no secrets in source or `appsettings.json` committed to the repo (use user-secrets, environment, Key Vault).
- **CS-8 (MUST)** Never catch `Exception` just to ignore it; rethrow with `throw;` (not `throw ex;`); use specific exceptions.
- **CS-9 (SHOULD)** Use `ILogger<T>` with structured, templated messages (no string interpolation in log calls); never log secrets or personal data.
- **CS-10 (SHOULD)** ASP.NET Core: constructor DI, thin controllers, `[Authorize]` by default, return `ProblemDetails` for errors, don't expose EF entities directly.
- **CS-11 (SHOULD)** Use LINQ for clarity, not at the cost of readability or performance on hot paths; avoid N+1 queries (`Include`, projection).

## Testing & tooling
- **CS-12 (MUST)** Unit tests (xUnit/NUnit, Moq/NSubstitute) for business rules; deterministic; fix failing tests before finishing.
- **CS-13 (SHOULD)** Run `dotnet build -warnaserror`, `dotnet test`, analyzers (Roslyn, SonarAnalyzer) and `dotnet list package --vulnerable`.

Tools: `dotnet format`, Roslyn analyzers, StyleCop, SonarAnalyzer, xUnit, coverlet.
