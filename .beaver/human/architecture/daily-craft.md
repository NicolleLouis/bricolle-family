# Daily Craft Architecture

## Objective
Add a new `Daily Craft` page inside the existing `albion_online` app to calculate the minimum profitable sale price for a crafted item.

The page must let a user enter a pseudo-recipe manually:
- a count of distinct resources
- for each resource, a quantity
- for each resource, prices for enchantment tiers `0` through `4`
- a `RRR` percentage

The page must then compute the minimum final product price that keeps the craft rentable after:
- 2% tax on resource purchases
- `RRR%` resource return during crafting
- 4.5% selling-list fee
- 2% sales tax on the sale price
- a minimum 5% profit margin

## Current State
The `albion_online` app already follows a consistent Django pattern:
- thin views in `albion_online/views/`
- business logic in class-based services under `albion_online/services/`
- Bootstrap templates under `albion_online/templates/albion_online/`
- model/admin declarations colocated in `albion_online/models/`
- staff-only access enforced globally by `LoginRequiredMiddleware` and `AdminRequiredMiddleware`

Relevant existing pieces:
- `albion_online/views/artifact_salvage.py` shows the current pattern for page orchestration, caching, and refresh flows.
- `albion_online/services/market_summary_core.py` contains the existing craft-profitability math helpers.
- `albion_online/services/aodp_request_log_service.py` already implements retention-based cleanup for short-lived records.
- `albion_online/models/recipe.py` and `albion_online/models/object.py` show the admin registration convention.
- `albion_online/templates/albion_online/home.html` and `albion_online/templates/albion_online/header.html` are the two navigation surfaces that should expose the new page.

This new page does not need AODP refresh jobs, external market fetches, or recipe generation from the object database. Inputs are manual.

## Target Behavior
The `Daily Craft` page should:
- open under the existing `albion_online` app
- render a form with a configurable number of resource lines
- persist the latest manual recipe snapshot server-side so a reload restores the last saved values
- expire that persisted snapshot 2 hours after the last save
- compute the break-even / minimum profitable sale price server-side
- display a result table for enchantment tiers `0` through `4`

The page should treat the entered recipe as a short-lived draft, not as a permanent saved recipe definition.

For each enchantment tier, the calculation should follow this model:
1. Start from each resource line's unit price for the selected enchantment tier.
2. Apply a 2% purchase tax to the resource cost.
3. Apply the `RRR` reduction to the amount actually consumed in craft.
4. Sum the effective craft cost across all lines.
5. Apply the 5% minimum margin target.
6. Gross up the result so the displayed minimum sell price still survives the 4.5% listing fee and the 2% sales tax.

The implementation should use conservative rounding so the returned minimum price is never understated.

## Non-Goals
- No automatic price fetching from AODP.
- No permanent recipe library or shareable recipe catalog.
- No new public API.
- No background recomputation engine.
- No change to the existing Albion price-refresh flows.
- No change to current middleware-based access control.

## Key Decisions
- The page lives inside `albion_online` and is exposed as `daily_craft`.
- The page is staff-only, following the existing app-wide middleware rules.
- Manual recipe inputs are persisted server-side in a short-lived draft record.
- Draft retention is 2 hours from the last save.
- Draft cleanup is handled in application code, with opportunistic purge on page access and save.
- Calculation logic lives in a dedicated service class, not in the view or template.
- Calculation uses `Decimal`-style conservative math internally, with display rounding only at the edge.
- The result table is keyed by enchantment tier `0..4`, because the input prices are keyed by enchantment tier.
- New model/admin declarations, if needed, must be colocated in the same module.

## Open Questions
- None blocking. The product behavior is clear enough to design and implement.

## Proposed Architecture
Create a small, self-contained feature with three responsibilities:

1. `DailyCraftView`
   - Handles GET/POST.
   - Restores the latest draft for the current user.
   - Validates submitted inputs.
   - Calls the calculation service.
   - Saves the draft snapshot after a successful submission.

2. `DailyCraftCalculationService`
   - Pure service that converts the draft payload into computed results.
   - Produces per-tier output rows and summary totals.
   - Encodes the fee and margin formula in one place.

3. `DailyCraftDraftService`
   - Owns persistence and expiration.
   - Loads the latest non-expired draft for the user.
   - Deletes expired drafts before reuse.
   - Saves the current snapshot with a refreshed timestamp.

This keeps the view thin and makes the formula testable without template or request coupling.

## Data Model
Add one short-lived draft model, tentatively named `DailyCraftDraft`.

Recommended fields:
- `user`: FK to `auth.User`, unique per user so one active draft is stored per account
- `payload`: `JSONField` storing the recipe lines and `RRR`
- `saved_at`: `DateTimeField` updated on each save
- `created_at`: optional, if auditing is useful

Payload shape should remain flexible enough for variable line counts. A reasonable structure is:
- `resource_count`
- `rrr`
- `resources`: array of resource rows
  - `label` or display order
  - `quantity`
  - `prices_by_enchantment`: `0..4`

