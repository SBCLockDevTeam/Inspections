import io
import json
import os
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from openpyxl import Workbook
from test_inspection_tasks import task_app, make_inspection, add_task
from alarm_inspection.storage import UserSession, PointListPreview, SourceFile
from alarm_inspection.api.readiness import Readiness
from alarm_inspection.preview_cleanup import cleanup


def workbook():
    book=Workbook(); book.active.append(['Point','Text'])
    book.active.append([1,'Smoke']); book.active.append([2,'Pull station']);book.active.append([3,'Unassigned'])
    data=io.BytesIO();book.save(data);return data.getvalue()


def preview(c, content=None):
    data=content or workbook()
    r=c.post('/api/point-lists/preview',data={'point_list_categories':'Fire'},files={'points_files':('sample.xlsx',data)})
    item=r.json()['lists'][0]
    decisions=[{**row,'deleted':not row['accepted']} for row in item['rows']]
    return data,item['preview_id'],decisions


def upload(c,url,data,ident,decisions):
    return c.post(url+'/point-lists',data={'point_list_category':'Fire','preview_id':ident,'point_decisions':json.dumps(decisions)},files={'points_file':('sample.xlsx',data)})


def test_preview_requires_every_row_original_file_and_valid_values(task_app):
    c,store=task_app; url=f'/api/inspections/{make_inspection(c)}';data,ident,rows=preview(c)
    assert upload(c,url,b'not xlsx',ident,rows).status_code==409
    assert upload(c,url,data,ident,rows[:-1]).status_code==422
    bad=[dict(r) for r in rows];bad[0]['address']=999
    assert upload(c,url,data,ident,bad).status_code==422
    bad=[dict(r) for r in rows];bad[0]['text']=''
    assert upload(c,url,data,ident,bad).status_code==422
    bad=[dict(r) for r in rows];bad[-1]['text']={'invalid':'object'}
    assert upload(c,url,data,ident,bad).status_code==422
    rows[0]['text']='Edited description'
    assert upload(c,url,data,ident,rows).status_code==200
    assert len(c.get(url).json()['accepted_points'])==2
    assert upload(c,url,data,ident,rows).status_code==409
    with store() as db: assert db.get(PointListPreview,ident) is None


def test_preview_ownership_expiration_and_legacy_endpoint(task_app):
    c,store=task_app;url=f'/api/inspections/{make_inspection(c)}';data,ident,rows=preview(c)
    with store.begin() as db: db.get(PointListPreview,ident).user_id='other'
    assert upload(c,url,data,ident,rows).status_code==409
    data,ident,rows=preview(c)
    with store.begin() as db: db.get(PointListPreview,ident).expires_at=datetime.now(timezone.utc)-timedelta(seconds=1)
    assert upload(c,url,data,ident,rows).status_code==409
    assert c.post('/api/inspections',data={'store_number':'1','address':'x','city':'x','state':'VA','point_list_categories':'Fire'},files={'points_files':('sample.xlsx',data)}).status_code==410
    assert 'error' in c.post('/api/point-lists/preview',data={'point_list_categories':'Fire'},files={'points_files':('bad.xlsx',b'bad')}).json()


def test_wrong_device_evidence_and_point_conflicts(task_app):
    c,_=task_app;url=f'/api/inspections/{make_inspection(c)}';data,ident,rows=preview(c)
    pid=upload(c,url,data,ident,rows).json()['point_list_id'];points=c.get(url).json()['accepted_points']
    one,two=points
    save=lambda row:c.post(url+'/accepted-points/save',json={'point_list_id':pid,'rows':[row]})
    assert save({'id':one['id'],'event_date':'2026-10-01T12:00:00','expected':{'event_date':''}}).status_code==200
    assert c.request('DELETE',url+f'/point-lists/{pid}/points/{one["id"]}',json={'confirmed':True}).status_code==200
    assert save({'id':two['id'],'address':1,'expected':{'address':2}}).status_code==409
    assert save({'id':two['id'],'text':'new','expected':{'text':two['text']}}).status_code==200
    assert save({'id':two['id'],'text':'stale','expected':{'text':two['text']}}).status_code==409
    assert save({'id':two['id'],'text':'unguarded'}).status_code==428
    assert c.get(url).json()['accepted_points'][0]['text']=='new'


def test_store_and_checklist_conflicts(task_app):
    c,_=task_app;url=f'/api/inspections/{make_inspection(c)}'
    assert c.patch(url,json={'manager_name':'new','expected':{'manager_name':''}}).status_code==200
    assert c.patch(url,json={'manager_name':'stale','expected':{'manager_name':''}}).status_code==409
    assert c.patch(url,json={'manager_name':'unguarded'}).status_code==428
    task=add_task(c,input_type='textbox');path=url+'/checklist/'+task['id']
    revision=c.get(url+'/checklist').json()['tasks'][0]['revision']
    assert c.patch(path,json={'value':'new','expected_revision':revision}).status_code==200
    assert c.patch(path,json={'value':'stale','expected_revision':revision}).status_code==409
    assert c.patch(path,json={'value':'unguarded'}).status_code==422
    assert c.get(url+'/checklist').json()['tasks'][0]['value']=='new'


def test_sessions_have_full_day_lifetime(task_app):
    c,store=task_app
    with store() as db:
        session=db.query(UserSession).first()
        assert session.expires_at-session.created_at==timedelta(hours=24)


def test_readiness_dependency_failures_are_bounded(task_app,monkeypatch,tmp_path):
    c,store=task_app
    import alarm_inspection.api.readiness as module
    monkeypatch.setattr(module,'UPLOAD_ROOT',tmp_path)
    assert c.get('/health').status_code==200
    assert c.get('/ready').status_code==200
    blocked=tmp_path/'file';blocked.write_text('not a directory');monkeypatch.setattr(module,'UPLOAD_ROOT',blocked)
    assert c.get('/ready').status_code==503
    check=Readiness(store,timeout=.01)
    monkeypatch.setattr(check,'check',lambda:time.sleep(.15))
    start=time.monotonic();assert check.response().status_code==503
    assert check.response().status_code==503;assert time.monotonic()-start<.1
    check.pool.shutdown()
    broken=Readiness(lambda: (_ for _ in ()).throw(RuntimeError('private database failure')))
    assert broken.response().status_code==503
    broken.pool.shutdown()


def test_legacy_preview_cleanup_preserves_sources_and_recent_files(task_app,tmp_path):
    _,store=task_app
    old=tmp_path/'preview-old.xlsx';kept=tmp_path/'preview-kept.xlsx';recent=tmp_path/'preview-recent.xlsx'
    for p in (old,kept,recent):p.write_bytes(b'original')
    for p in (old,kept):os.utime(p,(0,0))
    with store.begin() as db:db.add(SourceFile(id='keep',inspection_id='synthetic',filename=kept.name,path=str(kept),kind='points_list'))
    assert cleanup(store,tmp_path)['files']==1;assert old.exists()
    assert cleanup(store,tmp_path,apply=True)['files']==1
    assert not old.exists() and kept.exists() and recent.exists()
