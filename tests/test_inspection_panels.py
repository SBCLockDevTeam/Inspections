import io
import json
from openpyxl import Workbook
from alarm_inspection.domain.panels import empty_panel
from alarm_inspection.storage import Inspection, PointList, PointListDecision, InspectionAuditEntry
from test_inspection_tasks import task_app, make_inspection


def upload(client, url, number, category='Fire'):
    book = Workbook(); book.active.append(['Point', 'Text']); book.active.append([1, 'Smoke'])
    data = io.BytesIO(); book.save(data)
    return client.post(url + '/point-lists', data={
        'panel_number': number, 'point_list_category': category,
        'point_decisions': json.dumps([{'address': 1, 'text': 'Smoke', 'accepted': True}]),
    }, files={'points_file': ('synthetic.xlsx', data.getvalue())})


def test_panel_count_equipment_stale_changes_and_linked_uploads(task_app):
    client, store = task_app
    ident = make_inspection(client); url = f'/api/inspections/{ident}'
    initial = client.get(url).json()['panels']
    assert initial == [empty_panel()]
    panels = [{**empty_panel(), 'category': 'Fire', 'manufacturer': 'Vendor', 'model': 'Model 1', 'firmware': '1.2'}, empty_panel()]
    assert client.put(url+'/panels', json={'expected_panels': initial, 'panels': panels}).status_code == 200
    assert client.get(url).json()['panels'] == panels
    assert client.put(url+'/panels', json={'expected_panels': initial, 'panels': initial}).status_code == 409
    assert upload(client, url, 3).status_code == 422
    assert upload(client, url, 1, 'Burglar').status_code == 409
    result = upload(client, url, 1)
    assert result.status_code == 200, result.text
    list_id = result.json()['point_list_id']
    assert upload(client, url, 1).status_code == 409
    current = client.get(url).json()['panels']
    assert current[0]['point_list_id'] == list_id
    assert current[0]['model'] == 'Model 1'
    assert client.put(url+'/panels', json={'expected_panels': current, 'panels': current[:1]}).status_code == 200
    current = client.get(url).json()['panels']
    changed = [{**current[0], 'category':'Burglar'}]
    assert client.put(url+'/panels', json={'expected_panels': current, 'panels': changed}).status_code == 200
    assert client.get(url).json()['point_lists'][0]['category'] == 'Burglar'
    forged = [{**changed[0], 'point_list_id':None}]
    assert client.put(url+'/panels', json={'expected_panels': changed, 'panels':forged}).status_code == 422
    with store() as session:
        assert session.get(PointList, list_id).deleted_at is None
        assert session.query(PointListDecision).filter_by(point_list_id=list_id).count() == 1
        assert session.query(InspectionAuditEntry).filter_by(action='panels_updated').count() == 3


def test_panel_limits_and_no_silent_removal(task_app):
    client, _ = task_app
    url = f'/api/inspections/{make_inspection(client)}'
    initial = client.get(url).json()['panels']
    for count in (0,5):
        assert client.put(url+'/panels', json={'expected_panels':initial,'panels':[empty_panel() for _ in range(count)]}).status_code == 422
    panels = [empty_panel(), {**empty_panel(), 'category':'Fire'}]
    assert client.put(url+'/panels', json={'expected_panels':initial,'panels':panels}).status_code == 200
    assert client.put(url+'/panels', json={'expected_panels':panels,'panels':panels[:1]}).status_code == 409
    assert upload(client, url, 2).status_code == 200
    current = client.get(url).json()['panels']
    assert client.put(url+'/panels', json={'expected_panels':current,'panels':current[:1]}).status_code == 409
    bad = [{**current[0],'category':'Unknown'},current[1]]
    assert client.put(url+'/panels', json={'expected_panels':current,'panels':bad}).status_code == 422
    assert client.get(url).json()['panels'] == current
