"""Additive admin and technician journeys in real Chromium, using synthetic PDFs."""
import asyncio
import os
import socket
import threading
import time
from datetime import date, datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
import uvicorn
from playwright import async_api as playwright
from pdf_storage_fixtures import template_bytes

pytestmark=pytest.mark.skipif(os.getenv('INSPECTIONS_RUN_BROWSER_TESTS')!='1',reason='Opt-in real browser tests')


@pytest.fixture
def browser_app(tmp_path,monkeypatch):
    monkeypatch.setenv('DATABASE_URL',f'sqlite:///{tmp_path / "browser.db"}')
    monkeypatch.setenv('INSPECTIONS_PDF_INTEGRATIONS_ENABLED','true')
    from alarm_inspection.api.routers import admin_integrations,inspection_form_integrations
    monkeypatch.setattr(admin_integrations,'UPLOAD_ROOT',tmp_path/'private')
    monkeypatch.setattr(inspection_form_integrations,'UPLOAD_ROOT',tmp_path/'private')
    from alarm_inspection.api.app import create_app
    from alarm_inspection.storage import open_store,User,Inspection
    app=create_app();store=open_store();ident=str(uuid4())
    with store.begin() as session:
        session.query(User).one().force_password_reset=False
        session.add(Inspection(id=ident,store_number='PDFTEST',city='Norfolk',state='VA',address='Test',start_date=date(2026,10,1),completion_date=date(2026,10,2),created_at=datetime.now(timezone.utc)))
    client=TestClient(app)
    assert client.post('/api/auth/login',json={'email':'john.porter@securitybuildingcontrols.com','password':'TestBootstrapPassword42!'}).status_code==200
    draft=client.post('/api/admin/integrations/compliance/templates',files={'file':('synthetic.pdf',template_bytes())}).json()
    config=draft['config'];config.update(applicability='no_panel',applicability_reason='Reviewed synthetic scope',signature_policy='later_signing',supplemental_policy='not_applicable')
    config['manual_inputs']=[dict(id='remarks',label='Remarks',meaning='Inspection defects',type='text',required=True)]
    config['mappings']=[dict(target_id=t['id'],disposition='sign_later' if t['kind']=='signature' else 'blank',reason='Reviewed blank') for t in config['inventory']['targets']]
    response=client.put('/api/admin/integrations/versions/'+draft['id'],json={'config':config,'expected_revision':1})
    assert response.status_code==200,response.text
    draft=response.json()
    sock=socket.socket();sock.bind(('127.0.0.1',0))
    server=uvicorn.Server(uvicorn.Config(app,log_level='error'))
    thread=threading.Thread(target=server.run,kwargs={'sockets':[sock]},daemon=True);thread.start()
    deadline=time.monotonic()+5
    while not server.started and time.monotonic()<deadline:time.sleep(.01)
    assert server.started
    try:yield f'http://127.0.0.1:{sock.getsockname()[1]}',client,store,ident,draft
    finally:server.should_exit=True;thread.join(timeout=10);sock.close()


async def login(page,base):
    await page.goto(base)
    await page.fill('#login-email','john.porter@securitybuildingcontrols.com')
    await page.fill('#login-password','TestBootstrapPassword42!')
    await page.locator('#login-form button').click()
    await playwright.expect(page.locator('#home-screen')).to_be_visible()


