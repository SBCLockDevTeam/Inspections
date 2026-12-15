from __future__ import annotations

from datetime import date, datetime, timezone
import json
from pathlib import Path
from uuid import uuid4
from typing import get_args

from fastapi import APIRouter, Body, File, Form, HTTPException, Query, Request, UploadFile
from pydantic import BaseModel, StrictStr, ConfigDict, Field, field_validator, model_validator
from alarm_inspection.api.common import (
    UPLOAD_ROOT,
    as_bool,
    event_history_kind,
    format_event_date,
    parse_date_value,
)
from alarm_inspection.api.routers.inspections_deps import (
    find_inspection_identity_conflict,
)
from alarm_inspection.api.routers.inspections_events import register_event_routes
from alarm_inspection.api.routers.inspections_export import register_export_routes
from alarm_inspection.api.routers.inspections_nfpa_draft import register_nfpa_draft_routes
from alarm_inspection.api.routers.inspections_points_workflow import register_point_workflow_routes
from alarm_inspection.api.routers.inspections_templates import register_template_routes
from alarm_inspection.api.panel_types import resolve_panel_type
from alarm_inspection.domain.inspection_names import normalize_city, normalize_state, build_inspection_name
from alarm_inspection.domain.inspection_status import InspectionStatus, InspectionReason
from alarm_inspection.storage import (
    Inspection,
    PointList,
    PointListDecision,
    PointListEventDate,
    PointListPendingEventDate,
    SourceFile,
)


class InspectionReasonsUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reasons: list[InspectionReason] = Field(max_length=6)
    expected_reasons: list[InspectionReason] = Field(max_length=6)

    @field_validator("reasons", "expected_reasons")
    @classmethod
    def canonical_reasons(cls, value):
        if len(value) != len(set(value)):
            raise ValueError("Reasons must be unique.")
        return [reason for reason in get_args(InspectionReason) if reason in value]


class InspectionStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workflow_status: InspectionStatus
    expected_status: InspectionStatus


class InspectionRename(BaseModel):
    name: StrictStr = Field(min_length=1, max_length=200)
    expected_name: StrictStr

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        value = " ".join(value.split())
        if not value:
            raise ValueError("Inspection name cannot be blank.")
        return value


