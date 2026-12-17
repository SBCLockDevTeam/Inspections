from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import Body, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel, StrictBool, StrictStr

from alarm_inspection.api.conflicts import lock_inspection, check_expected
from alarm_inspection.api.audit import record_decision
from alarm_inspection.api.review_integrity import approve_preview
from alarm_inspection.api.common import as_bool, ensure_inspection_upload_dir, format_event_date, parse_saved_timestamp
from alarm_inspection.domain.points import normalize_point
from alarm_inspection.domain.panels import inspection_panels, empty_panel
from alarm_inspection.api.routers.inspection_panels import active_lists
from alarm_inspection.api.panel_types import resolve_panel_type
from alarm_inspection.storage import (
    Inspection,
    NfpaForm,
    PointList,
    PointListDecision,
    PointListEventDate,
    PointListPendingEventDate,
    SourceFile,
)


class DeviceHighlightUpdate(BaseModel):
    highlighted: StrictBool


class PointDeletion(BaseModel):
    confirmed: StrictBool


class PanelCategoryUpdate(BaseModel):
    category: StrictStr
    expected_category: StrictStr


def register_point_workflow_routes(router, store) -> None:
    @router.patch("/{inspection_id}/point-lists/{point_list_id}/category")
    def change_panel_category(inspection_id: str, point_list_id: str,
                              request: Request, payload: PanelCategoryUpdate) -> dict:
        with store.begin() as session:
            inspection = session.query(Inspection).filter_by(id=inspection_id).with_for_update().first()
            panel = session.query(PointList).filter_by(
                id=point_list_id, inspection_id=inspection_id, deleted_at=None,
            ).with_for_update().first()
            if inspection is None or inspection.status == "deleted" or panel is None:
                raise HTTPException(status_code=404, detail="Points List not found.")
            if panel.category != payload.expected_category:
                raise HTTPException(status_code=409, detail="The type changed on another device. Close and reopen Change Type.")
            try:
                category = resolve_panel_type(session, payload.category)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            if category != panel.category:
                record_decision(session, request, inspection_id, point_list_id, "panel_category_changed",
                                {"before": panel.category, "after": category})
                panel.category = category
                for configured in json.loads(inspection.panels_json or '[]'):
                    if configured.get('point_list_id') == point_list_id and configured.get('nfpa_form_id'):
                        form = session.get(NfpaForm, configured['nfpa_form_id'])
                        if form is not None and form.inspection_id == inspection_id:
                            form.category = category
        return {"point_list_id": point_list_id, "category": category, "status": "saved"}

    @router.delete("/{inspection_id}/point-lists/{point_list_id}/points/{point_id}")
    def delete_accepted_point(inspection_id: str, point_list_id: str, point_id: str,
                              request: Request, payload: PointDeletion) -> dict:
        if not payload.confirmed:
            raise HTTPException(status_code=400, detail="Confirm row deletion first.")
        with store.begin() as session:
            inspection = session.query(Inspection).filter_by(id=inspection_id).with_for_update().first()
            panel = session.query(PointList).filter_by(
                id=point_list_id, inspection_id=inspection_id, deleted_at=None,
            ).with_for_update().first()
            point = session.query(PointListDecision).filter_by(
                id=point_id, inspection_id=inspection_id, point_list_id=point_list_id,
                accepted=True, deleted=False,
            ).first()
            if inspection is None or inspection.status == "deleted" or panel is None or point is None:
                raise HTTPException(status_code=404, detail="Accepted point not found.")
            record_decision(session, request, inspection_id, point_list_id, "point_deleted", {
                "point_id": point.id, "address": point.address, "text": point.text,
                "location": point.location, "accepted": point.accepted,
                "reason": point.reason, "device_highlighted": point.device_highlighted,
            })
            # Retain the original decision and all accepted/pending evidence for audit.
            point.deleted = True
        return {"id": point_id, "status": "deleted"}

    @router.patch("/{inspection_id}/point-lists/{point_list_id}/points/{point_id}/highlight")
    def highlight_device(inspection_id: str, point_list_id: str, point_id: str, payload: DeviceHighlightUpdate) -> dict:
        with store.begin() as session:
            inspection = session.get(Inspection, inspection_id)
            point_list = session.get(PointList, point_list_id)
            point = session.get(PointListDecision, point_id)
            if (inspection is None or inspection.status == "deleted"
                    or point_list is None or point_list.deleted_at is not None or point_list.inspection_id != inspection_id
                    or point is None or point.inspection_id != inspection_id
                    or point.point_list_id != point_list_id or not point.accepted or point.deleted):
                raise HTTPException(status_code=404, detail="Accepted point not found.")
            point.device_highlighted = payload.highlighted
            point.device_event_missing = False
        return {"id": point_id, "device_highlighted": payload.highlighted}

    @router.post("/{inspection_id}/point-lists")
    async def add_point_list_to_inspection(
        inspection_id: str,
        request: Request,
        point_list_category: str = Form(...),
        panel_number: int | None = Form(default=None),
        points_file: UploadFile = File(...),
        point_decisions: str = Form("[]"),
        preview_id: str = Form(...),
    ) -> dict:
        filename = Path(points_file.filename or "points.xlsx").name
        if not filename.lower().endswith(".xlsx"):
            return {"error": "The first parser supports XLSX files; PDF and legacy XLS need a separate adapter."}

        try:
            decisions_to_store = json.loads(point_decisions)
        except json.JSONDecodeError:
            decisions_to_store = []

        if not isinstance(decisions_to_store, list) or not decisions_to_store:
            return {"error": "Review decisions are required before adding a Points List."}
        if any(not isinstance(item, dict) for item in decisions_to_store):
            raise HTTPException(422, "Invalid review decisions.")
        if any(
            as_bool(item.get("accepted"), default=False) is False and as_bool(item.get("deleted"), default=False) is False
            for item in decisions_to_store
        ):
            return {"error": "All Review rows must be accepted or deleted before finishing the review."}

        content = await points_file.read()
        if not content:
            return {"error": "Uploaded Points List file was empty."}

        with store.begin() as session:
            inspection = session.query(Inspection).filter_by(id=inspection_id).with_for_update().first()
            if inspection is None or inspection.status == 'deleted':
                raise HTTPException(404, 'Inspection not found.')
            panels = inspection_panels(inspection, active_lists(session, inspection_id))
            if panel_number is None:
                # Compatibility with older clients: allocate only an unused slot.
                slot = next((i for i, panel in enumerate(panels) if not panel['point_list_id']), len(panels))
                if slot == len(panels):
                    if len(panels) >= 4:
                        raise HTTPException(409, 'All four panels already have a Points List.')
                    panels.append(empty_panel())
            else:
                slot = panel_number - 1
                if not 0 <= slot < len(panels) or slot >= 4:
                    raise HTTPException(422, 'Choose a configured panel from the Panel tab.')
                if panels[slot]['point_list_id']:
                    raise HTTPException(409, 'This panel already has a Points List. Accepted data cannot be replaced.')
                if panels[slot]['category'] != point_list_category:
                    raise HTTPException(409, 'The panel Type changed. Review the upload again with its current Type.')

            try:
                point_list_category = resolve_panel_type(session, point_list_category)
            except ValueError as exc:
                return {"error": str(exc)}
            approval = approve_preview(session, request.state.current_user.id, preview_id,
                                       point_list_category, content, decisions_to_store)
            target_dir = ensure_inspection_upload_dir(inspection_id)
            stamped = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
            stored_name = f"{stamped}-{uuid4()}-{filename}"
            destination = target_dir / stored_name
            destination.write_bytes(content)

            session.add(
                SourceFile(
                    id=str(uuid4()),
                    inspection_id=inspection_id,
                    filename=stored_name,
                    path=str(destination),
                    kind="points_list",
                )
            )

            point_list_id = str(uuid4())
            panels[slot]['point_list_id'] = point_list_id
            panels[slot]['category'] = point_list_category
            inspection.panels_json = json.dumps(panels)
            record_decision(session, request, inspection_id, point_list_id, 'panel_points_uploaded',
                            {'panel_number': slot + 1, 'filename': stored_name, 'category': point_list_category, **approval})
            now = datetime.now(timezone.utc)
            session.add(
                PointList(
                    id=point_list_id,
                    inspection_id=inspection_id,
                    category=point_list_category,
                    filename=stored_name,
                    path=str(destination),
                    accepted_at=now,
                )
            )

            for decision in decisions_to_store:
                session.add(
                    PointListDecision(
                        id=str(uuid4()),
                        inspection_id=inspection_id,
                        point_list_id=point_list_id,
                        address=decision.get("address"),
                        text=decision.get("text", ""),
                        location=str(decision.get("location") or ""),
                        accepted=as_bool(decision.get("accepted"), default=False),
                        deleted=as_bool(decision.get("deleted"), default=False),
                        reason=decision.get("reason", "technician review"),
                    )
                )

        return {
            "inspection_id": inspection_id,
            "point_list_id": point_list_id,
            "filename": stored_name,
            "accepted_points": sum(1 for d in decisions_to_store if as_bool(d.get("accepted"), default=False)),
            "status": "saved",
        }

    @router.delete("/{inspection_id}/point-lists/{point_list_id}")
    def delete_point_list_from_inspection(inspection_id: str, point_list_id: str, request: Request) -> dict:
        with store.begin() as session:
            inspection = session.query(Inspection).filter_by(id=inspection_id).with_for_update().first()
            if inspection is None or inspection.status == "deleted":
                raise HTTPException(404, "Inspection not found.")
            point_list = session.query(PointList).filter(
                PointList.inspection_id == inspection_id, PointList.id == point_list_id,
                PointList.deleted_at.is_(None),
            ).with_for_update().first()
            if point_list is None:
                raise HTTPException(status_code=404, detail="Points List not found.")
            point_list.deleted_at = datetime.now(timezone.utc)
            point_list.deleted_by = request.state.current_user.id
            record_decision(session, request, inspection_id, point_list_id, "panel_deleted",
                            {"filename": point_list.filename, "category": point_list.category})

        return {"inspection_id": inspection_id, "point_list_id": point_list_id, "status": "deleted"}

    @router.post("/{inspection_id}/point-lists/{point_list_id}/points")
    def add_accepted_point(inspection_id: str, point_list_id: str,
                           request: Request, payload: dict = Body(default={})) -> dict:
        address = normalize_point(payload.get("address"))
        text = str(payload.get("text") or "").strip()
        location = str(payload.get("location") or "").strip()
        raw_timestamp = str(payload.get("event_date") or "").strip()
        timestamp = parse_saved_timestamp(raw_timestamp) if raw_timestamp else None
        if address is None or not 1 <= address <= 255:
            raise HTTPException(status_code=400, detail="Point addresses must be between 1 and 255.")
        if not text or len(text) > 500 or len(location) > 500:
            raise HTTPException(status_code=400, detail="Device Type is required; Device Type and Location must be at most 500 characters.")
        if raw_timestamp and timestamp is None:
            raise HTTPException(status_code=400, detail="Invalid test timestamp.")
        with store.begin() as session:
            inspection = session.query(Inspection).filter_by(id=inspection_id).with_for_update().first()
            panel = session.query(PointList).filter_by(
                id=point_list_id, inspection_id=inspection_id, deleted_at=None,
            ).with_for_update().first()
            if inspection is None or inspection.status == "deleted" or panel is None:
                raise HTTPException(status_code=404, detail="Points List not found.")
            if session.query(PointListDecision).filter_by(
                point_list_id=point_list_id, address=address, deleted=False,
            ).first():
                raise HTTPException(status_code=409, detail="This point address already exists in the Points List.")
            if session.query(PointListEventDate).filter_by(point_list_id=point_list_id, point_address=address).first():
                raise HTTPException(status_code=409, detail="This address has retained accepted results. Clear signals explicitly before reusing it.")
            point_id = str(uuid4())
            session.add(PointListDecision(
                id=point_id, inspection_id=inspection_id, point_list_id=point_list_id,
                address=address, text=text, location=location, accepted=True,
                reason="manually added by technician",
            ))
            record_decision(session, request, inspection_id, point_list_id, "point_added", {
                "point_id": point_id, "address": address, "text": text, "location": location,
            })
            if timestamp is not None:
                session.add(PointListEventDate(
                    id=str(uuid4()), inspection_id=inspection_id, point_list_id=point_list_id,
                    point_address=address, event_timestamp=timestamp, source_filename="accepted_points_table",
                ))
                record_decision(session, request, inspection_id, point_list_id, "manual_event_accepted",
                                {"point": address, "timestamp": timestamp, "source_filename": "accepted_points_table"})
                session.query(PointListPendingEventDate).filter_by(
                    point_list_id=point_list_id, point_address=address,
                ).delete(synchronize_session=False)
        return {"id": point_id, "address": address, "text": text, "location": location,
                "event_date": format_event_date(timestamp) or "",
                "device_highlighted": False, "device_event_missing": False}

    @router.post("/{inspection_id}/accepted-points/save")
    def save_accepted_points(inspection_id: str, request: Request, payload: dict = Body(default={})) -> dict:
        point_list_id = str(payload.get("point_list_id") or "").strip()
        rows = payload.get("rows", [])
        if not point_list_id or not isinstance(rows, list):
            raise HTTPException(status_code=400, detail="point_list_id and a rows list are required.")
        updated_rows = saved_event_dates = ignored_rows = 0
        with store.begin() as session:
            lock_inspection(session, inspection_id)
            panel = session.query(PointList).filter(
                PointList.inspection_id == inspection_id, PointList.id == point_list_id,
                PointList.deleted_at.is_(None),
            ).with_for_update().first()
            if panel is None:
                raise HTTPException(status_code=404, detail="Selected Points List was not found for this inspection.")
            decisions = session.query(PointListDecision).filter_by(
                inspection_id=inspection_id, point_list_id=point_list_id, accepted=True, deleted=False,
            ).all()
            decisions_by_id = {item.id: item for item in decisions}
            mappings = {item.point_address: item for item in session.query(PointListEventDate).filter_by(
                inspection_id=inspection_id, point_list_id=point_list_id,
            ).all()}
            for row in rows:
                if not isinstance(row, dict):
                    raise HTTPException(422, 'Invalid point edit.')
                if row.get('id') not in decisions_by_id:
                    raise HTTPException(409, 'A point was deleted or changed. Reload the Points List before saving.')
                decision = decisions_by_id[row["id"]]
                changed = {key: getattr(decision, key) for key in ('address', 'text', 'location') if key in row}
                if 'event_date' in row:
                    changed['event_date'] = format_event_date(mappings[decision.address].event_timestamp) if decision.address in mappings else ''
                check_expected(row.get('expected'), changed)
                before = {"address": decision.address, "text": decision.text, "location": decision.location}
                address = normalize_point(row.get("address", decision.address))
                if address is None or not 1 <= address <= 255:
                    raise HTTPException(status_code=400, detail="Point addresses must be between 1 and 255.")
                if address != decision.address and (decision.address in mappings or address in mappings):
                    raise HTTPException(status_code=409, detail="Clear accepted test results explicitly before changing a mapped point address.")
                decision.address = address
                if "text" in row:
                    decision.text = str(row["text"] or "").strip()
                if "location" in row:
                    decision.location = str(row["location"] or "").strip()
                after = {"address": decision.address, "text": decision.text, "location": decision.location}
                if before != after:
                    record_decision(session, request, inspection_id, point_list_id, "point_edited",
                                    {"point_id": decision.id, "before": before, "after": after})
                updated_rows += 1
                raw_timestamp = str(row.get("event_date") or "").strip()
                # Empty/stale fields never clear accepted mappings during an ordinary save.
                if not raw_timestamp:
                    continue
                timestamp = parse_saved_timestamp(raw_timestamp)
                if timestamp is None:
                    raise HTTPException(status_code=400, detail=f"Point {address}: invalid test timestamp.")
                existing = mappings.get(address)
                if existing is not None:
                    if timestamp.replace(tzinfo=None) != existing.event_timestamp.replace(tzinfo=None):
                        raise HTTPException(status_code=409, detail=f"Point {address}: accepted test results changed. Reload, or explicitly clear results before correcting them.")
                    continue
                mapping = PointListEventDate(
                    id=str(uuid4()), inspection_id=inspection_id, point_list_id=point_list_id,
                    point_address=address, event_timestamp=timestamp, source_filename="accepted_points_table",
                )
                session.add(mapping)
                mappings[address] = mapping
                record_decision(session, request, inspection_id, point_list_id, "manual_event_accepted",
                                {"point": address, "timestamp": timestamp, "source_filename": mapping.source_filename})
                session.query(PointListPendingEventDate).filter_by(
                    inspection_id=inspection_id, point_list_id=point_list_id, point_address=address,
                ).delete(synchronize_session=False)
                decision.device_event_missing = False
                saved_event_dates += 1
            addresses = [item.address for item in decisions if item.address is not None]
            if len(set(addresses)) != len(addresses):
                raise HTTPException(status_code=400, detail="Duplicate point addresses require correction before saving.")
        return {"inspection_id": inspection_id, "point_list_id": point_list_id, "status": "saved",
                "updated_rows": updated_rows, "saved_event_dates": saved_event_dates, "ignored_rows": ignored_rows}
