# Alarm Inspection Processing Application

## Purpose

This online application turns alarm Points Lists and Event History files into reviewable, auditable Initiating Devices inspection reports. It is a separate application and deployment from the existing `Work_Order` system.

## Workflow

1. Enter the new inspection details, including an optional Due By date, and choose Save or Cancel. The app sets Start Date and End Date to the creation date (UTC). Both dates and Due By can be edited later under Store Data. Cancel discards the form without adding a record.
2. Configure 1–4 panels on the Panel tab, including their equipment details.
3. Select each panel’s Type and upload its Points List. The defaults are Fire, Burglar, Combo, and Gas Station; administrators can add more under Administration → Panel.
4. Parse the files and show a review modal before committing the inspection.
5. Edit descriptions, change each record between Accept and Review, and delete all remaining Review rows.
6. Explicitly approve the reviewed Points Lists. Loading a file is not approval.
7. Upload Event History repeatedly as testing proceeds. Review each upload: keep existing accepted times and add pending matches, explicitly clear this Points List’s accepted/pending times and use the upload, or reject the upload without changing results.
   After applying an upload, show pending times in the Points table with centered Accept/Reject buttons above it. Show these buttons only while pending times remain. Accept saves the reviewed pending times; Reject discards them while retaining accepted results and original uploads with an audit record. The main Save button does not accept pending evidence.
8. Retain successful point-to-time mappings across uploads until every required point is mapped.
9. Resolve missing, duplicate, conflicting, or malformed mappings.
10. Generate the final PDF only after all required results and mappings are complete.

Inspections can be deleted from Home or from an open inspection after explicit confirmation. Deleted inspections disappear from the active list and cannot be opened or edited. Original uploads, review decisions, and successful mappings remain stored for audit.

Every screen shares one Home link in the top left above the page title. The account menu opens with a left click or tap on the avatar.

Home includes a live search above the Inspection Dashboard. Search filters as the user types a store number, city, or inspection start month/year (month names, year, MM/YYYY, or YYYY-MM). Clearing search shows all non-closed inspections. With search text entered, matches include closed inspections; deleted inspections are always excluded. Columns are ordered Inspection Name, Assigned (the saved Inspector value), Status, Reason, Start Date, and Due Date. Reason shows all selected reasons separated by semicolons, or a dash when none are selected. Each column header toggles ascending/descending sorting; the default is earliest Due Date first, with blank values last. Inspection names open the corresponding inspection. The dashboard refreshes shared saved changes while retaining its search and sort selection. The former inspection picker and Open Inspection button are removed; open an inspection through its name in the table.

Administrators can use Rename Inspection in the inspection hamburger menu to save a custom name (1–200 characters). Custom names persist across Store Data edits and are shared with all users. Renames require administrator authorization and record the previous/new names, actor, and time.

All signed-in users can set Status beside the inspection title: Closed, Ready, In Progress, Return Visit Needed, or Impeded. New inspections default to Ready; existing Open statuses migrate to Ready. Changes save immediately, synchronize across devices, and retain the previous/new status, actor, and time in the audit history. This progress label is separate from internal processing/deletion status and does not approve data, lock editing, or bypass PDF readiness checks.

Reason beside Status is a checkbox dropdown allowing any combination of Return with Paperwork, Parts/Repairs Needed, Unable to Find Point(s), Point Not Accessible, Sr. Tech Needed, and Missing Signals. Selections save immediately and synchronize across devices. New and existing inspections start with no reasons. Clearing all reasons is allowed; reasons remain independent of Status and PDF readiness. Every change retains the previous/new choices, actor, and time in the audit history.

By default, inspection names use `{store number}-{City}-{ST}-{MM-YYYY}`, based on the inspection Start Date. The application generates the name for new and existing inspections and updates it when store number, city, state, or Start Date changes. New inspections require City and a two-letter State. Existing locations are extracted conservatively from their saved addresses; missing or ambiguous locations require correction. This naming convention does not change the final PDF filename format below.