class NewInspection(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    store_number: str = Field(min_length=1, max_length=100)
    address: str = Field(min_length=1, max_length=500)
    store_type: str = Field(default="Walmart - Supercenter", min_length=1, max_length=80)
    city: str = Field(min_length=1, max_length=120)
    state: str = Field(min_length=2, max_length=2)
    manager_name: str = Field(default="", max_length=120)
    store_phone_number: str = Field(default="", max_length=80)
    inspector_name: str = Field(default="", max_length=120)
    start_date: date
    completion_date: date
    due_date: date | None = None

    @field_validator("due_date", mode="before")
    @classmethod
    def blank_due_date(cls, value):
        return None if value == "" else value

    @field_validator("city")
    @classmethod
    def clean_city(cls, value):
        city = normalize_city(value)
        if not city:
            raise ValueError("City is required.")
        return city

    @field_validator("state")
    @classmethod
    def clean_state(cls, value):
        state = normalize_state(value)
        if not state:
            raise ValueError("Enter a valid two-letter state abbreviation.")
        return state

    @model_validator(mode="after")
    def check_dates(self):
        if self.completion_date < self.start_date:
            raise ValueError("End Date must be on or after Start Date.")
        return self


def create_router(store) -> APIRouter:
    router = APIRouter(prefix="/api/inspections", tags=["inspections"])

    @router.get('/field-definitions')
    def field_definitions():
        from alarm_inspection.inspection_fields import native_fields
        with store() as session:
            return {'fields': native_fields(session)}

    @router.post("/blank")
    def create_blank_inspection(payload: NewInspection) -> dict:
        inspection_id = str(uuid4())
        created_at = datetime.now(timezone.utc)
        with store.begin() as session:
            if find_inspection_identity_conflict(
                session, payload.store_type, payload.store_number, payload.start_date
            ):
                return {"error": "An inspection already exists for this store and start date."}
            session.add(
                Inspection(
                    id=inspection_id,
                    **payload.model_dump(),
                    status="pending_event_history",
                    created_at=created_at,
                )
            )
        return {"id": inspection_id, "name": build_inspection_name(payload.store_number, payload.city, payload.state, payload.start_date), "status": "pending_event_history", "workflow_status": "Ready"}

    @router.post("")
    async def create_inspection(
        store_number: str = Form(...),
        address: str = Form(...),
        city: str = Form(...),
        state: str = Form(...),
        point_list_categories: list[str] = Form(...),
        points_files: list[UploadFile] = File(...),
        point_decisions: str = Form("[]"),
    ) -> dict:
        city = normalize_city(city)
        state = normalize_state(state)
        if not city or not state:
            return {"error": "City and a valid two-letter state abbreviation are required."}
        if len(points_files) > 4:
            raise HTTPException(422, "An inspection supports up to four panels.")
        if len(point_list_categories) != len(points_files):
            return {"error": "Each Points List must have a matching panel type."}
        try:
            with store() as session:
                point_list_categories = [resolve_panel_type(session, name) for name in point_list_categories]
        except ValueError as exc:
            return {"error": str(exc)}
        inspection_id = str(uuid4())
        target = UPLOAD_ROOT / inspection_id
        target.mkdir(parents=True, exist_ok=True)
        files: list[str] = []
        point_file_names: list[str] = []
        for upload in points_files:
            filename = Path(upload.filename or "upload.bin").name
            destination = target / filename
            destination.write_bytes(await upload.read())
            files.append(filename)
            point_file_names.append(filename)
        created_at = datetime.now(timezone.utc)
        inferred_date = date.today()

        decisions_to_store = json.loads(point_decisions)
        if not isinstance(decisions_to_store, list) or not decisions_to_store:
            return {"error": "Review decisions are required before creating an inspection."}
        if any(
            as_bool(item.get("accepted"), default=False) is False and as_bool(item.get("deleted"), default=False) is False
            for item in decisions_to_store
        ):
            return {"error": "All Review rows must be accepted or deleted before finishing the review."}

        with store.begin() as session:
            duplicate_id = find_inspection_identity_conflict(
                session,
                "Walmart - Supercenter",
                store_number,
                inferred_date,
            )
            if duplicate_id:
                return {
                    "error": (
                        f"Inspection already exists for Walmart - Supercenter / {store_number.strip()} "
                        f"on {inferred_date.isoformat()}."
                    )
                }
            session.add(
                Inspection(
                    id=inspection_id,
                    store_number=store_number,
                    address=address,
                    city=city,
                    state=state,
                    store_type="Walmart - Supercenter",
                    inspector_name="",
                    start_date=inferred_date,
                    completion_date=inferred_date,
                    status="pending_event_history",
                    created_at=created_at,
                )
            )
            for filename in files:
                session.add(
                    SourceFile(
                        id=str(uuid4()),
                        inspection_id=inspection_id,
                        filename=filename,
                        path=str(target / filename),
                        kind="points_list",
                    )
                )
            point_list_ids_by_filename: dict[str, str] = {}
            for filename, list_category in zip(point_file_names, point_list_categories, strict=False):
                point_list_id = str(uuid4())
                session.add(
                    PointList(
                        id=point_list_id,
                        inspection_id=inspection_id,
                        category=list_category,
                        filename=filename,
                        path=str(target / filename),
                        accepted_at=created_at,
                    )
                )
                point_list_ids_by_filename[filename] = point_list_id

            default_list_id = point_list_ids_by_filename.get(point_file_names[0], "") if point_file_names else ""
            for decision in decisions_to_store:
                source_filename = str(decision.get("source_filename") or "")
                point_list_id = point_list_ids_by_filename.get(source_filename, default_list_id)
                if point_list_id:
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
            "id": inspection_id,
            "status": "pending_event_history",
            "workflow_status": "Ready",
            "name": build_inspection_name(store_number, city, state, inferred_date),
            "files": files,
            "accepted_points": sum(1 for d in decisions_to_store if as_bool(d.get("accepted"), default=False)),
        }

    @router.get("")
    def list_inspections() -> list[dict]:
        with store() as session:
            rows = (
                session.query(Inspection)
                .filter(Inspection.status != "deleted")
                .order_by(Inspection.created_at.desc())
                .all()
            )
            return [
                {
                    "id": row.id,
                    "name": row.name,
                    "city": row.city,
                    "state": row.state,
                    "store_number": row.store_number,
                    "address": row.address,
                    "inspector_name": row.inspector_name,
                    "start_date": row.start_date.isoformat(),
                    "completion_date": row.completion_date.isoformat(),
                    "due_date": row.due_date.isoformat() if row.due_date else None,
                    "status": row.status,
                    "workflow_status": row.workflow_status,
                    "reasons": json.loads(row.reasons_json),
                    "created_at": row.created_at.isoformat(),
                }
                for row in rows
            ]

    @router.delete("/{inspection_id}")
    def delete_inspection(inspection_id: str) -> dict:
        with store.begin() as session:
            inspection = session.get(Inspection, inspection_id)
            if inspection is None or inspection.status == "deleted":
                return {"error": "inspection not found"}
            # Retain original uploads, accepted mappings, and decisions for audit.
            inspection.status = "deleted"

        return {"id": inspection_id, "status": "deleted"}

    @router.get("/{inspection_id}")
    def get_inspection(inspection_id: str, point_list_id: str | None = Query(default=None)) -> dict:
        with store() as session:
            inspection = session.get(Inspection, inspection_id)
            if inspection is None or inspection.status == "deleted":
                return {"error": "inspection not found"}

            point_lists = (
                session.query(PointList)
                .filter(PointList.inspection_id == inspection_id, PointList.deleted_at.is_(None))
                .order_by(PointList.accepted_at.asc(), PointList.filename.asc(), PointList.id.asc())
                .all()
            )
            if point_list_id and not any(item.id == point_list_id for item in point_lists):
                raise HTTPException(status_code=404, detail="Points List not found.")
            selected_point_list_id = point_list_id or (point_lists[0].id if point_lists else None)

            scoped_points = (
                session.query(PointListDecision)
                .filter(
                    PointListDecision.inspection_id == inspection_id,
                    PointListDecision.point_list_id == selected_point_list_id,
                    PointListDecision.accepted.is_(True),
                    PointListDecision.deleted.is_(False),
                )
                .order_by(PointListDecision.address.asc(), PointListDecision.text.asc())
                .all()
            )

            from alarm_inspection.domain.panels import inspection_panels
            panels = inspection_panels(inspection, point_lists)
            selected_kind = event_history_kind(selected_point_list_id)
            event_history_files = (
                session.query(SourceFile)
                .filter(SourceFile.inspection_id == inspection_id, SourceFile.kind == selected_kind)
                .order_by(SourceFile.filename.asc())
                .all()
            )
            saved_event_dates = (
                session.query(PointListEventDate)
                .filter(
                    PointListEventDate.inspection_id == inspection_id,
                    PointListEventDate.point_list_id == selected_point_list_id,
                )
                .order_by(PointListEventDate.point_address.asc())
                .all()
            )
            mapped_dates = {item.point_address: item.event_timestamp for item in saved_event_dates}
            pending_dates = {item.point_address: item.event_timestamp for item in session.query(PointListPendingEventDate).filter_by(
                inspection_id=inspection_id, point_list_id=selected_point_list_id).all()
                if item.point_address not in mapped_dates}
            return {
                "id": inspection.id,
                "name": inspection.name,
                "city": inspection.city,
                "state": inspection.state,
                "store_number": inspection.store_number,
                "store_type": inspection.store_type,
                "address": inspection.address,
                "manager_name": inspection.manager_name,
                "store_phone_number": inspection.store_phone_number,
                "inspector_name": inspection.inspector_name,
                "start_date": inspection.start_date.isoformat(),
                "completion_date": inspection.completion_date.isoformat(),
                "due_date": inspection.due_date.isoformat() if inspection.due_date else None,
                "status": inspection.status,
                "workflow_status": inspection.workflow_status,
                "reasons": json.loads(inspection.reasons_json),
                "accepted_points": [
                    {
                        "id": point.id,
                        "address": point.address,
                        "text": point.text,
                        "location": point.location,
                        "device_highlighted": bool(point.device_highlighted),
                        "device_event_missing": bool(point.device_highlighted and point.device_event_missing and point.address not in mapped_dates and point.address not in pending_dates),
                        "pending_event_date": format_event_date(pending_dates.get(point.address)),
                        "event_date": format_event_date(
                            mapped_dates.get(point.address) if point.address is not None else None
                        ),
                    }
                    for point in scoped_points
                ],
                "point_lists": [
                    {"id": item.id, "category": item.category, "filename": item.filename} for item in point_lists
                ],
                "panels": panels,
                "selected_point_list_id": selected_point_list_id,
                "event_history_files": [file.filename for file in event_history_files],
            }

    @router.patch("/{inspection_id}/reasons")
    def update_inspection_reasons(inspection_id: str, request: Request, payload: InspectionReasonsUpdate) -> dict:
        from alarm_inspection.api.audit import record_decision
        with store.begin() as session:
            inspection = session.query(Inspection).filter_by(id=inspection_id).with_for_update().first()
            if inspection is None or inspection.status == "deleted":
                raise HTTPException(status_code=404, detail="Inspection not found.")
            previous = json.loads(inspection.reasons_json)
            if previous != payload.expected_reasons:
                raise HTTPException(status_code=409, detail="Reasons changed on another device. Refresh the inspection and try again.")
            updated = session.query(Inspection).filter(
                Inspection.id == inspection_id, Inspection.status != "deleted",
                Inspection.reasons_json == inspection.reasons_json,
            ).update({Inspection.reasons_json: json.dumps(payload.reasons)}, synchronize_session=False)
            if not updated:
                raise HTTPException(status_code=409, detail="Reasons changed on another device. Refresh the inspection and try again.")
            if previous != payload.reasons:
                record_decision(session, request, inspection_id, "", "inspection_reasons_changed",
                                {"before": previous, "after": payload.reasons})
            return {"id": inspection_id, "reasons": payload.reasons}

    @router.patch("/{inspection_id}/status")
    def update_inspection_status(inspection_id: str, request: Request, payload: InspectionStatusUpdate) -> dict:
        from alarm_inspection.api.audit import record_decision
        with store.begin() as session:
            inspection = session.query(Inspection).filter_by(id=inspection_id).with_for_update().first()
            if inspection is None or inspection.status == "deleted":
                raise HTTPException(status_code=404, detail="Inspection not found.")
            updated = session.query(Inspection).filter(
                Inspection.id == inspection_id,
                Inspection.status != "deleted",
                Inspection.workflow_status == payload.expected_status,
            ).update({Inspection.workflow_status: payload.workflow_status}, synchronize_session=False)
            if not updated:
                raise HTTPException(status_code=409, detail="Status changed on another device. Refresh the inspection and try again.")
            if payload.workflow_status != payload.expected_status:
                record_decision(session, request, inspection_id, "", "inspection_status_changed",
                                {"before": payload.expected_status, "after": payload.workflow_status})
            return {"id": inspection_id, "workflow_status": payload.workflow_status}

    @router.patch("/{inspection_id}/name")
    def rename_inspection(inspection_id: str, request: Request, payload: InspectionRename) -> dict:
        from alarm_inspection.api.auth_support import require_admin
        from alarm_inspection.api.audit import record_decision
        try:
            require_admin(request)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        with store.begin() as session:
            inspection = session.query(Inspection).filter_by(id=inspection_id).with_for_update().first()
            if inspection is None or inspection.status == "deleted":
                raise HTTPException(status_code=404, detail="Inspection not found.")
            if inspection.name != payload.expected_name:
                raise HTTPException(status_code=409, detail="The inspection name changed. Close and reopen Rename Inspection.")
            if inspection.name != payload.name:
                record_decision(session, request, inspection_id, "", "inspection_renamed",
                                {"before": inspection.name, "after": payload.name})
                inspection.custom_name = payload.name
            return {"id": inspection.id, "name": inspection.name}

    @router.patch("/{inspection_id}")
    def update_inspection_details(inspection_id: str, payload: dict = Body(default={})) -> dict:
        with store.begin() as session:
            inspection = session.get(Inspection, inspection_id)
            if inspection is None or inspection.status == "deleted":
                return {"error": "inspection not found"}

            contacts = {}
            for field, limit in (("manager_name", 120), ("store_phone_number", 80)):
                if field in payload:
                    value = payload[field]
                    if not isinstance(value, str) or len(value.strip()) > limit:
                        raise HTTPException(status_code=422, detail=f"{field.replace('_', ' ').title()} must be text of at most {limit} characters.")
                    contacts[field] = value.strip()

            city = normalize_city(str(payload.get("city") or "")) if "city" in payload else inspection.city
            state = normalize_state(str(payload.get("state") or "")) if "state" in payload else inspection.state
            if ("city" in payload and (not city or len(city) > 120)) or ("state" in payload and not state):
                return {"error": "City and a valid two-letter state abbreviation are required."}

            store_number = str(payload.get("store_number") or "").strip()
            store_type = str(payload.get("store_type") or "").strip()
            address = str(payload.get("address") or "").strip()
            inspector_name = str(payload.get("inspector_name") or "").strip()
            start_date = parse_date_value(payload.get("start_date"))
            completion_date = parse_date_value(payload.get("completion_date"))

            due_date = parse_date_value(payload.get("due_date"))
            if payload.get("due_date") not in (None, "") and due_date is None:
                raise HTTPException(status_code=422, detail="Enter a valid Due By date.")

            candidate_store_number = store_number or inspection.store_number
            candidate_store_type = store_type or inspection.store_type
            candidate_start_date = start_date or inspection.start_date
            duplicate_id = find_inspection_identity_conflict(
                session,
                candidate_store_type,
                candidate_store_number,
                candidate_start_date,
                exclude_inspection_id=inspection.id,
            )
            if duplicate_id:
                return {
                    "error": (
                        f"Inspection already exists for {candidate_store_type} / {candidate_store_number} "
                        f"on {candidate_start_date.isoformat()}."
                    )
                }

            if store_number:
                inspection.store_number = store_number
            if store_type:
                inspection.store_type = store_type
            if address:
                inspection.address = address
            inspection.city = city
            inspection.state = state
            for field, value in contacts.items():
                setattr(inspection, field, value)
            if "inspector_name" in payload:
                inspection.inspector_name = inspector_name
            if start_date is not None:
                inspection.start_date = start_date
            if "due_date" in payload:
                inspection.due_date = due_date
            if completion_date is not None:
                inspection.completion_date = completion_date

            return {
                "id": inspection.id,
                "name": inspection.name,
                "city": inspection.city,
                "state": inspection.state,
                "store_number": inspection.store_number,
                "store_type": inspection.store_type,
                "address": inspection.address,
                "manager_name": inspection.manager_name,
                "store_phone_number": inspection.store_phone_number,
                "inspector_name": inspection.inspector_name,
                "start_date": inspection.start_date.isoformat(),
                "completion_date": inspection.completion_date.isoformat(),
                "due_date": inspection.due_date.isoformat() if inspection.due_date else None,
                "status": inspection.status,
                "workflow_status": inspection.workflow_status,
                "reasons": json.loads(inspection.reasons_json),
            }

    from alarm_inspection.api.routers.inspection_panels import register_panel_routes
    register_panel_routes(router, store)
    register_point_workflow_routes(router, store)
    register_event_routes(router, store)
    register_export_routes(router, store)
    register_nfpa_draft_routes(router, store)
    register_template_routes(router, store)

    return router
