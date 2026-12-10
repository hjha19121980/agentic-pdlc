# Go coding standard (baseline)

Applies to: `*.go`. Precedence: the repository's own config (`.golangci.yml`, team guide) overrides this file.
Severity: **MUST** = block the review, **SHOULD** = medium finding, **MAY** = suggestion.

## Style & structure
- **GO-1 (MUST)** Code is `gofmt`/`goimports` clean; `go vet` passes. Follow Effective Go and Go Code Review Comments.
- **GO-2 (SHOULD)** Short, lowercase package names (no underscores, no `util`/`common`); exported names have doc comments starting with the name; MixedCaps, no underscores in identifiers.
- **GO-3 (SHOULD)** Accept interfaces, return structs; define interfaces where they are used, keep them small; avoid premature abstraction.
- **GO-4 (SHOULD)** Keep the happy path left-aligned (early returns); avoid deep nesting; avoid global mutable state and `init()` side effects.

## Correctness & safety
- **GO-5 (MUST)** Never ignore errors (`_ = f()` needs a comment); wrap with context `fmt.Errorf("doing X: %w", err)`; use `errors.Is/As`; don't both log and return the same error.
- **GO-6 (MUST)** `context.Context` is the first parameter of functions doing I/O or long work and is propagated; honour cancellation and timeouts; set timeouts on HTTP clients/servers.
- **GO-7 (MUST)** Every goroutine has a clear owner and exit path (no leaks); protect shared state (`sync`, channels); run `go test -race`.
- **GO-8 (MUST)** `defer` Close/Unlock right after acquiring; check `Close` errors on writes; no `defer` in tight loops.
- **GO-9 (MUST)** Parameterised SQL (`database/sql` placeholders); validate untrusted input; no secrets in code; use `crypto/rand` (not `math/rand`) for security.
- **GO-10 (SHOULD)** Use structured logging (`log/slog`); never log secrets or personal data; don't use `panic` for normal errors.

## Testing & tooling
- **GO-11 (MUST)** Table-driven tests with `testing`; deterministic; no sleeps for synchronisation; fix failing tests before finishing.
- **GO-12 (SHOULD)** Run `golangci-lint run`, `go vet ./...`, `govulncheck ./...`, `go test -race -cover ./...`; keep `go.mod` tidy (`go mod tidy`).

Tools: gofmt, goimports, go vet, golangci-lint, govulncheck, `go test -race`.