def test_admin_exact_targets_conflicts_and_publication(browser_app):
    base,client,store,inspection,draft=browser_app
    async def check():
        async with playwright.async_playwright() as p:
            browser=await p.chromium.launch(headless=True,args=['--no-sandbox'])
            page=await browser.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            try:
                await page.add_init_script("Object.defineProperty(window.crypto,'randomUUID',{value:undefined})")
                await login(page,base)
                await page.locator('#avatar-button').click();await page.click('#avatar-menu-option-admin')
                for tab in ('panel-types','store-data','nfpa72','compliance','users','integrations'):
                    await page.click('#admin-tab-'+tab)
                    await playwright.expect(page.locator('#admin-panel-'+tab)).to_be_visible()
                await page.locator('#integration-debug-mode > summary').click()
                await playwright.expect(page.locator('#integration-cards section')).to_have_count(2)
                await page.select_option('select[aria-label="Compliance inspection versions"]',draft['id'])
                await page.locator('#integration-cards section').filter(has=page.get_by_role('heading',name='Compliance inspection',exact=True)).get_by_role('button',name='Open version',exact=True).click()
                await playwright.expect(page.locator('#integration-editor h4')).to_be_visible()
                targets=draft['config']['inventory']['targets']
                duplicates=[t for t in targets if t['same_name_targets']]
                assert len(duplicates)>=2
                for zoom in ('0.5','1','2'):
                    await page.select_option('#integration-zoom',zoom)
                    target=duplicates[1]
                    rect=page.locator(f'#integration-sheet button[aria-label^="Page 1 occurrence {target["occurrence"]} "]')
                    await rect.click()
                    assert await page.locator('#integration-editor h4').inner_text()==f'Selected p1 occurrence {target["occurrence"]}'
                    box=await rect.bounding_box();sheet=await page.locator('#integration-sheet').bounding_box()
                    geometry=draft['config']['inventory']['pages'][0]
                    assert abs((box['x']-sheet['x'])-target['preview_rect'][0]*float(zoom))<2
                await page.locator('#integration-targets button').first.focus();await page.keyboard.press('Enter')
                await page.fill('#integration-label','Private unsaved label')
                # A concurrent save must not replace this browser's local edit.
                changed=client.get('/api/admin/integrations').json()['integrations'][0]['versions'][0]
                changed['config']['applicability_reason']='Concurrent administrative review'
                assert client.put('/api/admin/integrations/versions/'+draft['id'],json={'config':changed['config'],'expected_revision':2}).status_code==200
                await page.wait_for_timeout(3300)
                assert await page.input_value('#integration-label')=='Private unsaved label'
                await page.click('#integration-save')
                await playwright.expect(page.locator('#integration-message')).to_contain_text('Conflict')
                assert await page.input_value('#integration-label')=='Private unsaved label'
                page.once('dialog',lambda d:d.accept());await page.click('#integration-reload')
                await page.select_option('#integration-sample',inspection);await page.click('#integration-load-catalog')
                await page.locator(f'#integration-targets button[data-target="{duplicates[0]["id"]}"]').click()
                await page.select_option('#integration-disposition','source')
                source=await page.locator('#integration-source option').evaluate_all("options => options.find(o => o.value && JSON.parse(o.value).field === 'store_number').value")
                await page.select_option('#integration-source',source)
                await page.click('#integration-save')
                await playwright.expect(page.locator('#integration-message')).to_contain_text('Draft saved')
                await page.click('#integration-test')
                await playwright.expect(page.locator('#integration-message')).to_contain_text('Test complete',timeout=30000)
                for target in targets:
                    await page.locator(f'#integration-targets button[data-target="{target["id"]}"]').click()
                    await page.get_by_role('button',name='Verify selected target in current test',exact=True).click()
                await page.fill('#integration-summary','Reviewed all synthetic locations and states')
                page.once('dialog',lambda d:d.accept());await page.click('#integration-publish')
                await playwright.expect(page.locator('#integration-message')).to_contain_text('published and activated',timeout=10000)
                assert client.get('/api/admin/integrations').json()['integrations'][0]['versions'][0]['status']=='published'
                await page.set_viewport_size({'width':390,'height':844})
                await playwright.expect(page.locator('#integration-editor')).to_be_hidden()
                await playwright.expect(page.locator('#home-screen')).to_be_visible()
                assert not errors
            finally:await browser.close()
    asyncio.run(check())


def publish_browser_form(client,inspection,draft,manual_inputs=None):
    path='/api/admin/integrations/versions/'+draft['id']
    if manual_inputs:
        config=draft['config'];config['manual_inputs']=manual_inputs
        response=client.put(path,json={'config':config,'expected_revision':draft['revision']})
        assert response.status_code==200,response.text
        draft=response.json()
    test=client.post(path+'/test',json={'inspection_id':inspection,'expected_revision':draft['revision']})
    assert test.status_code==200,test.text
    test=test.json()
    response=client.post(path+'/publish',json={'inspection_id':inspection,'expected_revision':draft['revision'],'integration_revision':1,
        'test_artifact_id':test['test_artifact_id'],'verified_target_ids':test['target_ids'],'confirmed':True,'change_summary':'Synthetic browser fixture review'})
    assert response.status_code==200,response.text
    assert client.post('/api/admin/integrations/compliance/state',json={'expected_revision':2,'enabled':True}).status_code==200
    return response.json()


