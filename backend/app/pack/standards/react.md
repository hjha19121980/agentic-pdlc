# React coding standard (baseline)

Applies to: React projects (`react` in `package.json`; `*.jsx`, `*.tsx`; Next.js, Vite, CRA). Precedence: the repository's own ESLint/Prettier config and team guide override this file. Also apply `javascript.md` or `typescript.md`.
Severity: **MUST** = block the review, **SHOULD** = medium finding, **MAY** = suggestion.

## Components
- **RE-1 (MUST)** Function components and hooks (no new class components); PascalCase component files and names; one exported component per file.
- **RE-2 (MUST)** Follow the Rules of Hooks (top level only, only in components/custom hooks); `eslint-plugin-react-hooks` passes, including `exhaustive-deps` – do not silence it without a reason.
- **RE-3 (SHOULD)** Keep components small and focused; extract custom hooks (`useThing`) for reusable logic; separate data fetching from presentation.
- **RE-4 (SHOULD)** Type props (TypeScript interfaces or PropTypes); avoid prop drilling (context or state library for cross-cutting state); don't spread unknown props blindly.
- **RE-5 (MUST)** Stable, unique `key` on list items (never the array index for reorderable lists).

## State & effects
- **RE-6 (SHOULD)** Derive values during render instead of duplicating them in state; never mutate state or props – create new objects/arrays; use functional updates when new state depends on old.
- **RE-7 (MUST)** Effects clean up (listeners, timers, subscriptions, aborted fetches); don't use `useEffect` for logic that belongs in event handlers or for derived data.
- **RE-8 (SHOULD)** Use a data-fetching library (TanStack Query, SWR, RTK Query) or framework loaders for server state; handle loading and error states explicitly.
- **RE-9 (SHOULD)** Memoise (`memo`, `useMemo`, `useCallback`) only where profiling shows a need; code-split heavy routes with `lazy`/`Suspense`.

## Security & accessibility
- **RE-10 (MUST)** No `dangerouslySetInnerHTML` with unsanitised data; no secrets in client code or `NEXT_PUBLIC_*`/`VITE_*` variables; validate and encode user input; avoid user-controlled `href="javascript:"`.
- **RE-11 (MUST)** Accessible UI: semantic elements, labels for inputs, `alt` text, keyboard operability, focus management for dialogs/route changes, ARIA only when native HTML is insufficient; WCAG 2.1 AA.

## Testing & tooling
- **RE-12 (MUST)** Component tests with React Testing Library (query by role/label, test behaviour not implementation); fix failing tests before finishing.
- **RE-13 (SHOULD)** Run ESLint (`react`, `react-hooks`, `jsx-a11y`), `tsc --noEmit`, the production build and `npm audit`.

Tools: ESLint (`eslint-plugin-react`, `react-hooks`, `jsx-a11y`), Prettier, Jest/Vitest, React Testing Library.