Administration starts with Points, Panel, Store Data, NFPA 72, and Compliance tabs, followed by Users, PDF Templates, and Help Administration. Panel contains the shared Panel Types configuration; each data tab contains its matching fields. Points contains compact, vertically centered rows for Points Lists & Events help settings. Administration omits repeated Points, Panel Types and User List titles. The data tabs place Fields directly to the left of Show inactive tasks on a shared toolbar. Each user has an administrator-assigned User ID separate from their required email address. User IDs are unique without regard to case. The pencil unlocks a row for editing. The disk saves changes to User ID, Email, Admin and Status together and locks the row again. Click the pencil again or press Escape to cancel. The signed-in user label and avatar use the custom User ID, with email retained separately in administration. Existing users initially keep their former email login as their User ID. Reset Password restores the configured default password, ends active sessions, and requires a password change at the next login. After signing in, required resets ask only for the new password and confirmation; users do not need to re-enter the old password. Completing a reset ends other sessions. Active users can sign in. Suspended and Archive revoke sessions and block login until reactivated. Previously locked users appear as Suspended. Saving Delete requires explicit confirmation and removes the account and sessions while preserving inspection history. Administrators cannot deactivate or delete themselves or remove their own administrator access. The user table has separate User ID, Email, Admin, Status, and Actions columns and horizontal scrolling on small screens. Panel types are shared, persisted choices; only administrators can add them. Names are limited to 40 characters and duplicates are rejected regardless of capitalization or extra spaces. Existing Points List categories remain intact.

Application form fields use a consistent inline `Label: Data` layout, including Store Data, creation dialogs, administration, and PDF fields. Checkbox choices sit to the right of the task description. In Administration → Compliance, click the choice count to expand a dropdown field. Selecting Dropdown on a new task opens the editor automatically. The disk icon matches Users and activates when there are unsaved changes. Save commits the field, its choices and its default together.

The shared dropdown editor supports numbered choices, arrow controls and Alt+Up/Down for ordering. Enter moves to the next choice or adds one at the end. Administrators can undo removals before saving. Renaming or moving a choice keeps its default selection. Removing the default clears it. Blank or duplicate choices block saving. Existing answers and historical choice snapshots are retained.

The inspection form uses tabs in this order: Points, Panel, Store Data, NFPA 72, Compliance. Tab labels serve as titles; do not repeat section titles inside the tabs. Completion counts remain within their respective tabs. Points is selected when opening a different inspection. Switching tabs retains field values and unsaved point edits, and refreshes within the same inspection preserve the selected tab. PDF readiness links reveal the relevant tab. Store Data and NFPA 72 use a compact three-column desktop grid, reducing to two or one column on smaller screens. Compliance uses one left-aligned column at every width, with controls to the right of their labels, 2 pixels between rows and touch targets at least 44 pixels high. The eleven native Store Data fields appear in Administration alongside custom fields, with editable labels, drag order and new-inspection defaults while their types and validation stay fixed. Built-in defaults prefill only the creation form; existing inspection properties and PDF source identities are retained. Custom Store Data fields, NFPA 72 and Compliance share the typed field/decision system; administrators add fields within the matching collapsible Data Sections group. Model and Firmware are entered only on Panel; the former NFPA inputs are retained internally for mapping/history compatibility and resolve from the linked panel. Existing IDs and answers survive section moves, and new fields in all three sections automatically become integration sources. The inspection hamburger menu has one Download PDF action for Initiating Devices, NFPA 72, and Compliance, including the former Export Form Details tools. Administrators manage shared checklist tasks under the matching Administration tab, with an Add Task button per group, editable rows, drag ordering within each section, save/delete icons, typed defaults, active status, and an input type: Checkbox, Textbox, or Dropdown. Dropdown choices can be added and removed in administration. Existing selected choices remain visible if removed from the current list, and type changes preserve prior answers in history. Each inspection keeps its own checklist values and completion decisions, including the user, timestamp, task text, input type, and dropdown choices at the time of entry. Checkbox changes and dropdown selections save immediately; textbox values save on leaving the field, pressing Enter, or using the inspection Save button. Values synchronize across devices while unsaved local edits remain private. Checkbox tasks show three boxes: Yes, No, and NA, with at most one selected. Any selection counts as answered; deselecting it clears the answer. Existing checked answers display as Yes and existing unchecked answers stay unanswered. This applies to existing and new tasks and inspections without rewriting decision history. New tasks appear on existing and new inspections; deactivating a task retains earlier decisions. Task defaults apply only when there is no recorded answer. Checkbox defaults select Yes, No, NA, or None; dropdown defaults select a configured choice; textbox defaults contain text. Recorded answers, including explicitly cleared answers and incompatible historical types, always take precedence. Changing a default changes only unanswered tasks; reads do not fabricate technician decisions. PDF sources use the same effective values. PDF-only defaults remain separate and do not change inspection defaults. Deleting a field deactivates it while retaining its definition and answer history; Show inactive tasks allows reactivation.

