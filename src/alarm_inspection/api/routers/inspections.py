from __future__ import annotations
from alarm_inspection.api.conflicts import lock_inspection, check_expected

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
from alarm_inspection.inspection_fields import native_fields
from alarm_inspection.storage import (
    Inspection,
    InspectionTask,
    InspectionChecklistDecision,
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
    zip_code: StrictStr = Field(default="", max_length=10)
    manager_name: str = Field(default="", max_length=120)
    store_phone_number: str = Field(default="", max_length=80)
    inspector_name: str = Field(default="", max_length=120)
    start_date: date | None = None
    completion_date: date | None = None
    due_date: date | None = None

    @field_validator("start_date", "completion_date", "due_date", mode="before")
    @classmethod
    def blank_date(cls, value):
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
        if self.start_date and self.completion_date and self.completion_date < self.start_date:
            raise ValueError("End Date must be on or after Start Date.")
        return self


def create_router(store) -> APIRouter:
    router = APIRouter(prefix="/api/inspections", tags=["inspections"])

    @router.get('/field-definitions')
    def field_definitions():
        with store() as session:
            return {'fields': native_fields(session)}

    @router.post("/blank")
    def create_blank_inspection(payload: NewInspection, request: Request) -> dict:
        inspection_id = str(uuid4())
        created_at = datetime.now(timezone.utc)
        # Keep concrete dates for naming, duplicate detection, and existing exports.
        start_date = payload.start_date or payload.completion_date or created_at.date()
        completion_date = payload.completion_date or start_date
        with store.begin() as session:
            if 'store_type' not in payload.model_fields_set:
                field = next(item for item in native_fields(session) if item['native_field'] == 'store_type')
                payload.store_type = field['default_value'] or next(iter(field['options']), payload.store_type)
            if find_inspection_identity_conflict(
                session, payload.store_type, payload.store_number, start_date
            ):
                return {"error": "An inspection already exists for this store and start date."}
            session.add(
                Inspection(
                    id=inspection_id,
                    **payload.model_dump(exclude={"start_date", "completion_date"}),
                    start_date=start_date,
                    completion_date=completion_date,
                    status="pending_event_history",
                    created_at=created_at,
                )
            )
            tasks = session.query(InspectionTask).filter_by(section="store_data", active=True)
            for task in tasks:
                if task.input_type not in ("textbox", "dropdown"):
                    continue
                label = " ".join(task.text.split()).strip(": ").casefold()
                if label == "property description":
                    value = payload.store_type
                    if task.input_type == "dropdown":
                        choices = {choice.casefold(): choice for choice in json.loads(task.options_json)}
                        aliases = {"walmart - supercenter": "walmart super center",
                                   "walmart - neighborhood market": "neighborhood market"}
                        key = value.casefold()
                        value = choices.get(key) or choices.get(aliases.get(key), value)
                elif label in ("due date", "due by") and payload.due_date:
                    value = payload.due_date.isoformat()
                else:
                    continue
                session.add(InspectionChecklistDecision(
                    id=str(uuid4()), inspection_id=inspection_id, task_id=task.id,
                    task_text=task.text, input_type=task.input_type, value=value,
                    options_json=task.options_json, completed=True,
                    decided_by=request.state.current_user.id, decided_at=created_at,
                ))
        return {"id": inspection_id, "name": build_inspection_name(payload.store_number, payload.city, payload.state, start_date), "status": "pending_event_history", "workflow_status": "Ready"}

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
        raise HTTPException(410, "Create a blank inspection, then preview and approve each panel's Points List.")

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
                    "start_date": row.start_date.isoformat() if row.start_date else None,
                    "completion_date": row.completion_date.isoformat() if row.completion_date else None,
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
                "zip_code": inspection.zip_code,
                "store_number": inspection.store_number,
                "store_type": inspection.store_type,
                "address": inspection.address,
                "manager_name": inspection.manager_name,
                "store_phone_number": inspection.store_phone_number,
                "inspector_name": inspection.inspector_name,
                "start_date": inspection.start_date.isoformat() if inspection.start_date else None,
                "completion_date": inspection.completion_date.isoformat() if inspection.completion_date else None,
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
            inspection = lock_inspection(session, inspection_id)
            fields = {'store_number','store_type','address','city','state','zip_code','manager_name','store_phone_number','inspector_name','start_date','completion_date','due_date'}
            if set(payload) - fields - {'expected'}:
                raise HTTPException(422, 'Unknown Store Data field.')
            check_expected(payload.get('expected'), {key: getattr(inspection, key) for key in fields & payload.keys()})
            if inspection is None or inspection.status == "deleted":
                return {"error": "inspection not found"}

            contacts = {}
            for field, limit in (("zip_code", 10), ("manager_name", 120), ("store_phone_number", 80)):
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
            for field, parsed in (("start_date", start_date), ("completion_date", completion_date)):
                if payload.get(field) not in (None, "") and parsed is None:
                    raise HTTPException(422, "Enter a valid date.")
            candidate_start_date = start_date if "start_date" in payload else inspection.start_date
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
            if "start_date" in payload:
                inspection.start_date = start_date
            if "due_date" in payload:
                inspection.due_date = due_date
            if "completion_date" in payload:
                inspection.completion_date = completion_date

            return {
                "id": inspection.id,
                "name": inspection.name,
                "city": inspection.city,
                "state": inspection.state,
                "zip_code": inspection.zip_code,
                "store_number": inspection.store_number,
                "store_type": inspection.store_type,
                "address": inspection.address,
                "manager_name": inspection.manager_name,
                "store_phone_number": inspection.store_phone_number,
                "inspector_name": inspection.inspector_name,
                "start_date": inspection.start_date.isoformat() if inspection.start_date else None,
                "completion_date": inspection.completion_date.isoformat() if inspection.completion_date else None,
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
