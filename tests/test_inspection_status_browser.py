"""Status changes save, synchronize, handle failures, and survive reopening."""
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


def test_inspection_status_browser(tmp_path, monkeypatch):
    monkeypatch.setenv('DATABASE_URL', f"sqlite:///{tmp_path / 'sync.db'}")
    from alarm_inspection.api.app import create_app
    from alarm_inspection.storage import open_store, User, Inspection, PointList, PointListDecision, InspectionTask
    app = create_app()
    inspection_id, list_id, point_id, task_id = (str(uuid4()) for _ in range(4))
    with open_store().begin() as session:
        session.query(User).one().force_password_reset = False
        session.add(Inspection(id=inspection_id, store_number='SYNC', address='Original', city='Norfolk', state='VA', inspector_name='Original inspector', start_date=datetime(2026, 10, 1).date(), completion_date=datetime(2026, 10, 2).date(), created_at=datetime.now(timezone.utc)))
        session.add(PointList(id=list_id, inspection_id=inspection_id, category='Fire', filename='test.xlsx', path='/tmp/test.xlsx', accepted_at=datetime.now(timezone.utc)))
        session.add(PointListDecision(id=point_id, inspection_id=inspection_id, point_list_id=list_id, address=1, text='Smoke', location='Lobby', accepted=True, deleted=False))
        session.add(InspectionTask(id=task_id, text='Notify station', text_key='notify station', position=1, active=True, created_at=datetime.now(timezone.utc)))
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
                    await page.select_option('#inspection-picker', inspection_id); await page.click('#open-inspection')
                    await playwright.expect(page.locator('#inspection-screen')).to_be_visible()
                for status in ('Closed', 'Ready', 'In Progress', 'Return Visit Needed', 'Impeded'):
                    await a.select_option('#inspection-status', status)
                    await playwright.expect(a.locator('#inspection-status-message')).to_have_text('Status saved.')
                    await playwright.expect(b.locator('#inspection-status')).to_have_value(status, timeout=12000)
                await a.set_viewport_size({'width': 1440, 'height': 900})
                from alarm_inspection.domain.inspection_status import InspectionReason
                from typing import get_args
                reasons = list(get_args(InspectionReason))
                await a.locator('#inspection-reasons-menu summary').click()
                await b.locator('#inspection-reasons-menu summary').click()
                for reason in reasons:
                    await a.get_by_role('checkbox', name=reason, exact=True).check()
                    await playwright.expect(a.locator('#inspection-reasons-message')).to_have_text('Reasons saved.')
                await playwright.expect(b.locator('#inspection-reasons-summary')).to_have_text('6 selected', timeout=12000)
                for reason in reasons:
                    await playwright.expect(b.get_by_role('checkbox', name=reason, exact=True)).to_be_checked()
                await a.route('**/api/inspections/*/reasons', lambda route: route.fulfill(status=503, json={'detail': 'Try again later.'}))
                await a.get_by_role('checkbox', name=reasons[0], exact=True).uncheck()
                await playwright.expect(a.locator('#inspection-reasons-message')).to_have_text('Try again later.')
                await playwright.expect(a.get_by_role('checkbox', name=reasons[0], exact=True)).to_be_checked()
                await a.unroute('**/api/inspections/*/reasons')
                await a.keyboard.press('Escape')
                await playwright.expect(a.locator('#inspection-reasons-options')).to_be_hidden()
                await a.set_viewport_size({'width': 390, 'height': 844})
                await a.locator('#inspection-reasons-menu summary').click()
                box = await a.locator('#inspection-reasons-options').bounding_box()
                assert box['x'] >= 0 and box['x'] + box['width'] <= 390
                for reason in reasons:
                    await a.get_by_role('checkbox', name=reason, exact=True).uncheck()
                    await playwright.expect(a.locator('#inspection-reasons-message')).to_have_text('Reasons saved.')
                await playwright.expect(a.locator('#inspection-reasons-summary')).to_have_text('None')
                await a.get_by_role('checkbox', name='Missing Signals', exact=True).check()
                await playwright.expect(a.locator('#inspection-reasons-message')).to_have_text('Reasons saved.')
                await a.reload()
                await a.select_option('#inspection-picker', inspection_id)
                await a.click('#open-inspection')
                await a.locator('#inspection-reasons-menu summary').click()
                await playwright.expect(a.get_by_role('checkbox', name='Missing Signals', exact=True)).to_be_checked()
                await a.keyboard.press('Escape')
                await a.set_viewport_size({'width': 1440, 'height': 900})
                rename_box = await a.locator('#rename-inspection').bounding_box()
                status_box = await a.locator('#inspection-status').bounding_box()
                assert abs((rename_box['y'] + rename_box['height']/2) - (status_box['y'] + status_box['height']/2)) < 2
                await a.route('**/api/inspections/*/status', lambda route: route.fulfill(status=503, json={'detail': 'Try again later.'}))
                await a.select_option('#inspection-status', 'Closed')
                await playwright.expect(a.locator('#inspection-status-message')).to_have_text('Try again later.')
                await playwright.expect(a.locator('#inspection-status')).to_have_value('Impeded')
                await a.unroute('**/api/inspections/*/status')
                await a.set_viewport_size({'width': 390, 'height': 844})
                await a.select_option('#inspection-status', 'Ready')
                await playwright.expect(a.locator('#inspection-status-message')).to_have_text('Status saved.')
                await a.reload()
                await a.select_option('#inspection-picker', inspection_id)
                await a.click('#open-inspection')
                await playwright.expect(a.locator('#inspection-status')).to_have_value('Ready')
                await a.set_viewport_size({'width': 1280, 'height': 900})
            finally: await browser.close()
    try: asyncio.run(check())
    finally:
        server.should_exit = True; thread.join(timeout=5); sock.close()
