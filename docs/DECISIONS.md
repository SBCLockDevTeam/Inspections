# Decision Log

## Administration access and Store Data settings

Administration and Rename Inspection require an online admin session. The app hides them on screens under 768 CSS pixels wide and on short landscape touch screens. The server also checks the browser's mobile client hint and phone user agent. Those signals are self-reported. They supplement the existing account permissions and cannot prove the physical device type. Technicians can continue to use inspection forms and published help on phones.

In Administration → Store Data, edit a label, input type, default, or dropdown choices and select the disk on that row. Inspector and other free-text fields can use Textbox, Checkbox, or Dropdown. Date fields can use Date or Dropdown, and City and State can use Textbox or Dropdown. Choices for dates and locations must meet the field’s existing validation. New inspections use configured defaults. Existing values and PDF source identities are preserved when a field type or choice changes.

## December 17, 2026 — Resolve review findings 1, 2, 6, 7, 8 and 9

Block address reassignment into retained accepted evidence. Bind explicit complete upload reviews to expiring server-owned previews. Reject edits without concurrency preconditions; preserve private browser drafts through conflicts and same-user reauthentication. Use 24-hour server sessions. Stop writing preview workbooks to disk and provide conservative legacy cleanup. Separate readiness from liveness and use readiness for deployment checks. These changes require refreshed clients; legacy create-with-upload is retired rather than retaining a validation bypass. Verify locally before production approval.

## December 15, 2026 — Friendly panel display names

Panel display names use `Panel Type - Store Number - City` across Panel, Points, linked NFPA 72 sections and PDF panel selection. Names follow saved type/location changes. Internal identifiers and original upload filenames remain unchanged for linking and audit, but are not displayed as panel names.


## December 15, 2026 — Remove duplicate NFPA equipment entry and return upload review to Panel

Model and Firmware are entered on Panel only. Hide the corresponding NFPA task inputs, reject duplicate writes, retain their existing task IDs/history, and resolve linked NFPA/PDF values from saved panel equipment. Preserve legacy unlinked answers. Remove Refresh NFPA 72; invalidate failed-load snapshots so polling recovers automatically. Return accepted Points List uploads to Panel and keep the Points selector enabled for a single uploaded list.


## December 15, 2026 — Compact buttons and panel-scoped NFPA 72

Prohibit full-width action buttons application-wide and record the lasting rule in AGENTS.md. Use the Store Data grid for Panel fields; remove Points Change Type. Save Type selections directly through panel settings. Add an autosaved Add NFPA 72 checkbox per panel. Store a stable form link in the panel configuration; unchecking hides the section but retains answers. Render an accordion under NFPA 72 with independent form identities and preserve legacy forms. Continue local Docker review before production deployment.


## December 15, 2026 — Panel equipment and matching Administration tabs

Add Panel between Points and Store Data. Keep 1–4 numbered slots with Type, Manufacturer, Model, Firmware, and one reviewed Points List per slot. Type choices use the existing shared Panel Types. Autosave equipment changes; reject stale panel snapshots and duplicate uploads. Project legacy lists without changing their identifiers or evidence. Block reductions that would remove saved details or a list; preserve legacy NFPA equipment task answers rather than guessing their panel. Administration begins with matching Points, Panel, Store Data, NFPA 72 and Compliance tabs; retain shared Users, PDF Templates and Help Administration tools. Verify in local Docker before production approval.


## December 11, 2026 — Compliance phone layout and save assessment

Show Compliance fields in a single left-aligned column, with descriptions above their controls and 44-pixel touch targets. Checkbox and dropdown decisions save on change; typed checklist values save on leaving the field or Enter. Store Data text saves on leaving the field. Keep inspection Save for pending edits and retries, and retain explicit commits for Points edits/review, new inspections, rename/type dialogs, PDF drafts/integrations and administration. Status/reasons and user toggles already save on change. No autosave or approval rules are changed.

## December 11, 2026 — Live dashboard search

Replace the existing-inspection dropdown and Open Inspection button with a live search. An empty search shows non-closed inspections; an entered query searches all inspections including Closed. Deleted records are always excluded. Match store number, city, and inspection start month/year without requiring Enter. Support month names/abbreviations and numeric month/year in either order. Keep sorting, name-link navigation, and live refresh, preserving the entered query. No production deployment until user approval.

## December 10, 2026 — Inline pending-time approval

Replace the second upload confirmation modal with centered Accept and Reject buttons above the Points table. Keep pending times visible in that table. Show the buttons only while pending times exist, including after reopening an inspection or receiving live updates; hide them after acceptance or rejection resolves all pending times. Ordinary Save still does not accept pending evidence.

## December 10, 2026 — Explicit upload result confirmation

