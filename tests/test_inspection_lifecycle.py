from current_requests import patch_current
"""Saving and deleting inspections must preserve lifecycle and audit boundaries."""
import pytest
pytest.importorskip("fastapi")
pytest.importorskip("sqlalchemy")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient

from alarm_inspection.storage import Inspection, SourceFile, PointListDecision, PointListEventDate
from datetime import datetime, timezone


@pytest.fixture
def inspection_app(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'inspection.db'}")
    from alarm_inspection.api.app import create_app
    from alarm_inspection.storage import open_store

    client = TestClient(create_app())
    response = client.post("/api/auth/login", json={
        "email": "john.porter@securitybuildingcontrols.com", "password": "TestBootstrapPassword42!",
    })
    client.post("/api/auth/reset-password", json={"current_password": "TestBootstrapPassword42!", "new_password": "TestBootstrapPassword42!"})
    assert response.status_code == 200
    return client, open_store(), tmp_path


def new_inspection():
    return dict(store_number="1234", address="Test address", city="Norfolk", state="VA", store_type="Walmart - Supercenter",
                inspector_name="Test Inspector", start_date="2026-10-21", completion_date="2026-10-22")


def test_save_creates_one_complete_inspection_and_rejects_duplicate(inspection_app):
    client, _, _ = inspection_app
    assert client.get("/api/inspections").json() == []
    saved = client.post("/api/inspections/blank", json=new_inspection()).json()
    assert "id" in saved
    details = client.get(f"/api/inspections/{saved['id']}").json()
    assert details["name"] == "1234-Norfolk-VA-10-2026"
    assert client.get("/api/inspections").json()[0]["name"] == details["name"]
    for field, value in new_inspection().items():
        assert details[field] == value
    assert "error" in client.post("/api/inspections/blank", json=new_inspection()).json()
    assert len(client.get("/api/inspections").json()) == 1


def test_create_without_start_or_end_date(inspection_app):
    client, _, _ = inspection_app
    payload = new_inspection()
    del payload["start_date"], payload["completion_date"]
    before = datetime.now(timezone.utc).date().isoformat()
    result = client.post("/api/inspections/blank", json=payload).json()
    details = client.get(f"/api/inspections/{result['id']}").json()
    assert details["start_date"] in (before, datetime.now(timezone.utc).date().isoformat())
    assert details["completion_date"] == details["start_date"]


@pytest.mark.parametrize("changes", [{"store_number": " "}, {"address": ""},
                                      {"completion_date": "2026-10-20"}, {"city": " "}, {"state": "XX"}])
def test_invalid_save_adds_nothing(inspection_app, changes):
    client, _, _ = inspection_app
    assert client.post("/api/inspections/blank", json=new_inspection() | changes).status_code == 422
    assert client.get("/api/inspections").json() == []


def test_delete_hides_inspection_preserves_audit_and_blocks_changes(inspection_app):
    client, store, tmp_path = inspection_app
    inspection_id = client.post("/api/inspections/blank", json=new_inspection()).json()["id"]
    original = tmp_path / "original.xlsx"
    original.write_bytes(b"audit source")
    with store.begin() as session:
        session.add(SourceFile(id="source", inspection_id=inspection_id, filename=original.name,
                               path=str(original), kind="points_list"))
        session.add(PointListDecision(id="decision", inspection_id=inspection_id, point_list_id="panel",
                                      address=1, text="Door", accepted=True, deleted=False))
        session.add(PointListEventDate(id="mapping", inspection_id=inspection_id, point_list_id="panel",
                                      point_address=1, event_timestamp=datetime.now(timezone.utc)))
    assert client.delete(f"/api/inspections/{inspection_id}").json()["status"] == "deleted"
    assert client.get("/api/inspections").json() == []
    assert client.get(f"/api/inspections/{inspection_id}").status_code == 404
    assert patch_current(client, f"/api/inspections/{inspection_id}", json={"address": "changed"}).status_code == 404
    assert client.post(f"/api/inspections/{inspection_id}/export-pdf", json={}).status_code == 404
    with store() as session:
        assert session.get(Inspection, inspection_id).status == "deleted"
        assert session.get(SourceFile, "source") is not None
        assert session.get(PointListDecision, "decision").accepted
        assert session.get(PointListEventDate, "mapping") is not None
    assert original.read_bytes() == b"audit source"
    # A deleted inspection no longer conflicts with a new inspection for that store/date.
    assert "id" in client.post("/api/inspections/blank", json=new_inspection()).json()


