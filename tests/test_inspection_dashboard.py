from test_panel_types import panel_app, inspection_payload


def test_dashboard_collection_exposes_assigned_and_keeps_closed_in_picker(panel_app):
    client, _ = panel_app
    payload = inspection_payload()
    payload.update(inspector_name='Assigned technician', due_date='2027-01-10')
    ident = client.post('/api/inspections/blank', json=payload).json()['id']
    row = next(row for row in client.get('/api/inspections').json() if row['id'] == ident)
    assert row['inspector_name'] == 'Assigned technician'
    assert row['due_date'] == '2027-01-10'
    assert row['workflow_status'] == 'Ready'
    client.patch(f'/api/inspections/{ident}/status', json={'workflow_status': 'Closed', 'expected_status': 'Ready'})
    assert client.get('/api/inspections').json()[0]['workflow_status'] == 'Closed'
    client.delete(f'/api/inspections/{ident}')
    assert client.get('/api/inspections').json() == []