After keeping or clearing times for an event upload, render pending times and open a second Accept/Reject modal with the exact pending matches being reviewed. Remove the two approval buttons from the Points header. Keep Review Pending Times in the inspection menu for deferred review. Ordinary Save must not accept pending evidence. Preserve existing accepted mappings, rejection audit records, and original uploads. Verify in local Docker only until production deployment is approved.

## December 10, 2026 — Inspection tabs for local review

Replace the four collapsible inspection sections with accessible Points, Store Data, NFPA 72, and Compliance tabs in that order. Preserve section IDs, controls, values, save behavior, and PDF readiness navigation; tabs hide content without recreating it. Default to Points for a different inspection and retain selection on same-inspection refreshes. Keep status, reasons, Save, and the menu visible above the tabs. No schema changes are needed. Build and verify in local Docker only; production deployment requires the user's approval after review.

## December 10, 2026 — Dashboard reasons and column order

Reorder the dashboard to Inspection Name, Assigned, Status, Reason, Start Date, Due Date. Render every saved reason as plain text separated by semicolons; sort Reason by that displayed text, with empty selections last in either direction. Use the existing reasons collection data and shared refresh. No API, schema, or inspection data changes are required.

## December 10, 2026 — Multiple inspection reasons

Add non-null `inspections.reasons_json` with an empty-array default through the existing additive SQLite/PostgreSQL migration. A dedicated authenticated endpoint validates the six Python-defined choices, rejects duplicates and stale edits, stores choices in canonical order, and audits before/after selections. The Reason checkbox dropdown saves each change and supports clearing all selections. Reasons are independent of progress status, processing, and export readiness; existing data and decision history remain intact.

## December 10, 2026 — Home inspection dashboard

Add a read-only table below Open Inspection, filtering out Closed progress status and deleted records. Assigned displays the existing `inspector_name`, exposed by the authorized inspection collection endpoint; no assignment schema or new permissions are introduced. All five columns sort in either direction, using ISO date ordering and blank values last. Name links use the existing inspection-opening flow. The current picker still includes Closed inspections. Shared refresh updates the dashboard without resetting sorting or an actively used picker. No schema migration or inspection data changes are required.

## December 10, 2026 — Retire Open and add Impeded

Remove Open from selectable statuses and add Impeded. Per the user's choice, new inspections default to Ready and existing Open values migrate to Ready. Preserve every other status and historical decision. Migration records each converted inspection with before/after values and the explicit system actor `system:status-options`; repeat startup does not duplicate those records. Update the PostgreSQL column default and application defaults. Existing SQLite column defaults are retained to avoid rebuilding customer tables; application inserts explicitly supply Ready. The Python API rejects Open on new status writes.

## December 10, 2026 — User-selected inspection status

Add a non-null `inspections.workflow_status` column with default Open for new and existing rows. Preserve the internal `status` column used for processing and soft deletion. All authenticated users can select Open, Closed, Ready, In Progress, or Return Visit Needed beside Rename Inspection. The dedicated status endpoint validates the Python-defined choices, rejects stale updates, and records before/after values with actor and time. Status saves immediately and participates in shared refresh. Closed is a progress label; existing editing, review, mapping, deletion, and export rules remain unchanged. Startup applies the additive migration on SQLite and PostgreSQL; no historical decisions or customer uploads are rewritten.

## 2026 10 28 P3 authoritative saved sources and deterministic readiness

Resolve PDF mappings from saved active configuration and authorized inspection records in independent read-only transactions (PostgreSQL repeatable read; explicit SQLite read transaction). Keep No/NA/zero/missing distinct, reject incompatible/stale inputs, require explicit panel scope and accepted event mappings, and preserve source/decision provenance. Count sources without approved classifications/results remain unavailable; never infer good counts from accepted timestamps or descriptions. Draft catalogs are admin-only diagnostics. Optional JSON mapping fields preserve older published hashes by hashing persisted payloads, without rewriting history. No database migration, existing route/UI change or deployment is included. See [P3 report](PDF_INTEGRATION_P3_REPORT.md).

## 2026 10 28 Opt-in P2 PDF integration persistence

Add strict schema-version-one contracts and separate optional ORM metadata for the two PDF integrations, versions, append-only form decisions/audit, artifact lifecycle and schema marker. The switch `INSPECTIONS_PDF_INTEGRATIONS_ENABLED` defaults to disabled and is independent of legacy template settings. Opted-in initialization is additive, transactional and tested against SQLite/PostgreSQL; published/sealed records are protected by database triggers. New artifact/decision parent references are validated, while actor IDs remain retained strings to preserve existing physical user deletion. Private files use ID-derived keys, no-replacement publication and hash checks. Optional initialization errors fail the new feature closed without blocking old app startup. No UI/routes/production deployment are added. See [P2 evidence and future migration policy](PDF_INTEGRATION_P2_REPORT.md).