def test_name_updates_with_details_and_start_date(inspection_app):
    client, _, _ = inspection_app
    inspection_id = client.post("/api/inspections/blank", json=new_inspection()).json()["id"]
    result = patch_current(client, f"/api/inspections/{inspection_id}", json={
        "store_number": "0042", "city": "virginia beach", "state": "va", "start_date": "2027-01-02",
    }).json()
    assert result["name"] == "0042-Virginia Beach-VA-01-2027"
    assert client.get("/api/inspections").json()[0]["name"] == result["name"]


def test_invalid_location_edit_preserves_existing_name(inspection_app):
    client, _, _ = inspection_app
    inspection_id = client.post("/api/inspections/blank", json=new_inspection()).json()["id"]
    assert "error" in patch_current(client, f"/api/inspections/{inspection_id}", json={"state": "XX"}).json()
    assert client.get(f"/api/inspections/{inspection_id}").json()["name"] == "1234-Norfolk-VA-10-2026"


@pytest.mark.parametrize("initial", [None, "", "2026-11-15"])
def test_due_date_round_trip_edit_clear_and_validation(inspection_app, initial):
    client, _, _ = inspection_app
    saved = client.post("/api/inspections/blank", json=new_inspection() | {"due_date": initial})
    assert saved.status_code == 200
    url = f"/api/inspections/{saved.json()['id']}"
    assert client.get(url).json()["due_date"] == (initial or None)
    assert patch_current(client, url, json={"due_date": "2026-12-01"}).json()["due_date"] == "2026-12-01"
    assert patch_current(client, url, json={"inspector_name": "Updated"}).json()["due_date"] == "2026-12-01"
    assert patch_current(client, url, json={"due_date": "invalid"}).status_code == 422
    assert client.get(url).json()["due_date"] == "2026-12-01"
    assert client.get("/api/inspections").json()[0]["due_date"] == "2026-12-01"
    assert patch_current(client, url, json={"due_date": ""}).json()["due_date"] is None
    assert client.get(url).json()["due_date"] is None


def test_invalid_due_date_rejects_creation(inspection_app):
    client, _, _ = inspection_app
    assert client.post("/api/inspections/blank", json=new_inspection() | {"due_date": "2026-02-30"}).status_code == 422
    assert client.get("/api/inspections").json() == []


def test_store_data_copies_creation_values_and_allows_clearing_dates(inspection_app):
    client, _, _ = inspection_app
    task = client.post('/api/admin/inspection-tasks', json={
        'section': 'store_data', 'text': 'Property Description', 'input_type': 'dropdown',
        'options': ['Walmart Super Center', "Sam's Club"],
    }).json()['task']
    payload = new_inspection() | {'zip_code': '01234-5678', 'due_date': '2026-11-15'}
    ident = client.post('/api/inspections/blank', json=payload).json()['id']
    url = f'/api/inspections/{ident}'
    answer = client.get(url + '/checklist').json()['tasks'][0]
    assert answer['id'] == task['id'] and answer['value'] == 'Walmart Super Center'
    assert client.get(url).json()['zip_code'] == '01234-5678'
    for key in ('start_date', 'completion_date'):
        assert patch_current(client, url, json={key: ''}).json()[key] is None
    assert patch_current(client, url, json={'zip_code': '02110'}).status_code == 200
    details = client.get(url).json()
    assert details['zip_code'] == '02110'
    assert details['due_date'] == '2026-11-15'
    assert details['start_date'] is None and details['completion_date'] is None
    assert client.get('/api/inspections').json()[0]['start_date'] is None
    assert patch_current(client, url, json={'start_date': '2026-10-01'}).json()['completion_date'] is None