Panel Type is maintained only through the dropdown on the Panel tab. Selecting a different Type saves immediately and updates the associated Points List and NFPA 72 form, with an audit record. There is no Change Type button on Points. Original uploads, points, and accepted/pending event mappings are preserved. Future exports use the saved category; stale category edits are rejected.

Accepted Points Edit mode includes a blank bottom row with a + button. Clicking + saves a new accepted point to the selected Points List, validates its address and description, and records the actor and addition in the audit history. Location and Test Result may be supplied; incomplete results still block final export. Other unsaved row edits are preserved.

Accepted Points rows have a red X in Edit mode. Clicking it opens a confirmation modal; Cancel leaves the row unchanged. Confirmed deletion removes the row from the working list and future exports while retaining the original decision, uploads, event evidence, and an audit record of who deleted it and when. Other unsaved row edits remain intact.

The far-left Points List column shows a green check only for a saved, accepted test time. Pending times and unsaved edits do not create a check. The indicator stays visible during horizontal scrolling on phones, updates with shared saved results, and is omitted from browser printing and PDF reports.

The Points List table has its own horizontal scroll area, including in Edit mode, so the Test Result column and its full input remain reachable on narrow screens.

Saved shared state refreshes across active devices approximately every three seconds, including inspection details, Device Type highlights, points, checklist decisions, administration, and PDF drafts. Unsaved local edits remain private and are preserved during refresh. Pending Event History matches are shared evidence and still require explicit acceptance. Hidden browser tabs catch up when reopened; interrupted connections retry automatically.

## Managed PDF templates

Administrators manage NFPA 72 and Compliance under Administration → PDF Templates. Upload a blank fillable PDF (up to 40 MB), choose a retained draft or published version, and download its original. Originals live in the persistent private uploads volume, not the application container. Uploading a replacement creates a draft and leaves the published version, mappings, inspection answers and export history intact. NFPA 72 currently exports pages 1–4; Compliance exports page 1.

For field-entered information, administrators add typed fields and editable defaults in Data Sections, then connect them to PDF fields. A PDF default without a mapping is fixed output; with a mapping it is a fallback for an empty saved answer. Required before export is available in the normal mapping screen. Save integration explicitly validates and publishes a new immutable version for technician preview and download. Technician answers are saved per inspection. New named form types, scanned-PDF field placement, digital signatures and offline use are not part of this release.

## Points List rules

The original specification requires support for XLS, XLSX, and PDF source files with layout variation. The parser must identify point and description columns by headers/content rather than fixed letters, handle blank columns, combine descriptions rendered across multiple rows, reject unassigned and placeholder rows, and reject point addresses outside 1 through 255.

Accepted and Review decisions must be visible to the technician. Descriptions are editable. The original source file must be retained for audit, while approved decisions become the working dataset. Corrections after approval require an explicit replacement or versioning action.

Device Type cells toggle between white and very light green on double-click (or Enter/Space while focused). Highlights save automatically per accepted point and persist when reopening the inspection; they do not change review status or test results. After a successful Event History upload, a marked cell turns light yellow when it has neither a pending nor an accepted event time. A later matching upload restores green; accepted times keep their green status. Pending evidence accumulates across uploads and devices without automatically accepting results. Clear Signals explicitly clears accepted test results and resets all Device Type highlights to uncolored for the selected Points List, retaining prior results and highlight states in the audit history.

