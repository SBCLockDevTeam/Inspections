"""Inspection tabs preserve values and expose one section at a time."""
import asyncio
import io
import json
import os
import socket
import threading
import time
from datetime import datetime, timezone
from uuid import uuid4

import pytest

pytest.importorskip('fastapi')
pytest.importorskip('sqlalchemy')
uvicorn = pytest.importorskip('uvicorn')
playwright = pytest.importorskip('playwright.async_api')
pytestmark = pytest.mark.skipif(os.getenv('INSPECTIONS_RUN_BROWSER_TESTS') != '1', reason='Opt-in browser regression')


def test_inspection_tabs(tmp_path, monkeypatch):
    monkeypatch.setenv('DATABASE_URL', f"sqlite:///{tmp_path / 'sync.db'}")
    from alarm_inspection.api.app import create_app
    from alarm_inspection.storage import open_store, User, Inspection, PointList, PointListDecision, InspectionTask
    app = create_app()
    inspection_id, list_id, point_id, task_id, text_id, select_id = (str(uuid4()) for _ in range(6))
    with open_store().begin() as session:
        session.query(User).one().force_password_reset = False
        session.add(Inspection(id=inspection_id, store_number='SYNC', address='Original', city='Norfolk', state='VA', inspector_name='Original inspector', start_date=datetime(2026, 10, 1).date(), completion_date=datetime(2026, 10, 2).date(), created_at=datetime.now(timezone.utc)))
        session.add(PointList(id=list_id, inspection_id=inspection_id, category='Fire', filename='test.xlsx', path='/tmp/test.xlsx', accepted_at=datetime.now(timezone.utc)))
        session.add(PointListDecision(id=point_id, inspection_id=inspection_id, point_list_id=list_id, address=1, text='Smoke', location='Lobby', accepted=True, deleted=False))
        session.add(InspectionTask(id=task_id, text='Notify station', text_key='notify station', section='compliance', position=1, active=True, created_at=datetime.now(timezone.utc)))
        session.add(InspectionTask(id=text_id, text='Battery voltage', text_key='battery voltage', section='compliance', input_type='textbox', position=2, active=True, created_at=datetime.now(timezone.utc)))
        session.add(InspectionTask(id=select_id, text='Door count', text_key='door count', section='compliance', input_type='dropdown', options_json='["1","2"]', position=3, active=True, created_at=datetime.now(timezone.utc)))
    sock = socket.socket(); sock.bind(('127.0.0.1', 0))
    server = uvicorn.Server(uvicorn.Config(app, log_level='error'))
    thread = threading.Thread(target=server.run, kwargs={'sockets': [sock]}, daemon=True); thread.start()
    deadline = time.monotonic() + 5
    while not server.started and time.monotonic() < deadline: time.sleep(0.01)
    assert server.started

    async def check():
        async with playwright.async_playwright() as p:
            browser = await p.chromium.launch(headless=True, args=['--no-sandbox'])
            try:
                base = f'http://127.0.0.1:{sock.getsockname()[1]}'
                contexts = [await browser.new_context() for _ in range(2)]
                a, b = [await context.new_page() for context in contexts]
                errors = []
                for page in (a, b):
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    await page.goto(base)
                    await page.fill('#login-email', 'john.porter@securitybuildingcontrols.com')
                    await page.fill('#login-password', 'TestBootstrapPassword42!')
                    await page.locator('#login-form button').click()
                    await playwright.expect(page.locator('#home-screen')).to_be_visible()
                    await page.locator(f'#inspection-dashboard-body a[data-inspection-id="{inspection_id}"]').click()
                    await playwright.expect(page.locator('#inspection-screen')).to_be_visible()
                await playwright.expect(a.locator('#inspection-tabs [role="tab"]')).to_have_text(['Points', 'Panel', 'Store Data', 'NFPA 72', 'Compliance'])
                await playwright.expect(a.locator('.inspection-tab-panel:visible')).to_have_count(1)
                await playwright.expect(a.locator('#points-events-section')).to_be_visible()
                await a.click('#edit-table')
                point = a.locator('.device-type-cell input')
                await point.fill('Private point edit')
                await a.click('#inspection-tab-store-data')
                await playwright.expect(a.locator('#inspection-store-number')).to_be_visible()
                await playwright.expect(a.locator('#points-events-section')).to_be_hidden()
                await a.fill('#inspection-manager-name', 'Alex Manager')
                await a.fill('#inspection-store-phone-number', '(757) 555-0100 ext 42')
                await a.fill('#inspection-address', 'Saved through tabs')
                await playwright.expect(b.locator('#inspection-manager-name')).to_have_value('Alex Manager', timeout=12000)
                await playwright.expect(b.locator('#inspection-store-phone-number')).to_have_value('(757) 555-0100 ext 42', timeout=12000)

                await a.click('#inspection-tab-nfpa72')
                await playwright.expect(a.locator('#nfpa-empty-message')).to_be_visible()
                await playwright.expect(b.locator('#inspection-address')).to_have_value('Saved through tabs', timeout=12000)
                await a.click('#inspection-tab-compliance')
                checkbox = a.locator(f'#checklist-task-{task_id}-yes')
                await checkbox.check()
                await playwright.expect(a.locator('#checklist-message')).to_contain_text('saved')
                await a.select_option(f'#checklist-task-{select_id}', '2')
                await playwright.expect(a.locator('#checklist-message')).to_contain_text('saved')
                await a.fill(f'#checklist-task-{text_id}', '12.6')
                await a.locator(f'#checklist-task-{text_id}').press('Tab')
                await playwright.expect(a.locator('#checklist-message')).to_contain_text('saved')
                result = await a.request.get(base+f'/api/inspections/{inspection_id}/checklist')
                values = {task['id']: task['value'] for task in (await result.json())['tasks']}
                assert values[task_id] == 'Yes' and values[text_id] == '12.6' and values[select_id] == '2'
                for width in (1280, 390, 320):
                    await a.set_viewport_size({'width': width, 'height': 844})
                    boxes = await a.locator('#compliance-fields > .compact-field').evaluate_all('(els) => els.map(el => { const r = el.getBoundingClientRect(); return {x:r.x,y:r.y,bottom:r.bottom}; })')
                    assert len({round(r['x']) for r in boxes}) == 1
                    assert all(boxes[i+1]['y'] - boxes[i]['bottom'] == 2 for i in range(len(boxes)-1))
                    assert await a.locator('#compliance-fields > .compact-field').evaluate_all('''fields => fields.every(field => {
                        const label = field.querySelector('label, .inspection-task-description').getBoundingClientRect();
                        const control = field.querySelector('.task-checkbox-choices, input[type=text], select').getBoundingClientRect();
                        return control.left > label.right && control.right <= field.getBoundingClientRect().right + 1
                            && Math.abs(label.y + label.height/2 - control.y - control.height/2) < 1;
                    })''')
                    assert await checkbox.locator('..').evaluate('el => el.getBoundingClientRect().height >= 44')
                    assert await a.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth')
                await a.set_viewport_size({'width':1280,'height':844})
                await a.click('#inspection-tab-points')
                await playwright.expect(point).to_have_value('Private point edit')
                await a.click('#inspection-tab-store-data')
                await a.click('#save-all-inspection')
                await playwright.expect(a.locator('#inspection-message')).to_contain_text('saved', timeout=12000)
                await playwright.expect(a.locator('#inspection-tab-store-data')).to_have_attribute('aria-selected', 'true')
                await a.click('#inspection-tab-points')
                result = await a.request.get(base+f'/api/inspections/{inspection_id}')
                assert (await result.json())['accepted_points'][0]['text'] == 'Private point edit'
                for key, selected in [('ArrowRight', 'panel'), ('End', 'compliance'), ('Home', 'points'), ('ArrowLeft', 'compliance')]:
                    await a.locator('#inspection-tabs [aria-selected="true"]').press(key)
                    await playwright.expect(a.locator('#inspection-tab-'+selected)).to_be_focused()
                    await playwright.expect(a.locator('#inspection-tab-'+selected)).to_have_attribute('aria-selected', 'true')
                    await playwright.expect(a.locator('.inspection-tab-panel:visible')).to_have_count(1)
                await a.evaluate("window.InspectionNavigation.reveal(document.querySelector('#inspection-address'))")
                await playwright.expect(a.locator('#store-data-section')).to_be_visible()
                await a.evaluate("window.InspectionNavigation.reveal(document.querySelector('#checklist-task-"+task_id+"-yes'))")
                await playwright.expect(a.locator('#checklist-section')).to_be_visible()
                await a.set_viewport_size({'width': 390, 'height': 844})
                for key in ['points', 'panel', 'store-data', 'nfpa72', 'compliance']:
                    await a.click('#inspection-tab-'+key)
                    await playwright.expect(a.locator('.inspection-tab-panel:visible')).to_have_count(1)
                    assert await a.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth')
                assert not errors
            finally: await browser.close()
    try: asyncio.run(check())
    finally:
        server.should_exit = True; thread.join(timeout=5); sock.close()