def test_technician_two_devices_private_edits_failure_recovery_and_readiness(browser_app):
    base,client,store,inspection,draft=browser_app
    publish_browser_form(client,inspection,draft,[dict(id='remarks',label='Remarks',meaning='Defects',type='text',required=True),
        dict(id='quantity',label='Quantity',meaning='Measured quantity',type='number',minimum=0,unit='devices',required=True),
        dict(id='outcome',label='Outcome',meaning='Actual outcome',type='yes_no_na',required=True)])
    async def check():
        async with playwright.async_playwright() as p:
            browser=await p.chromium.launch(headless=True,args=['--no-sandbox']);contexts=[await browser.new_context() for _ in range(2)]
            a,b=[await context.new_page() for context in contexts];errors=[]
            try:
                for page in (a,b):
                    page.on('pageerror',lambda e:errors.append(str(e)));await login(page,base)
                    await page.locator(f'#inspection-dashboard-body a[data-inspection-id="{inspection}"]').click()
                    await page.click('#inspection-menu-button');await page.click('#inspection-menu-option-export-pdf');await page.select_option('#download-form-type','compliance')
                    await playwright.expect(page.locator('[data-form="compliance"] [data-answer]')).to_have_count(3)
                selector='#form-detail-compliance-remarks-inspection'
                await a.fill(selector,'Private device A draft')
                await b.fill(selector,'Saved on B');await b.locator('#inspection-export-dialog h2').click()
                await playwright.expect(b.locator('#form-details-message')).to_contain_text('saved')
                await a.wait_for_timeout(3300)
                assert await a.input_value(selector)=='Private device A draft'
                await a.locator('#inspection-export-dialog h2').click()
                await playwright.expect(a.locator('#form-details-message')).to_contain_text('Conflict')
                assert await a.input_value(selector)=='Private device A draft'
                a.once('dialog',lambda d:d.accept())
                await a.get_by_role('button',name='Review current saved answers and definitions',exact=True).last.click()
                await playwright.expect(a.locator(selector)).to_have_value('Saved on B')
                # A failed save retains the text; retry succeeds after recovery.
                await a.route('**/form-integrations/compliance/answers',lambda route:route.fulfill(status=503,content_type='application/json',body='{"error":"Synthetic save failure"}'))
                await a.fill(selector,'Retained during failure');await a.locator('#inspection-export-dialog h2').click()
                await playwright.expect(a.locator('#form-details-message')).to_contain_text('Synthetic save failure')
                await a.wait_for_timeout(3300)
                assert await a.input_value(selector)=='Retained during failure'
                await a.unroute('**/form-integrations/compliance/answers')
                await a.get_by_role('button',name='Save / confirm Remarks',exact=True).click()
                await playwright.expect(a.locator('#form-details-message')).to_contain_text('saved')
                await b.locator('#inspection-export-dialog h2').click()
                await playwright.expect(b.locator(selector)).to_have_value('Retained during failure',timeout=12000)
                await a.fill('#form-detail-compliance-quantity-inspection','0')
                await a.locator('#inspection-export-dialog h2').click()
                await a.select_option('#form-detail-compliance-outcome-inspection','No')
                await playwright.expect(a.locator('[data-form="compliance"] .pdf-form-summary')).to_contain_text('Saved data ready',timeout=12000)
                assert await a.locator('[data-form="compliance"] .pdf-export-action').is_disabled()
                assert await a.locator('#save-all-inspection').is_enabled()
                # A saved source change makes overrides stale and remains visible.
                view=(await a.request.get(base+f'/api/inspections/{inspection}/form-integrations/compliance')).json()
                view=await view
                original=next(e for e in view['catalog']['entries'] if e['source']['field']=='store_number')
                await a.get_by_text('Override a saved source (requires a reason)',exact=True).first.click()
                source=a.get_by_label('Original source for Remarks')
                value=await source.locator('option').evaluate_all("options => options.find(o => o.value && JSON.parse(o.value).source.field === 'store_number').value")
                await source.select_option(value);await a.get_by_label('Override reason for Remarks').fill('Reviewed on site')
                await a.get_by_role('button',name='Save override for Remarks',exact=True).click()
                await playwright.expect(a.locator('[data-input-key="remarks:"] .pdf-field-status')).to_contain_text('Override')
                response=await a.request.patch(base+f'/api/inspections/{inspection}',data={'store_number':'SOURCE-CHANGED','expected':{'store_number':'PDFTEST'}})
                assert response.status==200
                await playwright.expect(a.locator('[data-form="compliance"] .pdf-readiness-blockers')).to_contain_text('Override',timeout=12000)
                await a.set_viewport_size({'width':390,'height':844})
                assert await a.locator(selector).is_visible()
                assert not errors
            finally:await browser.close()
    asyncio.run(check())


def test_technician_explicit_scope_navigation_and_definition_changes(browser_app):
    from alarm_inspection.storage import PointList
    from alarm_inspection.integrations.pdf_models import InspectionFormDecision
    base,client,store,inspection,draft=browser_app
    with store.begin() as session:
        session.add(PointList(id='explicit-panel',inspection_id=inspection,category='Fire',filename='synthetic.xlsx',path='synthetic',accepted_at=datetime.now(timezone.utc)))
    config=draft['config'];config.update(applicability='panel',categories=['Fire'])
    config['manual_inputs'][0]['scope']='panel'
    draft=client.put('/api/admin/integrations/versions/'+draft['id'],json={'config':config,'expected_revision':2}).json()
    publish_browser_form(client,inspection,draft)
    async def check():
        async with playwright.async_playwright() as p:
            browser=await p.chromium.launch(headless=True,args=['--no-sandbox']);page=await browser.new_page()
            try:
                await login(page,base);await page.locator(f'#inspection-dashboard-body a[data-inspection-id="{inspection}"]').click()
                await page.click('#inspection-menu-button');await page.click('#inspection-menu-option-export-pdf');await page.select_option('#download-form-type','compliance')
                card=page.locator('[data-form="compliance"]')
                await playwright.expect(card.locator('[data-answer]')).to_have_count(0)
                await card.locator('[data-scope-panel="explicit-panel"]').check()
                await card.get_by_role('button',name='Save explicit panel scope',exact=True).click()
                await playwright.expect(card.locator('[data-answer]')).to_have_count(1)
                control=card.locator('[data-answer]');await control.fill('Saved panel answer');await control.press('Enter')
                await playwright.expect(page.locator('#form-details-message')).to_contain_text('saved')
                # An unrelated tab/navigation retains a private unsaved override draft.
                await card.locator('summary').click()
                await card.get_by_label('Override reason for Remarks').fill('Private reason, not submitted')
                await page.click('#close-inspection-exports')
                await page.click('#home-link')
                await page.locator(f'#inspection-dashboard-body a[data-inspection-id="{inspection}"]').click()
                await page.click('#inspection-menu-button');await page.click('#inspection-menu-option-export-pdf');await page.select_option('#download-form-type','compliance')
                await playwright.expect(card.get_by_label('Override reason for Remarks')).to_have_value('Private reason, not submitted')
                # Publish a different question under the same stable ID; earlier decisions survive.
                copied=client.post('/api/admin/integrations/versions/'+draft['id']+'/copy').json()
                new=copied['config'];new['manual_inputs'][0]['meaning']='Changed question requiring explicit review'
                updated=client.put('/api/admin/integrations/versions/'+copied['id'],json={'config':new,'expected_revision':1}).json()
                test=client.post('/api/admin/integrations/versions/'+copied['id']+'/test',json={'inspection_id':inspection,'expected_revision':2,'panel_ids':['explicit-panel']}).json()
                result=client.post('/api/admin/integrations/versions/'+copied['id']+'/publish',json={'inspection_id':inspection,'panel_ids':['explicit-panel'],'expected_revision':2,'integration_revision':3,
                    'test_artifact_id':test['test_artifact_id'],'verified_target_ids':test['target_ids'],'confirmed':True,'change_summary':'Reviewed changed question'})
                assert result.status_code==200,result.text
                await playwright.expect(card.locator('.pdf-form-summary')).to_contain_text('definitions or panel scope changed',timeout=12000)
                page.once('dialog',lambda d:d.accept())
                await card.get_by_role('button',name='Review current saved answers and definitions',exact=True).click()
                await playwright.expect(card.locator('.pdf-field-status')).to_contain_text('definition changed',timeout=12000)
                await playwright.expect(card.locator('[data-answer]')).to_have_value('Saved panel answer')
                with store() as session:assert session.query(InspectionFormDecision).count()==1
            finally:await browser.close()
    asyncio.run(check())


