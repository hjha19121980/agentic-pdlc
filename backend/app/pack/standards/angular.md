# Angular coding standard (baseline)

Applies to: Angular projects (`angular.json`, `@angular/core`). Precedence: the repository's own lint config and team guide, then the Angular Style Guide. Also apply `typescript.md`.
Match the Angular version the project uses (check `package.json`); prefer the modern APIs below when the version supports them.
Severity: **MUST** = block the review, **SHOULD** = medium finding, **MAY** = suggestion.

## Structure & naming
- **NG-1 (MUST)** Follow the Angular Style Guide: one concept per file; `feature-name.component.ts` / `.service.ts` / `.directive.ts` naming (or the project's existing convention); selectors prefixed (`app-`) and kebab-case.
- **NG-2 (SHOULD)** Feature-based folders; standalone components and lazy-loaded routes (`loadComponent`/`loadChildren`) where the version supports them; keep shared code in a `shared/` folder, no circular dependencies.
- **NG-3 (SHOULD)** Smart (container) vs presentational components; presentational components use `@Input`/`@Output` (or `input()`/`output()`), no direct service calls.

## Components & state
- **NG-4 (SHOULD)** Use `ChangeDetectionStrategy.OnPush`; prefer signals (`signal`, `computed`, `effect`) or the async pipe over manual subscriptions.
- **NG-5 (MUST)** Every manual `subscribe` is cleaned up (`takeUntilDestroyed`, `async` pipe, `DestroyRef`); no nested subscribes (use `switchMap`/`combineLatest`).
- **NG-6 (SHOULD)** Use the new control flow (`@if`, `@for` with `track`) or `*ngFor` with `trackBy`; no heavy logic or function calls in templates (use `computed`/pure pipes).
- **NG-7 (SHOULD)** Use `inject()` or constructor injection; services are `providedIn: 'root'` unless scoped; keep HTTP calls in services, typed with interfaces; handle errors centrally (interceptor).
- **NG-8 (SHOULD)** Reactive forms with typed `FormGroup`; validators for every field; show accessible error messages.

## Security & accessibility
- **NG-9 (MUST)** Never bypass Angular sanitisation (`bypassSecurityTrust*`, `innerHTML` with untrusted data) without a documented review; no secrets in `environment.ts` or the bundle; use HttpOnly cookies or a secure token strategy; guard routes (`CanActivateFn`).
- **NG-10 (MUST)** Templates are accessible: semantic elements, labels for inputs, `alt` text, visible focus, keyboard operability, sufficient contrast (WCAG 2.1 AA).

## Testing & tooling
- **NG-11 (MUST)** Unit tests for components/services/pipes (TestBed with Jasmine/Karma, Jest or Vitest as the project uses); fix failing tests before finishing.
- **NG-12 (SHOULD)** Run `ng lint`, `ng build` (production, budgets), `ng test`; use `npm audit`.

Tools: Angular CLI, `angular-eslint`, Prettier, `python .pdlc/tools/pdlc_tools.py a11y <html>` for static accessibility checks.
