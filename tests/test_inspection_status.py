"""User progress persists independently of processing, deletion, and review."""
import json
from datetime import datetime, timezone
from typing import get_args
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from test_panel_types import panel_app, inspection_payload
from alarm_inspection.api.security import password_record
from alarm_inspection.domain.inspection_status import InspectionStatus
from alarm_inspection.storage import Inspection, InspectionAuditEntry, User, open_store, _ensure_inspection_columns


def test_status_persists_for_technicians_and_is_audited(panel_app):
    client, store = panel_app
    ident = client.post('/api/inspections/blank', json=inspection_payload()).json()['id']
    url = f'/api/inspections/{ident}'
    original = client.get(url).json()
    assert original['workflow_status'] == 'Open'
    tech_id = str(uuid4())
    with store.begin() as session:
        session.add(User(id=tech_id, email='status@example.invalid', password_hash=password_record('TestPassword'),
                         is_admin=False, force_password_reset=False, is_active=True, created_at=datetime.now(timezone.utc)))
    client.post('/api/auth/login', json={'email': 'status@example.invalid', 'password': 'TestPassword'})
    before = 'Open'
    for status in get_args(InspectionStatus):
        response = client.patch(url+'/status', json={'workflow_status': status, 'expected_status': before})
        assert response.status_code == 200
        assert client.get(url).json()['workflow_status'] == status
        before = status
    assert client.get('/api/inspections').json()[0]['workflow_status'] == 'Return Visit Needed'
    client.patch(url, json={'city': 'Richmond', 'workflow_status': 'Closed'})
    with open_store()() as session:
        inspection = session.get(Inspection, ident)
        assert inspection.workflow_status == 'Return Visit Needed'
        assert inspection.status == original['status']
        entries = session.query(InspectionAuditEntry).filter_by(action='inspection_status_changed').all()
        assert len(entries) == 4
        assert all(entry.decided_by == tech_id and entry.decided_at for entry in entries)
        assert {'before': 'In Progress', 'after': 'Return Visit Needed'} in [json.loads(e.details_json) for e in entries]
    assert client.patch(url+'/status', json={'workflow_status': 'Closed', 'expected_status': 'Open'}).status_code == 409
    client.post('/api/auth/logout')
    assert client.patch(url+'/status', json={'workflow_status': 'Closed', 'expected_status': before}).status_code == 401


@pytest.mark.parametrize('value', ['deleted', '', 'open', None, 42, 'Finished'])
def test_status_validation(panel_app, value):
    client, _ = panel_app
    ident = client.post('/api/inspections/blank', json=inspection_payload()).json()['id']
    url = f'/api/inspections/{ident}'
    assert client.patch(url+'/status', json={'workflow_status': value, 'expected_status': 'Open'}).status_code == 422
    assert client.get(url).json()['workflow_status'] == 'Open'


def test_deleted_and_missing_inspections_cannot_change_status(panel_app):
    client, _ = panel_app
    ident = client.post('/api/inspections/blank', json=inspection_payload()).json()['id']
    client.delete(f'/api/inspections/{ident}')
    for target in (ident, 'missing'):
        assert client.patch(f'/api/inspections/{target}/status', json={'workflow_status': 'Open', 'expected_status': 'Open'}).status_code == 404
    assert client.get('/api/inspections').json() == []


def test_existing_database_gets_open_without_rewriting_processing_status(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'legacy.db'}")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE inspections (id VARCHAR(36) PRIMARY KEY, address VARCHAR(500), city VARCHAR(120), state VARCHAR(2), status VARCHAR(40))"))
        connection.execute(text("INSERT INTO inspections VALUES ('old', 'Test', 'Norfolk', 'VA', 'pending_event_history')"))
    _ensure_inspection_columns(engine)
    with engine.begin() as connection:
        assert connection.execute(text('SELECT workflow_status, status FROM inspections')).one() == ('Open', 'pending_event_history')
        connection.execute(text("UPDATE inspections SET workflow_status='Closed'"))
    _ensure_inspection_columns(engine)
    with engine.connect() as connection:
        assert connection.execute(text('SELECT workflow_status FROM inspections')).scalar_one() == 'Closed'
