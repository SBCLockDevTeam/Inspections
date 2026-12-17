"""Compare saved values under a database write lock."""
import hashlib
import json
from datetime import date, datetime
from fastapi import HTTPException
from alarm_inspection.storage import Inspection


def lock_inspection(session, ident):
    if session.get_bind().dialect.name == 'sqlite':
        session.connection().exec_driver_sql('BEGIN IMMEDIATE')
    inspection = session.query(Inspection).filter_by(id=ident).with_for_update().first()
    if inspection is None or inspection.status == 'deleted':
        raise HTTPException(404, 'Inspection not found.')
    return inspection


def comparable(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return '' if value is None else str(value)


def check_expected(expected, current):
    if not isinstance(expected, dict) or set(expected) != set(current):
        raise HTTPException(428, 'Reload saved values before editing. Expected values are required.')
    if any(comparable(expected[key]) != comparable(value) for key, value in current.items()):
        raise HTTPException(409, 'This value changed on another device. Your edits are retained; reload and reconcile before saving.')


def checklist_revision(task, decision):
    data = [task.text, task.section, task.input_type, task.options_json, task.default_value,
            task.active, decision.id if decision else None]
    return hashlib.sha256(json.dumps(data).encode()).hexdigest()