## Event History rules

Event History uploads are cumulative evidence batches. Keep event types `A` and `T`, normalize point addresses, and select the first qualifying timestamp for each approved point. Never silently replace a successful mapping. Later uploads may fill previously unmapped points.

## Output

The final output is an Initiating Devices PDF. It must not be created while any required result, mapping, location, description, or exception remains unresolved.

Final Initiating Devices exports use saved, accepted points and accepted test times
for the explicitly selected panel. Request data cannot substitute or omit points.
Ordinary table saves preserve accepted mappings and their evidence; correcting an
accepted test time requires explicitly clearing saved dates first. Clearing results,
editing accepted points, accepting event times, and deleting panels record the user,
time, and prior data in an append-only audit table. Deleted panels are hidden while
their source files, decisions, and mappings remain stored.

Filename format:

```text
{store#}-{city},{state}-Initiating Devices-{category}-MM-DD-YY.pdf
```

If an inspection contains multiple categories, export behavior must be explicit; the application must not guess.

## AI boundary

The first release must work without an AI API key. Parsing, validation, matching, approval, and export gating are deterministic and authoritative. Future AI support may suggest descriptions, locations, column mappings, or explanations for exceptions, but it must never silently change point addresses, timestamps, approvals, or export eligibility.

## Technical and deployment boundary

The application uses FastAPI, PostgreSQL, persistent private file storage, and Docker Compose. It is deployed as a separate `inspections` project on the same DigitalOcean server as `Work_Order`, with optional HTTPS at `inspections.securitybuildingcontrols.com` through its own Caddy service on port 443. The temporary HTTP port 18080 can be restricted to loopback after HTTPS verification. It must not reuse the existing application's database, volumes, environment files, containers, ports, or deployment directory.

## Current implementation and remaining work

The prototype includes inspection intake, multiple categorized Points List uploads, an XLSX preview parser, review UI, PostgreSQL metadata, repeated Event History upload storage, health checks, and isolated deployment files.

Before production use, complete and test approval-state transitions, review every uploaded Points List, correct continuation-row parsing, move UI code out of inline scripts, add authentication and upload validation, use persistent file storage, add XLS/PDF adapters, implement cumulative Event History mapping, add database migrations, and implement gated PDF generation.

The original requirements are documented in `inspection spec.docx`; this description incorporates that document and all scope decisions made afterward.


## Multiple NFPA 72 forms and field help (November 25, 2026)

An inspection can have multiple NFPA 72 forms. Add NFPA 72 on each panel creates its collapsible data collection section when checked; panel Type is maintained through the Panel tab dropdown. Unchecking retains answers and rechecking restores the same form. A type change does not create a second form. Existing standalone NFPA forms and original answers remain accessible. Store Data and Compliance stay shared, while NFPA checklist answers, embedded PDF draft values, additional Form Details, preview readiness and final export history are scoped to the selected form. Named-form downloads include the form name/type and an identifier to distinguish outputs. Adding or changing a form records the actor and prior metadata.

Administration → Help Administration lists native and custom inspection fields by Store Data, NFPA 72 and Compliance, plus Points Lists & Events inputs. Each row has an activation checkbox and Configure help action. Administrators can save plain-text instructions, multiple pictures and one video. Uploads accept PNG/JPEG/WebP pictures and MP4/WebM video, up to 50 MB each and 20 attachments per field. Help buttons open an accessible, scrollable dialog with responsive pictures and inline video controls. Closing returns to the same inspection without clearing its inputs. Help is shared across inspections and restricted to signed-in users; only administrators can edit it. Changes use revision checks to prevent overwriting another administrator's update. Media removed from an entry remains privately stored.

Store Data includes optional Manager Name and Store Phone Number fields. They save on leaving the field, synchronize across devices, and remain available for PDF mappings. Phone numbers retain punctuation, country codes and extensions. Existing inspections start with blank contact fields.

