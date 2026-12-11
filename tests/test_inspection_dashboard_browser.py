"""Dashboard sorting, live filtering, mobile access, and inspection navigation."""
import asyncio
import json
import os
import socket
import threading
import time
from datetime import date, datetime, timezone
from uuid import uuid4

import pytest

pytest.importorskip('fastapi')
pytest.importorskip('sqlalchemy')
uvicorn = pytest.importorskip('uvicorn')
playwright = pytest.importorskip('playwright.async_api')
pytestmark = pytest.mark.skipif(os.getenv('INSPECTIONS_RUN_BROWSER_TESTS') != '1', reason='Opt-in browser regression')


def test_dashboard_sort_filter_refresh_and_open(tmp_path, monkeypatch):
    monkeypatch.setenv('DATABASE_URL', f"sqlite:///{tmp_path / 'dashboard.db'}")
    from alarm_inspection.api.app import create_app
    from alarm_inspection.storage import open_store, User, Inspection
    app = create_app()
    ids = {key: str(uuid4()) for key in 'abcde'}
    data = [
        ('a', 'Inspection 2', 'Ready', 'Zoe', '2026-12-01', '2027-01-10', 'received'),
        ('b', 'Inspection 10', 'Impeded', 'Amy', '2026-01-02', '2026-12-31', 'received'),
        ('c', 'Alpha', 'In Progress', '', '2025-12-31', None, 'received'),
        ('d', 'Closed inspection', 'Closed', 'Amy', '2026-01-01', None, 'received'),
        ('e', 'Deleted inspection', 'Ready', 'Amy', '2026-01-01', None, 'deleted'),
    ]
    with open_store().begin() as session:
        session.query(User).one().force_password_reset = False
        for key, name, status, assigned, start, due, processing in data:
            session.add(Inspection(id=ids[key], custom_name=name, store_number={'a':'1234','b':'5678','c':'9012','d':'4321','e':'9999'}[key], address='Test address',
                city='Richmond' if key == 'b' else 'Norfolk', state='VA', inspector_name=assigned, start_date=date.fromisoformat(start),
                completion_date=date(2027, 1, 10), due_date=date.fromisoformat(due) if due else None,
                workflow_status=status, status=processing,
                reasons_json=json.dumps({'a': ['Return with Paperwork', 'Missing Signals'], 'b': ['Parts/Repairs Needed']}.get(key, [])),
                created_at=datetime.now(timezone.utc)))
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
                page = await browser.new_page()
                base = f'http://127.0.0.1:{sock.getsockname()[1]}'
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                await page.goto(base)
                await page.fill('#login-email', 'john.porter@securitybuildingcontrols.com')
                await page.fill('#login-password', 'TestBootstrapPassword42!')
                await page.locator('#login-form button').click()
                body = page.locator('#inspection-dashboard-body')
                await playwright.expect(body.locator('a')).to_have_count(3)
                await playwright.expect(page.locator('[data-inspection-sort]')).to_have_text([
                    'Inspection Name', 'Assigned', 'Status', 'Reason', 'Start Date', 'Due Date'])
                await playwright.expect(body.locator('tr').filter(has_text='Inspection 2').locator('td').nth(3)).to_have_text('Return with Paperwork; Missing Signals')
                await playwright.expect(body.locator('tr').filter(has_text='Alpha').locator('td').nth(3)).to_have_text('—')
                assert await body.locator('a').all_text_contents() == ['Inspection 10', 'Inspection 2', 'Alpha']
                assert await page.locator('#inspection-picker, #open-inspection').count() == 0
                open_box = await page.locator('#inspection-search').bounding_box()
                dashboard_box = await page.locator('#inspection-dashboard').bounding_box()
                assert dashboard_box['y'] > open_box['y'] + open_box['height']
                search = page.locator('#inspection-search')
                for query, expected in [('123', ['a']), ('NORF', ['a','c','d']), ('2026', ['b','a','d']),
                        ('Dec', ['a','c']), ('December 2026', ['a']), ('12/2026', ['a']),
                        ('2026-12', ['a']), ('1/2026', ['b','d']), ('January', ['b','d']),
                        ('Richmond 2026', ['b']), ('4321', ['d']), ('9999', []), ('no matches', [])]:
                    await search.fill(query)
                    await playwright.expect(body.locator('a')).to_have_count(len(expected))
                    assert await body.locator('a').evaluate_all('(links) => links.map(a => a.dataset.inspectionId)') == [ids[k] for k in expected]
                await playwright.expect(body).to_have_text('No inspections match your search.')
                await search.fill('4321')
                await body.get_by_role('link', name='Closed inspection').click()
                await playwright.expect(page.locator('#inspection-status')).to_have_value('Closed')
                await page.click('#home-link-from-inspection')
                await playwright.expect(search).to_have_value('4321')
                await search.fill('   ')
                await playwright.expect(body.locator('a')).to_have_count(3)
                await search.fill('')
                orders = {
                    'workflow_status': ('bca', 'acb'), 'inspector_name': ('bac', 'abc'),
                    'name': ('cab', 'bac'), 'reasons': ('bac', 'abc'), 'start_date': ('cba', 'abc'), 'due_date': ('bac', 'abc'),
                }
                for key, directions in orders.items():
                    button = page.locator(f'[data-inspection-sort="{key}"]')
                    for order, direction in zip(directions, ('ascending', 'descending')):
                        await button.click()
                        await playwright.expect(button.locator('..')).to_have_attribute('aria-sort', direction)
                        assert await body.locator('a').evaluate_all('(links) => links.map(a => a.dataset.inspectionId)') == [ids[k] for k in order]
                assert await body.locator('tr').first.locator('td').nth(5).inner_text() == '01/10/2027'
                await search.fill('2026')
                await playwright.expect(body.locator('a')).to_have_count(3)
                response = await page.request.patch(base+f'/api/inspections/{ids["a"]}/reasons', data={'reasons': ['Missing Signals'], 'expected_reasons': ['Return with Paperwork', 'Missing Signals']})
                assert response.ok
                await playwright.expect(body.locator('tr').filter(has_text='Inspection 2').locator('td').nth(3)).to_have_text('Missing Signals', timeout=12000)
                await playwright.expect(search).to_have_value('2026')
                await search.fill('')
                response = await page.request.patch(base+f'/api/inspections/{ids["b"]}/status', data={'workflow_status': 'Closed', 'expected_status': 'Impeded'})
                assert response.ok
                await playwright.expect(body.locator('a')).to_have_count(2, timeout=12000)
                await playwright.expect(page.locator('[data-inspection-sort="due_date"]').locator('..')).to_have_attribute('aria-sort', 'descending')
                await page.request.patch(base+f'/api/inspections/{ids["a"]}/name', data={'name': 'Zeta', 'expected_name': 'Inspection 2'})
                await playwright.expect(body.get_by_role('link', name='Zeta')).to_be_visible(timeout=12000)
                await page.set_viewport_size({'width': 390, 'height': 844})
                assert await page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth')
                await body.get_by_role('link', name='Zeta').click()
                await playwright.expect(page.locator('#inspection-screen')).to_be_visible()
                await playwright.expect(page.locator('#inspection-name')).to_have_text('Zeta')
                await playwright.expect(page.locator('#inspection-store-number')).to_have_value('1234')
                await page.select_option('#inspection-status', 'Closed')
                await playwright.expect(page.locator('#inspection-status-message')).to_have_text('Status saved.')
                await page.click('#home-link-from-inspection')
                await playwright.expect(body.locator('a')).to_have_text(['Alpha'])
                await page.request.delete(base+f'/api/inspections/{ids["c"]}')
                await playwright.expect(body).to_have_text('No non-closed inspections.', timeout=12000)
                assert not errors
            finally:
                await browser.close()
    try:
        asyncio.run(check())
    finally:
        server.should_exit = True; thread.join(timeout=5); sock.close()
