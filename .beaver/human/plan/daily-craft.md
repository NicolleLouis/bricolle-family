# Daily Craft Implementation Plan

Architecture source: `.beaver/human/architecture/daily-craft.md`

## Planning Assumptions

- The feature is internal and staff-only, following the existing middleware behavior for `albion_online`.
- The page computes a minimum profitable sale price for each enchantment tier `0..4`.
- Manual inputs are persisted as a short-lived draft per user and expire 2 hours after the last save.
- The first version can use a JSON-backed draft model rather than a normalized recipe graph.
- Calculation logic must remain server-side and be covered by service tests before the UI is wired to it.

## Execution Rules

- One ticket should be handled by one LLM agent.
- Only one ticket should be `ongoing` unless parallel execution is explicitly chosen.
- A ticket can move to `done` only after its implementation and validation steps are complete.
- If a ticket reveals missing architecture decisions, update the architecture and this plan before continuing.

## Phase 0 - Core Domain and Persistence

### DCR-001 - Add the draft persistence model

Status: `done`

Goal:
- Add a short-lived `DailyCraftDraft` model to persist the latest manual recipe snapshot per user.

Context:
- Architecture sections: `Data Model`, `Backend Flow`, `Rollout And Migration`
- Relevant files or areas: `albion_online/models/`, `albion_online/migrations/`, `albion_online/models/__init__.py`, `albion_online/models/daily_craft_draft.py` or equivalent

Scope:
- Create a new model module for the daily craft draft.
- Add fields for user ownership, JSON payload storage, and save timestamp.
- Register the model in the same module as required by repo conventions.
- Add a migration for the new model.
- Export the model from `albion_online/models/__init__.py`.

Out of scope:
- No UI changes.
- No calculation logic.
- No cleanup service yet unless it is necessary for the model schema.

Implementation notes:
- Keep the schema minimal and optimized for a single active draft per user.
- Prefer a unique constraint on user if the architecture stays with one active draft per account.

Acceptance criteria:
- A draft can be created and loaded from the database.
- The model is registered in the admin.
- The model is importable from `albion_online.models`.
- Migration history is additive only.

Validation:
- Command: `DISABLE_SPRING=1 bundle exec rspec albion_online/tests/test_daily_craft_draft_model.py`
- Manual check: Confirm the new model appears in the Django admin module and migration files are generated.

Dependencies:
- None.

Risks:
- A JSON payload schema that is too loose could make later validation harder, so the payload shape should be documented in code and tests.

### DCR-002 - Implement the draft service with expiration cleanup

Status: `not started`

Goal:
- Add a service that loads, saves, and purges expired daily craft drafts.

Context:
- Architecture sections: `Data Model`, `Backend Flow`, `Observability And Operations`, `Edge Cases`
- Relevant files or areas: `albion_online/services/`, `albion_online/tests/`, `albion_online/models/daily_craft_draft.py`

Scope:
- Create a dedicated draft service class.
- Implement save and load behavior for a user's current draft.
- Implement purge behavior for drafts older than 2 hours.
- Use a consistent reference time for age checks.
- Cover the service with focused tests.

Out of scope:
- No view/template code.
- No formula computation.
- No form rendering.

Implementation notes:
- Mirror the cleanup style already used in `AodpRequestLogService`.
- Opportunistic purge on load/save is acceptable for the first version.

Acceptance criteria:
- The service returns the latest active draft for a user.
- Expired drafts are deleted and do not get reused.
- Updating a draft refreshes its retention window.

Validation:
- Command: `DISABLE_SPRING=1 bundle exec rspec albion_online/tests/test_daily_craft_draft_service.py`

Dependencies:
- `DCR-001`

Risks:
- Cleanup on request traffic may be enough for this internal tool, but if traffic is sparse the table can retain stale rows longer than expected.

### DCR-003 - Implement the craft profitability calculation service

Status: `not started`

Goal:
- Implement the server-side formula that computes the minimum profitable sale price per enchantment tier.

Context:
- Architecture sections: `Objective`, `Target Behavior`, `Backend Flow`, `Edge Cases`, `Testing Strategy`
- Relevant files or areas: `albion_online/services/`, `albion_online/tests/`, possible helper modules for math