## Panel equipment and Points Lists

The Panel tab has Number of panels in store (1–4), defaulting to one, and a collapsible section for each panel. Each has Type (from Administration → Panel), Manufacturer, Model, and Firmware. Changes save on selection or leaving a text field; Save retries pending edits. Each panel has one Points List upload slot, with the existing preview, description editing, Accept/Review decisions, bulk Review deletion and explicit Save Decisions workflow. Uploads cannot silently replace an existing list. The general Add New Points List menu option is removed; use Upload Points List within its panel. Uploaded lists open from the panel or the Points tab selector.

Existing Points Lists are projected into stable panel slots in accepted-time order without changing their original files, decisions, or event evidence. Equipment details start blank; existing NFPA task answers are preserved independently. Reducing the count requires trailing panels to have no details or uploaded list; delete a list only with the existing explicit confirmation. Existing inspections with more than four legacy lists retain all lists and remain viewable, but must resolve surplus panels before changing the panel configuration. Panel changes reject stale updates and retain before/after audit records. The storage migration only adds a default-empty JSON column to inspections. Production deployment remains subject to local review approval.

## Compact controls and panel NFPA 72 sections

Full-width or screen-spanning action buttons are forbidden on every screen, including phone layouts, dialogs and Administration. Buttons size to their labels and do not stretch in flex/grid containers. Panel equipment fields use the same compact inline Label: Data grid as Store Data.

Each panel has Add NFPA 72. Checking it saves immediately and creates a stable, panel-specific NFPA form. The NFPA 72 tab presents collapsible sections named for their panel and current Type. Expanding a section selects its independent saved checklist/PDF data; collapsing preserves its edits. Unchecking hides the section without deleting its form or answers; rechecking restores the same form. Existing standalone forms and original saved answers remain accessible. Type changes are made on Panel only. Panel-linked forms are never reassigned or recreated by toggling the checkbox.

After Save Decisions accepts a Points List upload, the app returns to the Panel tab. The uploaded list remains selected and can be opened through Points; its selector is enabled even with one list. NFPA 72 has no manual Refresh button and updates automatically. Duplicate Panel Model/Firmware task inputs are hidden; linked forms and existing PDF mappings resolve those values from saved panel equipment, while prior answers remain stored.


Panel display names use `Panel Type - Store Number - City` across Panel, Points, linked NFPA 72 sections and PDF panel selection. Names follow saved type/location changes. Internal identifiers and original upload filenames remain unchanged for linking and audit, but are not displayed as panel names.


## Review integrity and operational checks (December 17, 2026)

Points uploads require a server-owned preview ID bound to the signed-in user, file SHA-256 and panel Type. Previews expire after 24 hours, hold parsed rows in the database, and do not retain temporary workbook copies. Every source row must be explicitly accepted or deleted, including bulk-deleted Review rows; internal source-row identities are never displayed. Commit validates addresses, descriptions and duplicates, consumes the preview atomically, and retains the source file and complete review in the audit. The obsolete create-with-upload endpoint returns 410; create a blank inspection and upload through its panels.

Store Data and accepted-point edits require expected saved values; checklist answers require the returned revision, including the current field definition. Missing preconditions are rejected, conflicting writes return 409, and browser drafts remain private until reconciled. Address changes cannot reuse retained accepted evidence from another device. Existing evidence is not rewritten by this change.

Sessions expire 24 hours after sign-in. Signing back in as the same user resumes the current screen and its in-memory drafts. Reloading or closing the browser still loses unsaved drafts; drafts are not placed in persistent browser storage.

`/health` checks process liveness. `/ready` checks database connectivity and writable upload storage with a two-second response deadline and bounded worker concurrency. Production Compose uses `/ready`. Preview metadata expires and is pruned on subsequent preview creation. Legacy temporary preview copies can be examined with `python -m alarm_inspection.preview_cleanup`; `--apply` removes only unreferenced root-level preview files older than seven days, preserving referenced files, recent files and symlinks.