def test_slow_integration_refresh_does_not_delay_existing_entry_sync(browser_app):
    base,client,store,inspection,draft=browser_app
    async def check():
        async with playwright.async_playwright() as p:
            browser=await p.chromium.launch(headless=True,args=['--no-sandbox']);page=await browser.new_page()
            started=asyncio.Event();release=asyncio.Event();finished=asyncio.Event()
            async def delayed(route):
                started.set()
                try:
                    await release.wait()
                    await route.fulfill(status=503,content_type='application/json',body='{"error":"Integration temporarily unavailable"}')
                finally:finished.set()
            try:
                await login(page,base);await page.locator(f'#inspection-dashboard-body a[data-inspection-id="{inspection}"]').click()
                await playwright.expect(page.locator('[data-form="compliance"]')).to_have_count(1)
                await page.route('**/form-integrations',delayed)
                await asyncio.wait_for(started.wait(),timeout=8)
                assert client.patch(f'/api/inspections/{inspection}',json={'address':'Saved while integration is slow','expected':{'address':'Test'}}).status_code==200
                await playwright.expect(page.locator('#inspection-address')).to_have_value('Saved while integration is slow',timeout=5000)
                assert await page.locator('#save-all-inspection').is_enabled()
            finally:
                release.set()
                if started.is_set():await asyncio.wait_for(finished.wait(),timeout=3)
                await browser.close()
    asyncio.run(check())


def test_technician_preview_stale_confirmation_final_download_and_history(browser_app,tmp_path):
    from io import BytesIO
    from pypdf import PdfReader
    base,client,store,inspection,draft=browser_app
    config=draft['config'];config['filename_policy']='completion_date_panel_id'
    text_target=next(t for t in config['inventory']['targets'] if t['kind']=='text')
    config['mappings']=[dict(m,disposition='source',source={'kind':'manual','id':'remarks'},required=True) if m['target_id']==text_target['id'] else m for m in config['mappings']]
    draft=client.put('/api/admin/integrations/versions/'+draft['id'],json={'config':config,'expected_revision':2}).json()
    publish_browser_form(client,inspection,draft)
    async def check():
        async with playwright.async_playwright() as p:
            browser=await p.chromium.launch(headless=True,args=['--no-sandbox']);page=await browser.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            try:
                await page.add_init_script("Object.defineProperty(window.crypto,'randomUUID',{value:undefined})")
                await login(page,base);await page.locator(f'#inspection-dashboard-body a[data-inspection-id="{inspection}"]').click()
                await page.click('#inspection-menu-button');await page.click('#inspection-menu-option-export-pdf');await page.select_option('#download-form-type','compliance')
                await page.fill('#form-detail-compliance-remarks-inspection','Saved negative result: No')
                await page.locator('#inspection-export-dialog h2').click()
                export=page.get_by_role('button',name='Download',exact=True)
                await playwright.expect(export).to_be_enabled(timeout=12000)
                await export.click();await playwright.expect(page.locator('.pdf-export-dialog')).to_be_visible(timeout=12000)
                iframe=page.locator('.pdf-export-dialog iframe')
                response=await page.request.get(base+await iframe.get_attribute('src'))
                assert 'DRAFT PREVIEW' in PdfReader(BytesIO(await response.body())).pages[0].extract_text()
                assert client.patch(f'/api/inspections/{inspection}',json={'address':'Changed after preview','expected':{'address':'Test'}}).status_code==200
                await page.get_by_role('button',name='Confirm and download completed PDF',exact=True).click()
                await playwright.expect(page.locator('.pdf-export-dialog [role="status"]')).to_contain_text('changed',timeout=12000)
                await page.get_by_role('button',name='Close preview',exact=True).click()
                await page.wait_for_timeout(3300)
                await export.click();await playwright.expect(page.locator('.pdf-export-dialog')).to_be_visible(timeout=12000)
                async with page.expect_download(timeout=15000) as event:
                    await page.get_by_role('button',name='Confirm and download completed PDF',exact=True).click()
                download=await event.value;path=tmp_path/'completed.pdf';await download.save_as(path)
                final=PdfReader(path);text=final.pages[0].extract_text()
                assert 'Saved negative result: No' in text and 'DRAFT PREVIEW' not in text and 'OLD PRESET' not in text
                await playwright.expect(page.get_by_role('button',name='Export history',exact=True)).to_have_count(0)
                assert client.get(f'/api/inspections/{inspection}/form-integrations/compliance/exports').json()['exports'][0]['status']=='ready'
                assert download.suggested_filename=='PDFTEST-Norfolk,VA-Compliance Inspection-10-02-26.pdf'
                assert not errors
            finally:await browser.close()
    asyncio.run(check())