Why JSON instead of a normalized line table:
- the recipe is temporary
- the number of lines is user-defined
- the feature does not need relational querying across recipes
- it reduces migration and admin complexity

If the team wants stricter validation or future sharing of recipes, a normalized `DailyCraftDraftResource` table could be introduced later, but it is not required for this feature.

## Backend Flow
1. `GET /albion_online/daily_craft/`
   - purge expired drafts
   - load the current user draft if present
   - render the form prefilled from the payload
   - render the last computed result if the draft exists and validates

2. `POST /albion_online/daily_craft/`
   - validate the submitted recipe
   - reject negative or empty values early
   - save the snapshot with refreshed `saved_at`
   - run the calculation service
   - re-render the page with the computed result

3. Draft cleanup
   - remove any draft whose `saved_at` is older than 2 hours
   - run cleanup opportunistically during GET/POST
   - keep the table small even without a dedicated scheduled task

Formula notes:
- resource purchase cost should be multiplied by `1.02`
- the craft output should preserve only `1 - RRR` of the consumed resource amount
- the sale-side gross-up should account for both `4.5%` listing fee and `2%` sales tax
- a 5% target margin should be added before sale-side gross-up

The service should return both:
- the minimum profitable sale price per enchantment tier
- the intermediate cost breakdown per line so the template can show how the number was derived

## Frontend Flow
Use a standard Django template in `albion_online/templates/albion_online/daily_craft.html`.

The page should include:
- a sticky top panel with the recipe controls
- a resource input table with one row per resource
- quantity input
- price inputs for enchantments `0..4`
- an `RRR` input
- a result table showing the minimum profitable sale price per enchantment tier
- a breakdown section or tooltip-friendly details for the effective cost and tax chain

Navigation should be updated in:
- `albion_online/templates/albion_online/home.html`
- `albion_online/templates/albion_online/header.html`

The template should stay server-rendered. If dynamic row addition is needed, a small amount of vanilla JS is acceptable, but the authoritative calculation must stay on the server.

## Authorization And Feature Gates
No new permission model is needed.

The page should rely on the existing middleware behavior:
- authenticated users can reach the app
- non-staff users are redirected away from staff-only apps

If the team later decides that this calculator should be available to non-staff authenticated users, that would require a middleware or URL exemption change and should be treated as a separate decision.

## Observability And Operations
Add lightweight logging around:
- invalid draft payloads
- draft save/load failures
- calculation exceptions
- draft cleanup counts if a purge runs

No heavy metrics or background jobs are required for the first version.

The main operational risk is stale draft growth if cleanup only happens on traffic. That risk is acceptable for a short-lived internal tool, but a periodic cleanup command or Celery task could be added later if needed.

## Edge Cases
- `resource_count` is zero or missing
- one resource line has missing prices for a tier
- a price is negative or non-numeric
- `RRR` is outside `0..100`
- the same draft is submitted twice in parallel
- the draft expires while the page is open
- the user reloads after 2 hours and expects previous inputs to remain
- floating-point rounding would make the result look profitable when it is not

The calculation must fail closed on missing inputs: if a tier cannot be computed because one line is incomplete, that tier should be shown as unavailable rather than guessed.

## Testing Strategy
Add focused tests in `albion_online/tests/`:

Service tests:
- exact formula for a simple single-line craft
- multi-line aggregation with mixed enchantment prices
- RRR effect on effective cost
- fee gross-up for purchase tax, listing fee, and sales tax
- conservative rounding for minimum sell price
- handling of missing values

Draft service tests:
- save and reload the latest payload
- purge drafts older than 2 hours
- keep a fresh draft when updated

View tests:
- GET renders the page and restores a saved draft
- POST validates and saves input
- expired drafts are not reused
- navigation link exists on the home page and header

If a form class or formset is introduced, add unit tests for validation boundaries separately from the calculation tests.

## Rollout And Migration
Implementation should be additive:
- add the new model, if required, via a new migration
- register the model in the same module as the model declaration
- add the service and view
- add the route
- add the navigation links
- add tests

No existing migration should be edited.

Rollback is straightforward:
- remove the route and navigation links
- leave the short-lived draft table in place or drop it in a follow-up migration if the feature is abandoned

## Files Expected To Change
Likely files:
- `albion_online/urls.py`
- `albion_online/views/daily_craft.py` and possibly `albion_online/views/__init__.py`
- `albion_online/services/daily_craft_calculation.py` and possibly a draft persistence service
- `albion_online/models/daily_craft_draft.py` or a similar new model module
- `albion_online/templates/albion_online/daily_craft.html`
- `albion_online/templates/albion_online/home.html`
- `albion_online/templates/albion_online/header.html`
- `albion_online/tests/test_daily_craft_view.py`
- `albion_online/tests/test_daily_craft_service.py`
- `albion_online/tests/test_daily_craft_draft_service.py`
- a new migration under `albion_online/migrations/`

Tentative only:
- a small template partial for the resource rows
- a custom form or formset module if validation benefits from it
