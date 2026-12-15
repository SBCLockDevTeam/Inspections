from __future__ import annotations

import json
from datetime import datetime, timezone
from uuid import uuid4
from fastapi import HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StrictStr, StrictBool
from alarm_inspection.api.audit import record_decision
from alarm_inspection.api.panel_types import resolve_panel_type
from alarm_inspection.domain.panels import inspection_panels, PANEL_FIELDS
from alarm_inspection.storage import Inspection, PointList, NfpaForm


class PanelData(BaseModel):
    model_config = ConfigDict(extra='forbid')
    category: StrictStr = Field(default='', max_length=40)
    manufacturer: StrictStr = Field(default='', max_length=120)
    model: StrictStr = Field(default='', max_length=120)
    firmware: StrictStr = Field(default='', max_length=120)
    point_list_id: str | None = None
    nfpa72: StrictBool = False
    nfpa_form_id: str | None = None


class PanelUpdate(BaseModel):
    panels: list[PanelData] = Field(min_length=1, max_length=4)
    expected_panels: list[PanelData]


def active_lists(session, inspection_id):
    return session.query(PointList).filter_by(inspection_id=inspection_id, deleted_at=None).order_by(
        PointList.accepted_at, PointList.filename, PointList.id).all()


def register_panel_routes(router, store):
    @router.put('/{inspection_id}/panels')
    def save_panels(inspection_id: str, payload: PanelUpdate, request: Request):
        with store.begin() as session:
            inspection = session.query(Inspection).filter_by(id=inspection_id).with_for_update().first()
            if inspection is None or inspection.status == 'deleted':
                raise HTTPException(404, 'Inspection not found.')
            lists = active_lists(session, inspection_id)
            before = inspection_panels(inspection, lists)
            if before != [panel.model_dump() for panel in payload.expected_panels]:
                raise HTTPException(409, 'Panel data changed on another device. Reload panels before saving again.')
            after = [panel.model_dump() for panel in payload.panels]
            for panel in before[len(after):]:
                if panel['point_list_id'] or panel['nfpa_form_id'] or any(panel[key] for key in PANEL_FIELDS):
                    raise HTTPException(409, 'A panel with saved details, an uploaded Points List, or a retained NFPA 72 form cannot be removed. NFPA 72 answers are preserved when unchecked.')
            by_id = {item.id: item for item in lists}
            for index, panel in enumerate(after):
                expected_form = before[index]['nfpa_form_id'] if index < len(before) else None
                if panel['nfpa_form_id'] != expected_form:
                    raise HTTPException(422, 'NFPA 72 forms cannot be moved or replaced through panel settings.')
                expected_id = before[index]['point_list_id'] if index < len(before) else None
                if panel['point_list_id'] != expected_id:
                    raise HTTPException(422, 'Points Lists cannot be moved or replaced through panel settings.')
                for key in PANEL_FIELDS:
                    panel[key] = panel[key].strip()
                if panel['category']:
                    try:
                        panel['category'] = resolve_panel_type(session, panel['category'])
                    except ValueError as exc:
                        raise HTTPException(422, str(exc)) from exc
                if expected_id:
                    if not panel['category']:
                        raise HTTPException(422, 'A panel with a Points List requires a Type.')
                    by_id[expected_id].category = panel['category']
                if panel['nfpa72'] and not panel['category']:
                    raise HTTPException(422, 'Choose a panel Type before adding NFPA 72.')
                if panel['nfpa72'] and not expected_form:
                    expected_form = str(uuid4())
                    panel['nfpa_form_id'] = expected_form
                    session.add(NfpaForm(id=expected_form, inspection_id=inspection_id,
                        name=f"Panel {index + 1}", category=panel['category'], is_original=False,
                        created_by=request.state.current_user.id, created_at=datetime.now(timezone.utc)))
                elif expected_form:
                    form = session.get(NfpaForm, expected_form)
                    if form is None or form.inspection_id != inspection_id:
                        raise HTTPException(409, 'The linked NFPA 72 form is unavailable.')
                    form.category = panel['category']
            if before != after:
                record_decision(session, request, inspection_id, '', 'panels_updated', {'before': before, 'after': after})
            inspection.panels_json = json.dumps(after)
            return {'panels': after}