def test_missing_integration_asset_does_not_break_existing_inspection_entry(browser_app):
    base,client,store,inspection,draft=browser_app
    async def check():
        async with playwright.async_playwright() as p:
            browser=await p.chromium.launch(headless=True,args=['--no-sandbox']);page=await browser.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            try:
                await page.route('**/integrations.js',lambda route:route.abort())
                await login(page,base);await page.locator(f'#inspection-dashboard-body a[data-inspection-id="{inspection}"]').click()
                await playwright.expect(page.locator('#inspection-screen')).to_be_visible()
                await page.click('#inspection-tab-store-data');await page.fill('#inspection-address','Saved without the optional PDF asset');await page.locator('#inspection-name').click()
                await playwright.expect(page.locator('#inspection-message')).to_contain_text('saved',timeout=12000)
                assert client.get(f'/api/inspections/{inspection}').json()['address']=='Saved without the optional PDF asset'
                assert not errors
            finally:await browser.close()
    asyncio.run(check())


def test_simple_picker_save_then_export_without_manual_details(browser_app,tmp_path):
    from pypdf import PdfReader
    base,client,store,inspection,draft=browser_app
    from alarm_inspection.storage import Inspection, InspectionTask, InspectionChecklistDecision
    def saved_data():
        with store() as session:
            row=session.get(Inspection,inspection)
            fields=('store_number','store_type','address','city','state','inspector_name','start_date','completion_date')
            return (tuple(getattr(row,f) for f in fields),
                [(t.id,t.text,t.input_type,t.options_json,t.active,t.position) for t in session.query(InspectionTask).order_by(InspectionTask.id)],
                [(d.id,d.task_id,d.value,d.completed) for d in session.query(InspectionChecklistDecision).order_by(InspectionChecklistDecision.id)])
    original_data=saved_data()
    async def check():
        nonlocal original_data
        async with playwright.async_playwright() as p:
            browser=await p.chromium.launch(headless=True,args=['--no-sandbox'])
            page=await browser.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            try:
                await login(page,base)
                await page.locator('#avatar-button').click();await page.click('#avatar-menu-option-admin');await page.click('#admin-tab-integrations')
                await page.locator('[data-template-key="compliance"] > summary').click()
                await page.get_by_role('button',name='Open Compliance Form',exact=True).click()
                await playwright.expect(page.locator('#simple-editor')).to_be_visible()
                assert await page.locator('#integration-debug-workspace').is_hidden()
                assert await page.locator('#admin-panel-integrations pre:visible, #admin-panel-integrations textarea:visible').count()==0
                target=next(t for t in draft['config']['inventory']['targets'] if t['kind']=='text')
                await page.locator(f'#simple-targets [data-target="{target["id"]}"]').click()
                assert await page.locator('#simple-editor').get_by_role('heading',name='Store Data',exact=True).is_visible()
                assert await page.locator('#simple-editor').get_by_role('heading',name='Compliance',exact=True).is_visible()
                await page.locator('#simple-editor').get_by_role('button',name='Start Date',exact=True).click()
                source=page.locator('#simple-editor').get_by_role('button',name='Start Date',exact=True)
                await playwright.expect(source).to_have_attribute('aria-pressed','true')
                await playwright.expect(source).to_have_css('background-color','rgb(219, 234, 254)')
                await playwright.expect(page.get_by_label('Required before export',exact=True)).to_be_enabled()
                default=page.locator(f'[data-pdf-default="{target["id"]}"]')
                assert await page.locator('#simple-editor input').count()==1
                await default.fill('2025-01-01')
                other=next(t for t in draft['config']['inventory']['targets'] if t['kind']=='text' and t['id']!=target['id'])
                await page.locator(f'#simple-targets [data-target="{other["id"]}"]').click()
                await playwright.expect(source).to_have_attribute('aria-pressed','false')
                await page.locator(f'#simple-targets [data-target="{target["id"]}"]').click()
                await playwright.expect(source).to_have_attribute('aria-pressed','true')
                await playwright.expect(default).to_have_value('2025-01-01')
                # Removing/changing a source does not remove a PDF-owned default.
                await page.get_by_role('button',name='Clear mapping',exact=True).click()
                await playwright.expect(source).to_have_attribute('aria-pressed','false')
                await playwright.expect(default).to_have_value('2025-01-01')
                await source.click()
                await playwright.expect(default).to_have_value('2025-01-01')
                # New fields in either section appear without discarding local mapping edits.
                created=[]
                for section in ('nfpa72','compliance','store_data'):
                    response=client.post('/api/admin/inspection-tasks',json={'text':'New '+section+' integration field','section':section,'input_type':'textbox'})
                    assert response.status_code==201,response.text
                    created.append(response.json()['task'])
                await page.evaluate('window.PdfIntegrations.refreshAdmin()')
                for field in created:
                    await playwright.expect(page.locator('#simple-editor').get_by_role('button',name=field['text'],exact=True)).to_be_visible()
                await playwright.expect(default).to_have_value('2025-01-01')
                # These are intentional schema additions; compare values/history only below.
                original_data=(original_data[0],saved_data()[1],original_data[2])
                rect=page.locator(f'#simple-sheet [data-preview-target="{target["id"]}"]')
                box=await rect.bounding_box();sheet=await page.locator('#simple-sheet').bounding_box()
                scale=sheet['width']/draft['config']['inventory']['pages'][0]['display_width']
                assert abs((box['x']-sheet['x'])-target['preview_rect'][0]*scale)<2
                await page.click('#simple-save')
                await playwright.expect(page.locator('#simple-message')).to_contain_text('Integration saved and ready',timeout=30000)
                await page.locator(f'#simple-targets [data-target="{target["id"]}"]').click()
                await playwright.expect(source).to_have_attribute('aria-pressed','true')
                await playwright.expect(default).to_have_value('2025-01-01')
                await default.fill('')
                await page.click('#simple-save')
                await playwright.expect(page.locator('#simple-message')).to_contain_text('Integration saved and ready',timeout=30000)
                integration=next(i for i in client.get('/api/admin/integrations').json()['integrations'] if i['key']=='compliance')
                published=next(v for v in integration['versions'] if v['id']==integration['active_version_id'])
                mapping=next(m for m in published['config']['mappings'] if m['target_id']==target['id'])
                assert mapping['source']['field']=='start_date' and mapping['default_value'] is None
                await page.locator(f'#simple-targets [data-target="{target["id"]}"]').click()
                await page.get_by_role('button',name='Clear mapping',exact=True).click()
                await playwright.expect(source).to_have_attribute('aria-pressed','false')
                await playwright.expect(default).to_have_value('')
                await source.click()
                # A PDF-only fixed value needs no corresponding Inspection field.
                await page.locator(f'[data-pdf-default="{other["id"]}"]').fill('SBC FIXED')
                checkbox=next(t for t in draft['config']['inventory']['targets'] if t['kind']=='checkbox')
                checkbox_default=page.locator(f'[data-pdf-default="{checkbox["id"]}"]')
                assert await checkbox_default.locator('option').all_text_contents()==['Checked','Not checked']
                await playwright.expect(checkbox_default).to_have_value('false')
                await checkbox_default.select_option('true')
                await checkbox_default.select_option('false')
                await page.locator(f'#simple-targets [data-target="{target["id"]}"]').click()
                await page.click('#simple-save')
                await playwright.expect(page.locator('#simple-message')).to_contain_text('Integration saved and ready',timeout=30000)
                await playwright.expect(checkbox_default).to_have_value('false')
                current=next(i for i in client.get('/api/admin/integrations').json()['integrations'] if i['key']=='compliance')
                published=next(v for v in current['versions'] if v['id']==current['active_version_id'])
                assert next(m for m in published['config']['mappings'] if m['target_id']==checkbox['id'])['constant'] is False
                await page.locator('#integration-debug-mode > summary').click()
                await playwright.expect(page.locator('#integration-cards section')).to_have_count(2)
                await page.locator('#integration-debug-mode > summary').click()
                await page.click('#home-link')
                await page.locator(f'#inspection-dashboard-body a[data-inspection-id="{inspection}"]').click()
                await playwright.expect(page.locator('#inspection-screen')).to_be_visible()
                await page.click('#inspection-menu-button');await page.click('#inspection-menu-option-export-pdf');await page.select_option('#download-form-type','compliance')
                card=page.locator('[data-form="compliance"]')
                await playwright.expect(card.locator('[data-answer]')).to_have_count(0)
                await playwright.expect(page.get_by_role('button',name='Download',exact=True)).to_be_enabled()
                await page.get_by_role('button',name='Download',exact=True).click()
                await playwright.expect(page.get_by_role('button',name='Confirm and download completed PDF',exact=True)).to_be_visible(timeout=30000)
                async with page.expect_download() as event:
                    await page.get_by_role('button',name='Confirm and download completed PDF',exact=True).click()
                download=await event.value;path=tmp_path/'simple-completed.pdf';await download.save_as(path)
                assert '10/01/2026' in PdfReader(path).pages[0].extract_text()
                assert 'SBC FIXED' in PdfReader(path).pages[0].extract_text()
                assert saved_data()==original_data
                from alarm_inspection.storage import Inspection
                with store() as session:
                    saved=session.get(Inspection,inspection)
                    assert saved.store_number=='PDFTEST' and saved.address=='Test'
                    assert saved.inspector_name!='SBC FIXED' and saved.start_date==date(2026,10,1)
                assert not errors
            finally:await browser.close()
    asyncio.run(check())