Scope:
- Create a dedicated calculation service class.
- Parse a manual recipe payload with a variable number of resource lines.
- Compute effective craft cost with purchase tax, RRR, and per-tier input prices.
- Compute the minimum sale price that preserves the 5% margin after listing and sales taxes.
- Use conservative rounding so the output is never understated.
- Return a structured result that includes per-tier outputs and intermediate breakdown data.
- Add service tests for the core formula and edge cases.

Out of scope:
- No persistence logic.
- No form validation UI.
- No route or template work.

Implementation notes:
- Use exact decimal arithmetic internally instead of float math.
- Treat missing inputs for a tier as an unavailable result rather than guessing.
- Keep the service API small so the view can stay thin.

Acceptance criteria:
- A simple one-line craft produces the expected break-even price.
- Mixed multi-line payloads aggregate correctly.
- Missing tier data is handled safely.
- The 2% purchase tax, 4.5% listing fee, 2% sales tax, and 5% margin are all reflected in the output.

Validation:
- Command: `DISABLE_SPRING=1 bundle exec rspec albion_online/tests/test_daily_craft_service.py`

Dependencies:
- None.

Risks:
- The formula can be wrong if the ordering of taxes and margin is implicit, so the test cases must lock the exact sequence.

## Phase 1 - Request Handling and UI

### DCR-004 - Add the daily craft view and route

Status: `not started`

Goal:
- Expose the new `Daily Craft` page through `albion_online` with GET/POST handling.

Context:
- Architecture sections: `Backend Flow`, `Frontend Flow`, `Authorization And Feature Gates`, `Files Expected To Change`
- Relevant files or areas: `albion_online/views/`, `albion_online/urls.py`, `albion_online/views/__init__.py`

Scope:
- Add a new view function or module for `daily_craft`.
- On GET, load the user's current draft and render the page with prefilled values.
- On POST, validate input, save the draft, and compute results.
- Purge expired drafts opportunistically.
- Register the new route in `albion_online/urls.py`.

Out of scope:
- No navigation updates yet.
- No template styling polish beyond what is needed to render the page.

Implementation notes:
- Keep the view thin and delegate persistence and formula work to services.
- Reuse existing app conventions for Django rendering and redirects if a redirect pattern is needed.

Acceptance criteria:
- The route resolves successfully.
- GET renders without errors for a logged-in staff user.
- POST saves a draft and returns a computed result.

Validation:
- Command: `DISABLE_SPRING=1 bundle exec rspec albion_online/tests/test_daily_craft_view.py`

Dependencies:
- `DCR-001`
- `DCR-002`
- `DCR-003`

Risks:
- If validation is not strict enough, malformed payloads can leak into the service layer and complicate debugging.

### DCR-005 - Build the daily craft template and navigation entry points

Status: `not started`

Goal:
- Add the `Daily Craft` page template and surface it from the app home and header.

Context:
- Architecture sections: `Frontend Flow`, `Files Expected To Change`
- Relevant files or areas: `albion_online/templates/albion_online/daily_craft.html`, `albion_online/templates/albion_online/home.html`, `albion_online/templates/albion_online/header.html`

Scope:
- Create the page template for the recipe input form and result table.
- Add a link to `Daily Craft` on the app home page.
- Add a navigation item in the Albion header.
- Render draft values and computed outputs from the view context.

Out of scope:
- No server-side business logic.
- No database changes.

Implementation notes:
- Keep the page server-rendered.
- If row add/remove behavior is needed, use minimal vanilla JS and keep the server payload authoritative.
- Align the markup with the app's existing Bootstrap-based patterns.

Acceptance criteria:
- The new page renders with the expected controls.
- The home page includes a visible entry point to `Daily Craft`.
- The header includes a navigation link to `Daily Craft`.

Validation:
- Command: `DISABLE_SPRING=1 bundle exec rspec albion_online/tests/test_daily_craft_view.py`
- Manual check: Open the page and confirm the links appear in the Albion home and header navigation.

Dependencies:
- `DCR-004`

