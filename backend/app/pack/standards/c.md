# C coding standard (baseline)

Applies to: `*.c`, `*.h`. Precedence: the repository's own config (`.clang-format`, `.clang-tidy`, MISRA/CERT profile, team guide) overrides this file. Safety-critical or embedded projects must follow their mandated standard (for example MISRA C) – this file is only a baseline.
Severity: **MUST** = block the review, **SHOULD** = medium finding, **MAY** = suggestion.

## Memory & safety
- **C-1 (MUST)** Every allocation is checked (`malloc` result not `NULL`) and has exactly one owner that frees it; no use-after-free, double free or leaks; set pointers to `NULL` after `free` where practical.
- **C-2 (MUST)** No buffer overflows: use bounded functions (`snprintf`, `strnlen`, `memcpy` with verified sizes); never `gets`, `strcpy`, `strcat`, `sprintf`, `scanf("%s")` on untrusted input; always NUL-terminate.
- **C-3 (MUST)** Validate all external input (sizes, indices, lengths) before use; check integer overflow/underflow before arithmetic used for sizes or indices; use `size_t` for sizes.
- **C-4 (MUST)** Initialise all variables; check every return value of functions that can fail (I/O, allocation, system calls) and handle `errno`.
- **C-5 (MUST)** Format strings are constants – never pass user input as a format string; no command injection (`system`, `popen`) with user input.
- **C-6 (SHOULD)** Use a single cleanup path (`goto cleanup`) for functions acquiring several resources; avoid undefined behaviour (signed overflow, unaligned access, strict-aliasing violations, uninitialised reads).

## Style & structure
- **C-7 (MUST)** Compile cleanly with `-Wall -Wextra -Wpedantic` (and `-Werror` in CI); run the project's formatter (`clang-format`).
- **C-8 (SHOULD)** Header guards (`#ifndef`/`#pragma once`); headers contain declarations only; `static` for file-local functions/variables; const-correctness (`const` pointers/parameters).
- **C-9 (SHOULD)** snake_case names with a module prefix for public symbols; no magic numbers (use `enum`/`const`/`#define` with parentheses); avoid macros that evaluate arguments twice; small functions (≈ ≤ 50 lines).
- **C-10 (SHOULD)** Avoid global mutable state; document ownership and lifetime in function comments; thread-safe code uses proper synchronisation (no shared data without locks/atomics).

## Testing & tooling
- **C-11 (MUST)** Unit tests (Unity, CMocka, Check or the project's framework) for each module; run them under sanitizers (`-fsanitize=address,undefined`) and, where available, Valgrind; fix failing tests before finishing.
- **C-12 (SHOULD)** Run `clang-tidy`/`cppcheck` and fuzz parsers of untrusted input.

Tools: gcc/clang warnings, clang-format, clang-tidy, cppcheck, AddressSanitizer/UBSan, Valgrind.