def test_template_upload_defaults_and_replacement_are_admin_managed(browser_app):
    base, client, store, inspection, old_draft = browser_app

    async def check():
        async with playwright.async_playwright() as p:
            browser = await p.chromium.launch(headless=True, args=['--no-sandbox'])
            page = await browser.new_page(viewport={'width': 1100, 'height': 850})
            try:
                await login(page, base)
                await page.locator('#avatar-button').click()
                await page.click('#avatar-menu-option-admin')
                await page.get_by_role('tab', name='PDF Templates', exact=True).click()
                card = page.locator('[data-template-key="compliance"]')
                await playwright.expect(card.get_by_role('button', name='Upload template', exact=True)).to_be_hidden()
                await card.locator('summary').click()
                await card.get_by_label('Compliance Form template', exact=True).set_input_files({
                    'name': 'field-template.pdf', 'mimeType': 'application/pdf', 'buffer': template_bytes()
                })
                await card.get_by_role('button', name='Upload template', exact=True).click()
                await playwright.expect(page.locator('#simple-message')).to_contain_text('Template uploaded as a draft', timeout=30000)
                listing = client.get('/api/admin/integrations').json()['integrations']
                integration = next(i for i in listing if i['key'] == 'compliance')
                assert integration['active_version_id'] is None
                draft = next(v for v in integration['versions'] if v['template_filename'] == 'field-template.pdf')
                target = next(t for t in draft['config']['inventory']['targets'] if t['kind'] == 'text')
                await page.locator(f'[data-target="{target["id"]}"]').click()
                await page.locator(f'[data-pdf-default="{target["id"]}"]').fill('Company')
                await page.get_by_label('Required before export', exact=True).check()
                await page.click('#simple-save')
                await playwright.expect(page.locator('#simple-message')).to_contain_text('Integration saved and ready', timeout=30000)
                published = next(i for i in client.get('/api/admin/integrations').json()['integrations'] if i['key'] == 'compliance')
                active_id = published['active_version_id']
                assert active_id
                active = next(v for v in published['versions'] if v['id'] == active_id)
                mapping = next(m for m in active['config']['mappings'] if m['target_id'] == target['id'])
                assert mapping['constant'] == 'Company' and mapping['required']
                await card.get_by_label('Compliance Form template', exact=True).set_input_files({
                    'name': 'replacement.pdf', 'mimeType': 'application/pdf', 'buffer': template_bytes()
                })
                await card.get_by_role('button', name='Upload template', exact=True).click()
                await playwright.expect(page.locator('#simple-message')).to_contain_text('Template uploaded as a draft', timeout=30000)
                await page.reload()
                await page.locator('#avatar-button').click()
                await page.click('#avatar-menu-option-admin')
                await page.get_by_role('tab', name='PDF Templates', exact=True).click()
                current = next(i for i in client.get('/api/admin/integrations').json()['integrations'] if i['key'] == 'compliance')
                replacement = next(v for v in current['versions'] if v['template_filename'] == 'replacement.pdf')
                assert current['active_version_id'] == active_id
                await card.locator('summary').click()
                await card.get_by_label('Compliance Form template version', exact=True).select_option(replacement['id'])
                await card.get_by_role('button', name='Open Compliance Form', exact=True).click()
                await playwright.expect(page.locator('#simple-title')).to_contain_text('replacement.pdf')
                assert await page.locator('#integration-debug-workspace').is_hidden()
                await playwright.expect(card.locator('#simple-workspace')).to_be_visible()
                await card.locator('summary').click()
                await playwright.expect(page.locator('#simple-workspace')).to_be_hidden()
                await card.locator('summary').click()
                await playwright.expect(card.locator('#simple-workspace')).to_be_visible()
            finally:
                await browser.close()
    asyncio.run(check())


