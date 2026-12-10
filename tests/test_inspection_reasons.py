import json
from datetime import datetime, timezone
from typing import get_args
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from test_panel_types import panel_app, inspection_payload
from alarm_inspection.domain.inspection_status import InspectionReason
from alarm_inspection.api.security import password_record
from alarm_inspection.storage import Inspection, InspectionAuditEntry, User, open_store, _ensure_inspection_columns


def test_reasons_for_technicians_persist_and_clear_with_audit(panel_app):
    client, store = panel_app
    ident = client.post('/api/inspections/blank', json=inspection_payload()).json()['id']
    url = f'/api/inspections/{ident}'
    original = client.get(url).json()
    assert original['reasons'] == []
    actor = str(uuid4())
    with store.begin() as session:
        session.add(User(id=actor, email='reasons@example.invalid', password_hash=password_record('TestPassword'),
            is_admin=False, force_password_reset=False, is_active=True, created_at=datetime.now(timezone.utc)))
    client.post('/api/auth/login', json={'email': 'reasons@example.invalid', 'password': 'TestPassword'})
    reasons = list(get_args(InspectionReason))
    response = client.patch(url+'/reasons', json={'reasons': reasons[::-1], 'expected_reasons': []})
    assert response.status_code == 200
    assert response.json()['reasons'] == reasons
    assert client.get('/api/inspections').json()[0]['reasons'] == reasons
    client.patch(url, json={'city': 'Richmond', 'reasons': []})
    client.patch(url+'/status', json={'workflow_status': 'Impeded', 'expected_status': 'Ready'})
    assert client.get(url).json()['reasons'] == reasons
    with open_store()() as session:
        row = session.get(Inspection, ident)
        assert json.loads(row.reasons_json) == reasons and row.status == original['status']
        entry = session.query(InspectionAuditEntry).filter_by(action='inspection_reasons_changed').one()
        assert entry.decided_by == actor and entry.decided_at
        assert json.loads(entry.details_json) == {'before': [], 'after': reasons}
    assert client.patch(url+'/reasons', json={'reasons': [], 'expected_reasons': []}).status_code == 409
    assert client.patch(url+'/reasons', json={'reasons': reasons, 'expected_reasons': reasons}).status_code == 200
    assert client.patch(url+'/reasons', json={'reasons': [], 'expected_reasons': reasons}).status_code == 200
    assert client.get(url).json()['reasons'] == []
    with store() as session:
        assert session.query(InspectionAuditEntry).filter_by(action='inspection_reasons_changed').count() == 2
    client.delete(url)
    for target in (ident, 'missing'):
        assert client.patch(f'/api/inspections/{target}/reasons', json={'reasons': [], 'expected_reasons': []}).status_code == 404
    client.post('/api/auth/logout')
    assert client.patch(url+'/reasons', json={'reasons': [], 'expected_reasons': []}).status_code == 401


@pytest.mark.parametrize('value', [['Unknown'], ['Missing Signals', 'Missing Signals'], [42], None, 'Missing Signals'])
def test_invalid_reasons_are_rejected(panel_app, value):
    client, _ = panel_app
    ident = client.post('/api/inspections/blank', json=inspection_payload()).json()['id']
    url = f'/api/inspections/{ident}'
    assert client.patch(url+'/reasons', json={'reasons': value, 'expected_reasons': []}).status_code == 422
    assert client.get(url).json()['reasons'] == []


def test_reasons_migration_preserves_existing_data(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'legacy.db'}")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE inspections (id VARCHAR(36) PRIMARY KEY, address VARCHAR(500), city VARCHAR(120), state VARCHAR(2), status VARCHAR(40), workflow_status VARCHAR(40))"))
        connection.execute(text("INSERT INTO inspections VALUES ('old', 'Test', 'Norfolk', 'VA', 'pending_event_history', 'Impeded')"))
    _ensure_inspection_columns(engine)
    with engine.begin() as connection:
        assert connection.execute(text('SELECT reasons_json, workflow_status, status FROM inspections')).one() == ('[]', 'Impeded', 'pending_event_history')
        connection.execute(text('UPDATE inspections SET reasons_json=:value'), {'value': '["Missing Signals"]'})
    _ensure_inspection_columns(engine)
    with engine.connect() as connection:
        assert json.loads(connection.execute(text('SELECT reasons_json FROM inspections')).scalar_one()) == ['Missing Signals']
