# Processing Rules

These rules are the executable interpretation of the inspection specification. Implement them as tested functions, not as prompts.

## Points Lists

1. Detect the point and text columns using header aliases and sampled values.
2. Ignore blank columns between source columns without depending on their letters.
3. Identify a valid point address from values such as `Point 2`, `P2`, or `PT 2`, allowing spaces.
4. Normalize the address to an integer from 1 through 255.
5. Reject rows containing `unassigned`, placeholder point text, a dash-only text value, or an address outside 1 through 255.
6. When text is wrapped across following rows, append continuation text to the preceding valid point until the next point or structural boundary.
7. Keep only the normalized point address and point text for the point-processing output.
8. Preserve raw values and a decision reason in the audit record.
9. Store each uploaded Points List as a separate panel source with category `Fire`, `Burglar`, `Combo`, or `Gas Station`.
10. Once accepted, do not silently replace or mutate a Points List. Explicit category corrections use a configured panel type and retain an audit record of actor, time, and old/new types without altering uploads, points, or event mappings. Reject stale category changes.
11. Loading is not approval. Require explicit technician approval after the parsed preview is reviewed.
12. After approval, a technician may delete an individual row from Edit mode only after explicit modal confirmation. Mark the row deleted and record the actor, time, and prior row data; retain the original upload, decision, and event mappings. Deleted rows are excluded from the working list and reports, and stale saves cannot restore them.

13. Edit mode provides a blank bottom row with an explicit + action to add an accepted point. Validate the address (1–255), nonempty description, duplicate addresses, and any supplied timestamp on the server. Audit the addition and any manual result. Retained accepted mappings must not be silently reused for a deleted address.

## Initiating Devices

- Create one device row for each accepted point.
- Map point text to Device Type using explicit configurable rules.
- Apply deterministic location rules where the description is known, such as RX Motion to Pharmacy.
- Leave location blank and create a review item when no rule applies.
- Never infer a location silently.

## Event History

1. Detect time, point address, description, and event-type fields by header aliases and content.
2. Retain only event types `A` and `T` in the first release.
3. Normalize point addresses using the same function used for Points List records.
4. Parse timestamps with an explicit timezone configured for the inspection.
5. Select the earliest qualifying timestamp for each point.
6. Preserve all candidate events in the audit trail.
7. Flag malformed timestamps, missing addresses, duplicate point definitions, and points without a qualifying event.
8. Treat every Event History upload as an additional evidence batch.
9. The upload review stages the original file without changing times. Reject retains the original and an audit decision without applying its matches. Clear-and-use requires explicit confirmation, audits previous accepted and pending times for the selected Points List, and stages the new matches for separate acceptance.
10. Keep prior successful mappings. A later batch may fill an unmapped point but must not replace a successful mapping without an explicit correction action and audit entry.

11. Reject Signals explicitly discards the reviewed pending matches for the selected Points List. Preserve accepted mappings and source uploads, audit rejected timestamps and their sources, reject stale choices, and update missing-signal highlights.

## Completion and PDF export

- The inspection is export-ready only when every accepted initiating-device point has a valid result and required manual mappings are complete.
- If any point is unmapped, missing a qualifying event, or awaiting review, block PDF creation and show the exact exceptions.
- Sanitize store number, city, and state before constructing the filename.

## Open decisions to confirm with sample files

- Exact customer output template and whether Excel, PDF, or both are required.
- Whether event type meanings vary by customer.
- Tie-breaking when two qualifying events have the same timestamp.
- Whether PDF input is text-based or scanned and therefore requires OCR.
- Complete list of device-type and location rules.