def test_pdf_dropdown_options_and_scroll_survive_selection_and_refresh(browser_app):
    from io import BytesIO
    from reportlab.pdfgen.canvas import Canvas
    base,client,store,inspection,draft=browser_app
    output=BytesIO(); canvas=Canvas(output)
    for index in range(24):
        canvas.acroForm.textfield(name=f'Field {index}',x=40,y=760-index*20,width=180,height=16)
    canvas.acroForm.choice(name='Name of Property',x=40,y=240,width=180,height=18,
        options=['Store','Warehouse'],value='Store',fieldFlags='combo edit')
    canvas.acroForm.choice(name='Description of property',x=40,y=200,width=180,height=18,
        options=[('Retail building','retail'),('Storage building','storage')],value='retail',fieldFlags='combo')
    for _ in range(4): canvas.showPage()
    canvas.save()
    response=client.post('/api/admin/integrations/nfpa72/templates',files={'file':('dropdowns.pdf',output.getvalue())})
    assert response.status_code==200,response.text
    targets=response.json()['config']['inventory']['targets']
    editable=next(t for t in targets if t['qualified_name']=='Name of Property')
    closed=next(t for t in targets if t['qualified_name']=='Description of property')
    assert editable['kind']=='choice' and editable['options']==['Store','Warehouse']
    assert closed['options']==[['retail','Retail building'],['storage','Storage building']]
    async def check():
        async with playwright.async_playwright() as p:
            browser=await p.chromium.launch(headless=True,args=['--no-sandbox'])
            page=await browser.new_page(viewport={'width':1400,'height':1000})
            try:
                await login(page,base)
                await page.locator('#avatar-button').click();await page.click('#avatar-menu-option-admin');await page.click('#admin-tab-integrations')
                await page.locator('[data-template-key="nfpa72"] > summary').click()
                await page.get_by_role('button',name='Open NFPA 72',exact=True).click()
                listing=page.locator('#simple-targets')
                await playwright.expect(listing.locator('[data-target]')).to_have_count(26)
                combo=page.locator(f'[data-pdf-default="{editable["id"]}"]')
                assert await combo.get_attribute('list')=='pdf-options-'+editable['id']
                assert await page.locator('#pdf-options-'+editable['id']+' option').all_text_contents()==['Store','Warehouse']
                dropdown=page.locator(f'select[data-pdf-default="{closed["id"]}"]')
                assert await dropdown.locator('option').all_text_contents()==['PDF default','Retail building','Storage building']
                await listing.evaluate('(el) => el.scrollTop = 450')
                before=await listing.evaluate('(el) => el.scrollTop')
                await page.locator('h1').click()
                await page.evaluate('window.PdfIntegrations.refreshAdmin(true)')
                assert await listing.evaluate('(el) => el.scrollTop')==before
                await listing.locator('[data-target]').nth(8).click()
                selected_scroll=await listing.evaluate('(el) => el.scrollTop')
                assert selected_scroll>0
                await page.wait_for_timeout(3500)
                assert await listing.evaluate('(el) => el.scrollTop')==selected_scroll
                await combo.fill('Custom property')
                assert await combo.input_value()=='Custom property'
                await dropdown.select_option('storage')
                assert await dropdown.input_value()=='storage'
            finally: await browser.close()
    asyncio.run(check())