## 2026 10 28 Complete explicit P1 feasibility gates

The diagnostic CLI now uses a resource-bounded Linux subprocess, retains exact original bytes and a source-to-output target manifest, and publishes only successful staged proofs. Native filling was compared with location overlays; the native name update coupled 3 selected NFPA and 2 Compliance occurrences, supporting the overlay choice. Actual Firefox PDF.js and Chromium PDFium checks cover all five included pages. Poppler is selected for future workspace previews; its production package is added when that functionality is introduced. Existing application behavior/schema/deployment remain unchanged. See [P1 report](PDF_INTEGRATION_P1_REPORT.md).

## 2026 10 28 Isolated PDF integration feasibility

The first PDF integration implementation batch adds offline inventory and always-watermarked diagnostic rendering tools under `integrations/`, generated synthetic PDF tests, and a disposable data-preservation/backup baseline. No existing application route, model, UI asset, or export helper is changed, and no new integration is enabled. Occurrence identities use the immutable original PDF fingerprint and location; diagnostic derivatives clear widget presets and use location-specific vector overlays in a fresh document. Production publication, signing policies, security/resource isolation, and final mapping remain later-phase requirements. See [technical/business decisions](PDF_INTEGRATION_DECISIONS.md) and [verification evidence](PDF_INTEGRATION_PART1_REPORT.md).

## 2026 09 18 Separate application

The inspection processor will be a new application and repository. The existing Work_Order project remains untouched.

## 2026 09 18 Deterministic first release

The first release will not require an AI API key. File parsing, validation, matching, and export will be deterministic and auditable.

## 2026 09 18 Optional AI boundary

AI will be added later through a provider interface for suggestions and exception assistance only. It will not be part of the authoritative data-processing path.

## 2026 09 18 Separate deployment resources

The new application will use separate service names, secrets, storage, database access, and deployment configuration on the same DigitalOcean server.

## 2026 09 18 Multiple panel point lists

An inspection may contain multiple Points Lists, one per security panel. Each list is categorized as Fire, Burglar, Combo, or Gas Station and is immutable after acceptance.

## 2026 09 18 Incremental event history

Event History uploads are cumulative. Successful point-to-time mappings are retained across uploads until all mappings are complete.

## 2026 09 18 Gated PDF export

The final PDF is not created until all results and mappings are complete. The filename includes store, city, state, category, and inspection date.


## October 28, 2026 — P4–P6 PDF administration and technician details

- Keep new administration and Form Details APIs separate from legacy template/draft/export routes. Final PDF preview/confirmation is P7; the new export actions remain disabled with this explanation.
- Publication requires the exact saved configuration's retained all-page diagnostic evidence and explicit per-target administrator verification. Mapping edits and catalog type/choice changes invalidate that evidence. Diagnostic documents cannot become completed inspection exports.
- Use resource-limited Linux workers for PDF parsing/raster/render operations and retain failed-intake originals privately with an immutable diagnostic. Resource limits do not constitute a filesystem/network sandbox. Unsupported normalized derivatives fail publication until verified support exists.
- Store scope decisions in the existing append-only PDF integration audit stream, retaining applicability hashes and all prior choices. No legacy schema or inspection mutations are needed.
- Compare saved fingerprints and serialize additional decisions per inspection. Return conflicts instead of silently replacing another device's answer. Overrides must identify and match the actual current source and include a reason.
- Preserve unsaved browser answers through polling/navigation; explicitly archive local drafts before reviewing changed definitions. Do not adopt incompatible earlier answers merely because IDs/labels match. Feature failures do not block existing entry or export actions.


## October 29, 2026 — P7 and deferred production defaults

The user explicitly requested adjustable scope/timezone/company settings and will establish defaults later. Prepare unpublished form candidates and keep both export integrations disabled until administrator review/publication. Do not copy presets into approved constants or manufacture business approvals. Confirmation acceptance is the consistent saved-data snapshot boundary; render only frozen values, with deterministic request IDs and recoverable pending-file/database separation. Historical final bytes remain immutable and hash-verified. See [P7 report](PDF_INTEGRATION_P7_REPORT.md).


## October 29, 2026 — Adjustable form candidates

Keep scope/categories, default IANA timezone, company/contact values and naming/signing policies configurable and initially unresolved. Scope installation to unpublished drafts. Use explicit identity bindings only at visually reconciled occurrences for the exact supplied hashes; derive no classifications/counts from device descriptions or timestamps. Use typed manual inputs for source gaps and preserve independent visual/functional and installed/tested-good fields. Date-only sources never inherit timezone/time semantics. Compact diagnostic vectors cover all declared choices without duplicating hundreds of large form pages. Business/physical-print approval remains the administrator’s deferred gate.
