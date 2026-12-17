import io
import json
from openpyxl import Workbook
from alarm_inspection.domain.panels import empty_panel
from alarm_inspection.storage import Inspection, PointList, PointListDecision, InspectionAuditEntry
from test_inspection_tasks import task_app, make_inspection


def upload(client, url, number, category='Fire'):
    book = Workbook(); book.active.append(['Point', 'Text']); book.active.append([1, 'Smoke'])
    data = io.BytesIO(); book.save(data)
    preview = client.post('/api/point-lists/preview', data={'point_list_categories': category}, files={'points_files': ('synthetic.xlsx', data.getvalue())}).json()['lists'][0]
    return client.post(url + '/point-lists', data={
        'preview_id': preview['preview_id'],
        'panel_number': number, 'point_list_category': category,
        'point_decisions': json.dumps([{'source_row': 2, 'address': 1, 'text': 'Smoke', 'accepted': True, 'deleted': False}]),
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


def test_panel_nfpa_toggle_retains_answers_and_tracks_type(task_app):
    client, store = task_app
    ident = make_inspection(client); url = f'/api/inspections/{ident}'
    panels = client.get(url).json()['panels']
    assert client.get(url+'/nfpa-forms').json()['forms'][0]['visible'] is False
    updated = [{**panels[0], 'category':'Fire', 'nfpa72':True}, {**empty_panel(),'category':'Fire','nfpa72':True}]
    result = client.put(url+'/panels',json={'expected_panels':panels,'panels':updated})
    assert result.status_code == 200, result.text
    panels = result.json()['panels']; first, second = [p['nfpa_form_id'] for p in panels]
    assert first and second and first != second
    task = client.post('/api/admin/inspection-tasks',json={'text':'NFPA panel serial','section':'nfpa72','input_type':'textbox'}).json()['task']
    assert client.patch(url+f'/checklist/{task["id"]}?nfpa_form_id={first}',json={'value':'Serial A', 'expected_revision': next(t['revision'] for t in client.get(url+f'/checklist?nfpa_form_id={first}').json()['tasks'] if t['id']==task['id'])}).status_code == 200
    assert client.patch(url+f'/checklist/{task["id"]}?nfpa_form_id={second}',json={'value':'Serial B', 'expected_revision': next(t['revision'] for t in client.get(url+f'/checklist?nfpa_form_id={second}').json()['tasks'] if t['id']==task['id'])}).status_code == 200
    off = [{**panels[0], 'nfpa72':False},panels[1]]
    panels = client.put(url+'/panels',json={'expected_panels':panels,'panels':off}).json()['panels']
    forms = client.get(url+'/nfpa-forms').json()['forms']
    assert next(f for f in forms if f['id']==first)['visible'] is False
    again = [{**panels[0],'nfpa72':True,'category':'Burglar'},panels[1]]
    panels = client.put(url+'/panels',json={'expected_panels':panels,'panels':again}).json()['panels']
    assert panels[0]['nfpa_form_id'] == first
    forms = client.get(url+'/nfpa-forms').json()['forms']
    assert next(f for f in forms if f['id']==first)['category'] == 'Burglar'
    for form, expected in ((first,'Serial A'),(second,'Serial B')):
        answers = client.get(url+f'/checklist?nfpa_form_id={form}').json()['tasks']
        assert next(t for t in answers if t['id']==task['id'])['value'] == expected
    assert client.put(url+f'/nfpa-forms/{first}',json={'name':'Reassign','category':'Combo'}).status_code == 409
    forged = [{**panels[0],'nfpa_form_id':second},panels[1]]
    assert client.put(url+'/panels',json={'expected_panels':panels,'panels':forged}).status_code == 422

    assert upload(client, url, 1, 'Burglar').status_code == 200
    linked = client.get(url).json()['panels'][0]['point_list_id']
    assert client.patch(url+f'/point-lists/{linked}/category', json={'category':'Fire','expected_category':'Burglar'}).status_code == 200
    forms = client.get(url+'/nfpa-forms').json()['forms']
    assert next(f for f in forms if f['id']==first)['category'] == 'Fire'


def test_retired_nfpa_equipment_inputs_resolve_from_panel(task_app):
    client, _ = task_app
    url = f'/api/inspections/{make_inspection(client)}'
    before = client.get(url).json()['panels']
    panels = [{**before[0], 'category':'Fire', 'model':'Current model', 'firmware':'2.0', 'nfpa72':True}]
    form = client.put(url+'/panels',json={'expected_panels':before,'panels':panels}).json()['panels'][0]['nfpa_form_id']
    for label, key, value in [('Panel Model','model','Current model'),('Firmware version','firmware','2.0')]:
        task = client.post('/api/admin/inspection-tasks',json={'text':label,'section':'nfpa72','input_type':'textbox'}).json()['task']
        rows = client.get(url+f'/checklist?nfpa_form_id={form}').json()['tasks']
        row = next(row for row in rows if row['id']==task['id'])
        assert row['panel_field']==key and row['value']==value
        assert client.patch(url+f'/checklist/{task["id"]}?nfpa_form_id={form}',json={'value':'Duplicate','expected_revision':row['revision']}).status_code == 409