def test_download_menu_offers_all_three_forms(browser_app):
    base,client,store,inspection,draft=browser_app
    async def check():
        async with playwright.async_playwright() as p:
            browser=await p.chromium.launch(headless=True,args=['--no-sandbox'])
            page=await browser.new_page()
            try:
                await login(page,base);await page.locator(f'#inspection-dashboard-body a[data-inspection-id="{inspection}"]').click()
                await page.click('#inspection-menu-button');await page.click('#inspection-menu-option-export-pdf')
                await playwright.expect(page.locator('#inspection-export-dialog')).to_be_visible()
                assert await page.locator('#download-form-type option').all_text_contents()==['Initiating Devices','NFPA 72','Compliance']
                await playwright.expect(page.locator('#download-selected-pdf')).to_be_visible()
                for key in ('nfpa72','compliance'):
                    await page.select_option('#download-form-type',key)
                    await playwright.expect(page.locator(f'[data-form="{key}"]')).to_be_visible()
                    await playwright.expect(page.locator('#download-initiating')).to_be_hidden()
                await page.select_option('#download-form-type','initiating')
                await page.click('#download-selected-pdf')
                await playwright.expect(page.locator('#initiating-download-message')).to_contain_text('Select a Points List first')
                await playwright.expect(page.locator('#initiating-download-message')).to_be_visible()
            finally: await browser.close()
    asyncio.run(check())


def test_mapping_edits_during_save_survive_and_persist_after_reopening(browser_app):
    base,client,store,inspection,draft=browser_app
    async def check():
        async with playwright.async_playwright() as p:
            browser=await p.chromium.launch(headless=True,args=['--no-sandbox'])
            page=await browser.new_page()
            saved=asyncio.Event();release=asyncio.Event()
            async def delay_response(route):
                response=await route.fetch()
                saved.set()
                await release.wait()
                await route.fulfill(response=response)
            try:
                await login(page,base)
                await page.locator('#avatar-button').click()
                await page.click('#avatar-menu-option-admin');await page.click('#admin-tab-integrations')
                await page.locator('[data-template-key="compliance"] > summary').click()
                await page.get_by_role('button',name='Open Compliance Form',exact=True).click()
                target=next(t for t in draft['config']['inventory']['targets'] if t['kind']=='text')
                control=page.locator(f'[data-pdf-default="{target["id"]}"]')
                await control.fill('FIRST')
                await page.route('**/save-integration',delay_response)
                await page.click('#simple-save')
                await asyncio.wait_for(saved.wait(),timeout=30)
                await control.fill('LATER')
                source=page.locator('#simple-editor').get_by_role('button',name='City',exact=True)
                await source.click()
                release.set()
                await playwright.expect(page.locator('#simple-save')).to_be_enabled(timeout=30000)
                await playwright.expect(control).to_have_value('LATER')
                await playwright.expect(source).to_have_attribute('aria-pressed','true')
                await playwright.expect(page.locator('#simple-save-state')).to_contain_text('Unsaved')
                await page.unroute('**/save-integration',delay_response)
                await page.click('#simple-save')
                await playwright.expect(page.locator('#simple-save-state')).to_contain_text('Saved for all inspections',timeout=30000)
                await page.reload()
                await page.locator('#avatar-button').click()
                await page.click('#avatar-menu-option-admin');await page.click('#admin-tab-integrations')
                await page.locator('[data-template-key="compliance"] > summary').click()
                await page.get_by_role('button',name='Open Compliance Form',exact=True).click()
                await playwright.expect(control).to_have_value('LATER')
                await page.locator(f'#simple-targets [data-target="{target["id"]}"]').click()
                await playwright.expect(source).to_have_attribute('aria-pressed','true')
            finally:
                release.set()
                await browser.close()
    asyncio.run(check())
