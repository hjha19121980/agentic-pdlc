# C++ coding standard (baseline)

Applies to: `*.cpp`, `*.cc`, `*.cxx`, `*.hpp`, `*.h` in C++ projects. Precedence: the repository's own config (`.clang-format`, `.clang-tidy`, team guide) overrides this file; follow the C++ Core Guidelines where the project has no rule. Match the C++ standard the project builds with (check CMake `CMAKE_CXX_STANDARD`). Embedded/safety-critical projects follow their mandated standard (for example MISRA C++/AUTOSAR).
Severity: **MUST** = block the review, **SHOULD** = medium finding, **MAY** = suggestion.

## Resource management & safety
- **CPP-1 (MUST)** RAII everywhere: no naked `new`/`delete`/`malloc`; use `std::unique_ptr` (default), `std::shared_ptr` only for genuine shared ownership, containers and `std::string` instead of raw arrays.
- **CPP-2 (MUST)** No dangling references/iterators/`string_view`; no use-after-move; no object slicing; base classes with virtual functions have virtual destructors; follow the Rule of Zero/Five.
- **CPP-3 (MUST)** No unchecked buffer access (`operator[]` on untrusted indices, C string functions); use `std::span`, `.at()` or explicit bounds checks; validate all external input; guard against integer overflow in size arithmetic.
- **CPP-4 (MUST)** Exception safety: destructors and move operations are `noexcept`; never throw from destructors; catch by `const&`; don't use exceptions for normal control flow; don't swallow exceptions.
- **CPP-5 (SHOULD)** Const-correctness (`const`, `constexpr`); mark overrides `override`/`final`; single-argument constructors `explicit`; `[[nodiscard]]` on results that must be used.
- **CPP-6 (MUST)** Concurrency: protect shared state (`std::mutex` with `std::lock_guard`/`scoped_lock`, atomics); no data races; join or detach threads deliberately (`std::jthread`); run ThreadSanitizer on concurrent code.

## Style & structure
- **CPP-7 (MUST)** Compile cleanly with `-Wall -Wextra -Wpedantic` (or `/W4`) and treat warnings as errors in CI; format with `clang-format`.
- **CPP-8 (SHOULD)** Prefer the standard library and algorithms over hand-written loops; `auto` where the type is obvious; range-based `for`; `enum class`; `std::optional`/`std::variant` over sentinel values; avoid C-style casts (use `static_cast` etc.).
- **CPP-9 (SHOULD)** Naming consistent with the project (commonly PascalCase types, snake_case or camelCase functions, `m_`/trailing-underscore members); header guards or `#pragma once`; no `using namespace` in headers; keep headers self-contained and minimal.
- **CPP-10 (SHOULD)** Small functions and classes with a single responsibility; prefer composition; pass cheap types by value and others by `const&`; avoid macros.

## Testing & tooling
- **CPP-11 (MUST)** Unit tests (GoogleTest, Catch2, doctest or the project's framework) for business logic; run under AddressSanitizer/UBSan in CI; fix failing tests before finishing.
- **CPP-12 (SHOULD)** Run `clang-tidy` (`modernize-*`, `bugprone-*`, `cppcoreguidelines-*`), `cppcheck`, and fuzz parsers of untrusted input.

Tools: clang-format, clang-tidy, cppcheck, sanitizers (ASan/UBSan/TSan), GoogleTest/Catch2, CMake/ctest.