Risks:
- A complex dynamic form could introduce brittle JS; keep the first version simple and server-driven.

## Phase 2 - Hardening and Coverage

### DCR-006 - Add validation and boundary coverage for the daily craft form payload

Status: `not started`

Goal:
- Ensure the daily craft input payload rejects invalid quantities, prices, and RRR values before the calculation runs.

Context:
- Architecture sections: `Edge Cases`, `Testing Strategy`
- Relevant files or areas: `albion_online/forms/` if needed, `albion_online/views/daily_craft.py`, `albion_online/tests/`

Scope:
- Add a form or equivalent validation layer if the view needs one.
- Validate resource counts, price arrays, numeric types, and allowed ranges.
- Add tests for empty inputs, negative values, and invalid RRR.

Out of scope:
- No new persistence behavior.
- No formula changes unless validation uncovers a structural issue.

Implementation notes:
- Prefer explicit validation errors over silent coercion.
- Keep the form contract aligned with the service payload shape.

Acceptance criteria:
- Invalid input does not reach the calculator unchecked.
- Users get a stable error path for bad payloads.

Validation:
- Command: `DISABLE_SPRING=1 bundle exec rspec albion_online/tests/test_daily_craft_view.py albion_online/tests/test_daily_craft_service.py`

Dependencies:
- `DCR-003`
- `DCR-004`

Risks:
- If the form contract diverges from the service payload, maintenance cost will increase, so keep both aligned tightly.

### DCR-007 - Add integration coverage for draft restore and expiration

Status: `not started`

Goal:
- Prove that the full page flow restores saved inputs and drops expired drafts after two hours.

Context:
- Architecture sections: `Backend Flow`, `Edge Cases`, `Testing Strategy`, `Rollout And Migration`
- Relevant files or areas: `albion_online/tests/test_daily_craft_view.py`, `albion_online/tests/test_daily_craft_draft_service.py`

Scope:
- Add view-level tests for restoring a previously saved draft.
- Add tests for expiration behavior after the 2-hour window.
- Add tests that the draft cleanup path is exercised on access.

Out of scope:
- No new routes.
- No further UI redesign.

Implementation notes:
- Use fixed timestamps to make expiration tests deterministic.
- Validate both happy path and stale-data path.

Acceptance criteria:
- Reloading within 2 hours restores inputs.
- Reloading after 2 hours does not restore stale inputs.
- The expired draft is actually removed or ignored according to the chosen implementation.

Validation:
- Command: `DISABLE_SPRING=1 bundle exec rspec albion_online/tests/test_daily_craft_view.py albion_online/tests/test_daily_craft_draft_service.py`

Dependencies:
- `DCR-002`
- `DCR-004`

Risks:
- Time-based tests can be flaky if they rely on wall-clock timing instead of a mocked reference time.

## Phase 3 - Verification and Cleanup

### DCR-008 - Run focused verification and stabilize any regressions

Status: `not started`

Goal:
- Run targeted verification for the new feature and fix any issues uncovered in the implementation tickets.

Context:
- Architecture sections: `Testing Strategy`, `Rollout And Migration`
- Relevant files or areas: all files touched by `DCR-001` through `DCR-007`

Scope:
- Run the targeted test set for services, views, and draft persistence.
- Fix formatting, import order, and template issues if they appear.
- Confirm the page renders in the existing Albion app shell.

Out of scope:
- No scope expansion beyond the daily craft feature.

Implementation notes:
- Keep the validation focused so failures can be mapped to a single ticket.

Acceptance criteria:
- All targeted tests pass.
- The page is reachable from both the home page and header.
- The calculation output is consistent with the documented formula.

Validation:
- Command: `DISABLE_SPRING=1 bundle exec rspec albion_online/tests/test_daily_craft_service.py albion_online/tests/test_daily_craft_draft_service.py albion_online/tests/test_daily_craft_view.py`

Dependencies:
- `DCR-001`
- `DCR-002`
- `DCR-003`
- `DCR-004`
- `DCR-005`
- `DCR-006`
- `DCR-007`

Risks:
- Small mismatches between the template contract and the service return shape are the most likely residual failure mode.
