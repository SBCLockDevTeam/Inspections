"""Administration choice editing and captured values across independent devices."""
import asyncio
import json
import os
import socket
import threading
import time

import pytest

uvicorn = pytest.importorskip('uvicorn')
playwright = pytest.importorskip('playwright.async_api')
pytestmark = pytest.mark.skipif(os.getenv('INSPECTIONS_RUN_BROWSER_TESTS') != '1', reason='Opt-in browser regression')


def test_admin_choices_and_typed_checklist_values_sync(tmp_path, monkeypatch):
    monkeypatch.setenv('DATABASE_URL', f"sqlite:///{tmp_path / 'typed-browser.db'}")
    from alarm_inspection.api.app import create_app
    from alarm_inspection.storage import open_store, User, InspectionChecklistDecision
    app = create_app()
    with open_store().begin() as session: session.query(User).one().force_password_reset = False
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
                pages = [await browser.new_page() for _ in range(3)]
                a, b, c = pages; errors = []
                for page in pages:
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    await page.goto(base); await page.fill('#login-email', 'john.porter@securitybuildingcontrols.com'); await page.fill('#login-password', 'TestBootstrapPassword42!')
                    await page.locator('#login-form button').click()
                    await playwright.expect(page.locator('#home-screen')).to_be_visible()
                response = await a.request.post(base+'/api/inspections/blank', data={'store_number':'TYPED','address':'Test','city':'Norfolk','state':'VA','start_date':'2026-10-01','completion_date':'2026-10-02'})
                inspection_id = (await response.json())['id']
                await a.request.put(base+f'/api/inspections/{inspection_id}/nfpa-forms/original', data={'name':'Existing NFPA 72','category':'Fire'})
                await a.locator('#avatar-button').click(); await a.click('#avatar-menu-option-admin'); await a.click('#admin-tab-compliance')
                await playwright.expect(a.locator('#admin-tab-compliance')).to_have_text('Compliance')
                for label, kind in [('Restore system','checkbox'),('Panel serial','textbox'),('Condition','dropdown'),('Store contact','textbox')]:
                    section = 'nfpa72' if label=='Panel serial' else 'store_data' if label=='Store contact' else 'compliance'
                    await a.click('#admin-tab-' + {'store_data':'store-data', 'nfpa72':'nfpa72', 'compliance':'compliance'}[section])
                    group = a.locator(f'.admin-data-section[data-section="{section}"]')
                    await group.locator('.add-data-task').click()
                    draft = group.locator('tbody tr').last
                    await draft.locator('.admin-task-text').fill(label); await draft.locator('.admin-task-type').select_option(kind)
                    if kind == 'dropdown':
                        choices = draft.locator('.task-option-input')
                        await choices.nth(0).fill('Ready'); await draft.locator('.add-task-choice').click(); await choices.nth(1).fill('Remove me')
                        await draft.locator('.remove-task-choice').nth(1).click()
                        await draft.locator('.add-task-choice').click(); await choices.nth(1).fill('Needs repair')
                        await playwright.expect(draft.locator('.move-task-choice-up').first).to_be_disabled()
                        await playwright.expect(draft.locator('.move-task-choice-down').last).to_be_disabled()
                        await draft.locator('.move-task-choice-up').last.click()
                        assert await choices.evaluate_all('(inputs)=>inputs.map(el=>el.value)') == ['Needs repair','Ready']
                        await draft.locator('.move-task-choice-down').first.click()
                    await draft.locator('.save-data-task').click(); await playwright.expect(a.locator('#inspection-tasks-message')).to_have_text('Task added.')
                tasks = (await (await a.request.get(base+'/api/admin/inspection-tasks')).json())['tasks']
                ids = {task['text']:task['id'] for task in tasks}
                assert next(task for task in tasks if task['text']=='Condition')['options'] == ['Ready','Needs repair']
                for page in (b,c):
                    await page.click('#home-menu-button'); await page.click('#refresh-inspections'); await page.locator(f'#inspection-dashboard-body a[data-inspection-id="{inspection_id}"]').click()
                    await playwright.expect(page.locator('#inspection-screen')).to_be_visible()
                assert await b.locator(f'#export-form-details-section #checklist-task-{ids["Panel serial"]}').count()==1
                assert await b.locator(f'#checklist-section #checklist-task-{ids["Panel serial"]}').count()==0
                store_contact=f'#checklist-task-{ids["Store contact"]}'
                assert await b.locator('#store-data-section '+store_contact).count()==1
                await b.click('#inspection-tab-store-data');await b.fill(store_contact,'Store contact value');await b.locator(store_contact).press('Tab')
                await playwright.expect(c.locator(store_contact)).to_have_value('Store contact value',timeout=12000)
                assert await b.locator('#inspection-store-number').input_value()=='TYPED'
                await b.locator('#inspection-address').fill('Private native address')
                assert (await b.request.post(base+'/api/admin/inspection-tasks',data={'text':'New shared field','input_type':'textbox','section':'nfpa72'})).status==201
                await b.click('#inspection-tab-nfpa72');await playwright.expect(b.locator('#nfpa72-fields')).to_contain_text('New shared field', timeout=12000)
                await playwright.expect(b.locator('#inspection-address')).to_have_value('Private native address')
                await b.click('#inspection-tab-store-data');await b.locator('#inspection-address').fill('Test')

                text = f'#checklist-task-{ids["Panel serial"]}'; dropdown = f'#checklist-task-{ids["Condition"]}'; checkbox = f'#checklist-task-{ids["Restore system"]}-yes'
                await b.click('#inspection-tab-compliance');await b.locator(checkbox).check(); await b.click('#inspection-tab-nfpa72');await b.fill(text,'SN-0042'); await b.locator(text).press('Tab')
                await b.click('#inspection-tab-compliance');await b.select_option(dropdown,'Ready'); await b.locator('#inspection-name').click()
                await playwright.expect(c.locator(text)).to_have_value('SN-0042',timeout=12000)
                await playwright.expect(c.locator(dropdown)).to_have_value('Ready',timeout=12000)
                await playwright.expect(c.locator(checkbox)).to_be_checked(timeout=12000)
                choices = f'#checklist-task-{ids["Restore system"]}'
                await playwright.expect(b.locator('.task-checkbox-choices input')).to_have_count(3)
                assert await b.locator('.task-checkbox-choices label').all_text_contents() == ['Yes', 'No', 'NA']
                # Each answer replaces the previous one and synchronizes to other devices.
                await c.click('#inspection-tab-compliance');await c.locator(choices+'-no').check()
                await playwright.expect(b.locator(choices+'-no')).to_be_checked(timeout=12000)
                await playwright.expect(b.locator(checkbox)).not_to_be_checked()
                await c.locator(choices+'-na').focus(); await c.locator(choices+'-na').press('Space')
                await playwright.expect(b.locator(choices+'-na')).to_be_checked(timeout=12000)
                await playwright.expect(b.locator(choices+'-no')).not_to_be_checked()
                await playwright.expect(b.locator('#checklist-progress')).to_have_text('2 of 2 complete')
                await c.locator(choices+'-na').uncheck()
                await playwright.expect(b.locator('.task-checkbox-choices input:checked')).to_have_count(0,timeout=12000)
                await playwright.expect(b.locator('#checklist-progress')).to_have_text('1 of 2 complete')
                await b.locator(checkbox).check()
                await playwright.expect(c.locator(checkbox)).to_be_checked(timeout=12000)
                # Failed saves preserve the private selection and keep the boxes usable.
                async def reject_checkbox(route):
                    await route.fulfill(status=422,json={'detail':'Test save failure'})
                await b.route('**/checklist/'+ids['Restore system'],reject_checkbox)
                await b.locator(choices+'-no').check()
                await playwright.expect(b.locator('#checklist-message')).to_have_text('Test save failure')
                await playwright.expect(b.locator(checkbox)).not_to_be_checked()
                await playwright.expect(b.locator(choices+'-no')).to_be_checked()
                await playwright.expect(b.locator(checkbox)).to_be_enabled()
                await b.unroute('**/checklist/'+ids['Restore system'],reject_checkbox)
                await b.locator(checkbox).check()  # Explicitly restore the last saved choice.
                await c.click('#inspection-tab-nfpa72');await c.fill(text,'Private draft')
                await b.click('#inspection-tab-nfpa72');await b.fill(text,'Shared value'); await b.locator(text).press('Tab')
                await asyncio.sleep(3.5)
                await playwright.expect(c.locator(text)).to_have_value('Private draft')
                # Header Save rejects stale answers and preserves the private draft.
                await c.click('#save-all-inspection')
                await playwright.expect(c.locator('#checklist-message')).to_contain_text('changed')
                await playwright.expect(c.locator(text)).to_have_value('Private draft')
                await playwright.expect(b.locator(text)).to_have_value('Shared value')
                # Explicitly review the current saved answer before applying the private value.
                await c.reload();await c.locator(f'#inspection-dashboard-body a[data-inspection-id="{inspection_id}"]').click()
                await c.click('#inspection-tab-nfpa72');await playwright.expect(c.locator(text)).to_have_value('Shared value')
                await c.fill(text,'Private draft');await c.locator(text).press('Tab')
                await playwright.expect(b.locator(text)).to_have_value('Private draft',timeout=12000)
                # Returning to administration must not expose stale rows during its request.
                await a.click('#home-link')
                await a.locator('#avatar-button').click(); await a.click('#avatar-menu-option-admin')
                async def delayed_tasks(route):
                    await asyncio.sleep(0.4)
                    await route.continue_()
                await a.route('**/api/admin/inspection-tasks', delayed_tasks)
                await a.click('#admin-tab-compliance')
                await playwright.expect(a.locator('#inspection-tasks-message')).to_contain_text('Loading inspection tasks...')
                row = a.locator(f'tr[data-task-id="{ids["Condition"]}"]')
                await playwright.expect(row.locator('.save-data-task')).to_be_disabled()
                await playwright.expect(row.locator('.toggle-task-choices')).to_have_text('2 choices')
                await row.locator('.toggle-task-choices').click()
                for width in (768, 1024, 1280):
                    await a.set_viewport_size({'width': width, 'height': 840})
                    assert await row.evaluate('''row => {
                        const scroll = row.closest('.table-scroll');
                        return scroll.scrollWidth <= scroll.clientWidth + 1
                            && row.querySelector('.admin-task-default').offsetWidth > 100
                            && row.querySelector('.task-option-input').offsetWidth > 90;
                    }''')
                choices = row.locator('.task-option-input')
                default = row.locator('.admin-task-default')
                await default.select_option('Ready')
                await choices.first.fill('In service')
                await playwright.expect(default).to_have_value('In service')
                await row.locator('.remove-task-choice').first.click()
                await playwright.expect(default).to_have_value('')
                await row.locator('.undo-choice').click()
                await playwright.expect(default).to_have_value('In service')
                await choices.last.press('Enter')
                await choices.last.fill(' IN   service ')
                await row.locator('.toggle-task-choices').click()
                await row.locator('.save-data-task').click()
                await playwright.expect(row.locator('.choice-feedback')).to_contain_text('unique')
                await playwright.expect(choices.last).to_be_focused()
                await row.locator('.remove-task-choice').last.click()
                await choices.first.press('Alt+ArrowDown')
                await playwright.expect(default).to_have_value('In service')
                await choices.last.press('Alt+ArrowUp')
                await choices.first.fill('Ready')
                await default.select_option('')
                await playwright.expect(row.locator('.save-data-task')).to_be_disabled()
                await row.locator('.move-task-choice-up').last.click()
                await asyncio.sleep(3.5)
                assert await row.locator('.task-option-input').evaluate_all('(inputs)=>inputs.map(el=>el.value)') == ['Needs repair','Ready']
                await row.locator('.save-data-task').click()
                await playwright.expect(a.locator('#inspection-tasks-message')).to_have_text('Task updated.')
                await playwright.expect(b.locator(dropdown+' option')).to_have_text(['Select...','Needs repair','Ready'],timeout=12000)
                await playwright.expect(c.locator(dropdown)).to_have_value('Ready')
                with open_store()() as session:
                    answer = session.query(InspectionChecklistDecision).filter_by(task_id=ids['Condition']).one()
                    assert answer.value == 'Ready' and json.loads(answer.options_json) == ['Ready','Needs repair']
                # Persisted order survives reopening administration.
                await a.click('#home-link')
                await a.locator('#avatar-button').click(); await a.click('#avatar-menu-option-admin'); await a.click('#admin-tab-compliance')
                await playwright.expect(row.locator('.task-option-input').first).to_have_value('Needs repair')
                await row.locator('.toggle-task-choices').click()
                await row.locator('.remove-task-choice').last.click(); await row.locator('.add-task-choice').click(); await row.locator('.task-option-input').last.fill('Not tested')
                await row.locator('.save-data-task').click()
                await playwright.expect(a.locator('#inspection-tasks-message')).to_have_text('Task updated.')
                await b.locator('#inspection-name').click()
                await playwright.expect(b.locator(dropdown+' option:checked')).to_have_text('Ready (removed choice)',timeout=12000)
                await b.click('#inspection-tab-compliance');await b.select_option(dropdown,'Not tested'); await b.locator('#inspection-name').click()
                await playwright.expect(c.locator(dropdown)).to_have_value('Not tested',timeout=12000)
                await c.reload(); await playwright.expect(c.locator('#home-screen')).to_be_visible(); await c.locator(f'#inspection-dashboard-body a[data-inspection-id="{inspection_id}"]').click()
                await playwright.expect(c.locator(text)).to_have_value('Private draft')
                await playwright.expect(c.locator(dropdown)).to_have_value('Not tested')
                await playwright.expect(c.locator(checkbox)).to_be_checked()
                await c.set_viewport_size({'width':390,'height':1000})
                await c.click('#inspection-tab-compliance')
                assert await c.locator('#checklist-section').evaluate('(el)=>el.scrollWidth<=el.clientWidth')
                assert errors == []
            finally: await browser.close()
    try: asyncio.run(check())
    finally: server.should_exit = True; thread.join(timeout=5); sock.close()


def test_data_sections_defaults_drag_delete_and_private_edits(tmp_path, monkeypatch):
    monkeypatch.setenv('DATABASE_URL', f"sqlite:///{tmp_path / 'sections-browser.db'}")
    from alarm_inspection.api.app import create_app
    from alarm_inspection.storage import open_store, User, InspectionChecklistDecision
    app = create_app()
    with open_store().begin() as session: session.query(User).one().force_password_reset = False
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
                page = await browser.new_page(); errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                await page.goto(base); await page.fill('#login-email', 'john.porter@securitybuildingcontrols.com'); await page.fill('#login-password', 'TestBootstrapPassword42!')
                await page.locator('#login-form button').click(); await playwright.expect(page.locator('#home-screen')).to_be_visible()
                inspection = (await (await page.request.post(base+'/api/inspections/blank', data={'store_number':'DEFAULTS','address':'Test','city':'Norfolk','state':'VA','start_date':'2026-10-01','completion_date':'2026-10-02'})).json())['id']
                await page.request.put(base+f'/api/inspections/{inspection}/nfpa-forms/original', data={'name':'Existing NFPA 72','category':'Fire'})
                await page.locator('#avatar-button').click(); await page.click('#avatar-menu-option-admin'); await page.click('#admin-tab-compliance')
                assert await page.locator('.admin-data-section > summary > span').all_text_contents() == ['Store Data','NFPA 72','Compliance']
                await page.click('#admin-tab-store-data')
                native = page.locator('.admin-data-section[data-section="store_data"]')
                await playwright.expect(native.locator('tbody tr[data-task-id]')).to_have_count(11)
                await page.set_viewport_size({'width': 768, 'height': 844})
                store_type = native.locator('tr[data-task-id="builtin:store_type"]')
                save = store_type.locator('.save-data-task')
                await playwright.expect(save).to_be_disabled()
                await store_type.locator('.toggle-task-choices').click()
                await store_type.locator('.task-option-input').first.fill('Warehouse')
                await store_type.locator('.admin-task-default').select_option('Warehouse')
                await playwright.expect(save).to_be_enabled()
                assert await native.locator('.table-scroll').evaluate('el => el.scrollWidth <= el.clientWidth')
                await save.click()
                await playwright.expect(save).to_be_disabled()
                await playwright.expect(page.locator('#inspection-tasks-message')).to_have_text('Task updated.')
                await page.click('#admin-tab-compliance')
                await page.click('#admin-tab-store-data')
                await playwright.expect(store_type.locator('.admin-task-default')).to_have_value('Warehouse')
                await playwright.expect(page.locator('#inspection-tasks-message')).to_be_empty()
                await page.set_viewport_size({'width': 1280, 'height': 900})
                state = native.locator('tr[data-task-id="builtin:state"]')
                await state.locator('.admin-task-default').fill('ZZ')
                await state.locator('.save-data-task').click()
                await playwright.expect(state.locator('.task-save-error')).to_contain_text('valid two-letter state')
                await state.locator('.admin-task-default').fill('VA')
                await state.locator('.save-data-task').click()
                await playwright.expect(native.locator('tr[data-task-id="builtin:state"].task-modified')).to_have_count(0)
                await playwright.expect(state.locator('.task-save-error')).to_be_empty()
                manager = native.locator('tr[data-task-id="builtin:manager_name"]')
                await manager.locator('.admin-task-type').select_option('checkbox')
                await manager.locator('.admin-task-default').select_option('Yes')
                await manager.locator('.save-data-task').click()
                await playwright.expect(native.locator('tr[data-task-id="builtin:manager_name"].task-modified')).to_have_count(0)
                inspector = native.locator('tr[data-task-id="builtin:inspector_name"]')
                await inspector.locator('.admin-task-text').fill('Lead Inspector')
                await inspector.locator('.admin-task-default').fill('Office technician')
                await playwright.expect(inspector.locator('.admin-task-type')).to_have_value('textbox')
                await playwright.expect(inspector.locator('.delete-data-task')).to_be_hidden()
                await inspector.locator('.admin-task-default').press('Enter')
                await playwright.expect(native.locator('tr[data-task-id="builtin:inspector_name"].task-modified')).to_have_count(0)
                await inspector.locator('.admin-task-type').select_option('dropdown')
                await inspector.locator('.task-option-input').fill('Office technician')
                await inspector.locator('.admin-task-default').select_option('Office technician')
                await inspector.locator('.save-data-task').click()
                await playwright.expect(native.locator('tr[data-task-id="builtin:inspector_name"].task-modified')).to_have_count(0)
                await playwright.expect(inspector.locator('.toggle-task-choices')).to_have_text('1 choice')
                await playwright.expect(page.locator('#inspection-tasks-message')).to_have_text('Task updated.')
                await playwright.expect(inspector.locator('.delete-data-task')).to_be_hidden()
                await inspector.locator('.task-drag-handle').drag_to(
                    native.locator('tr[data-task-id="builtin:store_number"]'),
                    target_position={'x': 16, 'y': 5})
                await playwright.expect(native.locator('tbody tr').first).to_have_attribute('data-task-id','builtin:inspector_name')
                await playwright.expect(native.locator('tr[data-task-id="builtin:start_date"] .admin-task-default')).to_have_attribute('type','date')

                assert await page.locator('#inspection-task-section,.admin-task-order').count() == 0
                await page.click('#admin-tab-nfpa72')
                group = page.locator('.admin-data-section[data-section="nfpa72"]')
                await group.locator('summary').click(); assert not await group.get_attribute('open')
                # Add in a collapsed heading opens the section and appends an editable row.
                await group.locator('.add-data-task').click()
                draft = group.locator('tbody tr').last
                await draft.locator('.admin-task-text').fill('Panel condition')
                await playwright.expect(group.locator('thead th')).to_have_text(
                    ['', 'Label', 'Type', 'Choices', 'Default', 'Active', 'Actions'])
                await draft.locator('.admin-task-type').select_option('dropdown')
                await playwright.expect(draft.locator('.toggle-task-choices')).to_have_attribute('aria-expanded', 'true')
                await draft.locator('.task-option-input').fill('Ready')
                await draft.locator('.add-task-choice').click(); await draft.locator('.task-option-input').last.fill('Repair')
                await draft.locator('.admin-task-default').select_option('Ready')
                await draft.locator('.save-data-task').click(); await playwright.expect(page.locator('#inspection-tasks-message')).to_have_text('Task added.')
                await playwright.expect(group.locator('tbody tr').last.locator('.save-data-task')).to_be_disabled()
                for name, value in [('First check','NA'),('Second check','Yes'),('Third check','No')]:
                    await group.locator('.add-data-task').click(); row = group.locator('tbody tr').last
                    await row.locator('.admin-task-text').fill(name)
                    assert await row.locator('.admin-task-default option').all_text_contents() == ['None','Yes','No','NA']
                    await row.locator('.admin-task-default').select_option(value)
                    await row.locator('.save-data-task').click()
                    await playwright.expect(group.locator('tbody tr:not([data-task-id])')).to_have_count(0)
                    await playwright.expect(page.locator('#inspection-tasks-message')).to_have_text('Task added.')
                tasks = (await (await page.request.get(base+'/api/admin/inspection-tasks')).json())['tasks']; ids = {task['text']: task['id'] for task in tasks}
                first = group.locator(f'tr[data-task-id="{ids["First check"]}"]')
                second = group.locator(f'tr[data-task-id="{ids["Second check"]}"]')
                third = group.locator(f'tr[data-task-id="{ids["Third check"]}"]')
                # Saving one row must preserve private edits in other rows and appended drafts.
                await first.locator('.admin-task-text').fill('Private edited check')
                await group.locator('.add-data-task').click(); draft = group.locator('tbody tr:not([data-task-id])')
                await draft.locator('.admin-task-text').fill('New draft')
                await second.locator('.admin-task-default').select_option('No'); await second.locator('.save-data-task').click()
                await playwright.expect(page.locator('#inspection-tasks-message')).to_have_text('Task updated.')
                await playwright.expect(first.locator('.admin-task-text')).to_have_value('Private edited check')
                await playwright.expect(draft.locator('.admin-task-text')).to_have_value('New draft')
                # Browser drag persists order while retaining both private edits.
                await third.locator('.task-drag-handle').drag_to(
                    first, target_position={'x': 16, 'y': 5})
                await playwright.expect(page.locator('#inspection-tasks-message')).to_have_text('Task order saved.')
                ordered = (await (await page.request.get(base+'/api/admin/inspection-tasks')).json())['tasks']
                assert [task['text'] for task in ordered] == ['Panel condition','Third check','First check','Second check']
                await playwright.expect(first.locator('.admin-task-text')).to_have_value('Private edited check')
                await third.locator('.task-drag-handle').focus(); await third.locator('.task-drag-handle').press('Alt+ArrowDown')
                await playwright.expect(group.locator('tbody tr[data-task-id]').nth(2)).to_have_attribute('data-task-id', ids['Third check'])
                await playwright.expect(group.locator('tbody')).not_to_have_attribute('data-reordering', 'true')
                # A failed reorder restores the DOM and does not affect private edits.
                async def reject_order(route): await route.fulfill(status=409, json={'detail':'Section order changed on another device.'})
                await page.route('**/inspection-tasks/order', reject_order)
                await third.locator('.task-drag-handle').press('Alt+ArrowUp')
                await playwright.expect(page.locator('#inspection-tasks-message')).to_have_text('Section order changed on another device.')
                await playwright.expect(group.locator('tbody tr[data-task-id]').nth(2)).to_have_attribute('data-task-id', ids['Third check'])
                await page.unroute('**/inspection-tasks/order', reject_order)
                await draft.locator('.delete-data-task').click()
                await first.locator('.save-data-task').click(); await playwright.expect(page.locator('#inspection-tasks-message')).to_have_text('Task updated.')
                # Delete cancels cleanly, then hides the task but retains its stable definition.
                page.once('dialog', lambda dialog: dialog.dismiss()); await second.locator('.delete-data-task').click(); await playwright.expect(second).to_be_visible()
                page.once('dialog', lambda dialog: dialog.accept()); await second.locator('.delete-data-task').click()
                await playwright.expect(second).to_be_hidden()
                await page.locator('#show-inactive-tasks').check(); await playwright.expect(second).to_be_visible()
                await second.locator('.admin-task-active').check(); await second.locator('.save-data-task').click()
                await playwright.expect(page.locator('#inspection-tasks-message')).to_have_text('Task updated.')
                await page.locator('#show-inactive-tasks').uncheck(); await playwright.expect(second).to_be_visible()
                # A textbox has a free-text default, placed in the correct section.
                await page.click('#admin-tab-store-data')
                store_group = page.locator('.admin-data-section[data-section="store_data"]')
                await store_group.locator('.add-data-task').click(); store_draft = store_group.locator('tbody tr').last
                await store_draft.locator('.admin-task-text').fill('Store contact'); await store_draft.locator('.admin-task-type').select_option('textbox')
                await store_draft.locator('.admin-task-default').fill('Office'); await store_draft.locator('.save-data-task').click()
                await playwright.expect(page.locator('#inspection-tasks-message')).to_have_text('Task added.')
                for index in range(3):
                    response = await page.request.post(base+'/api/admin/inspection-tasks',data={'text':f'Compliance field {index}','section':'compliance','input_type':'textbox'})
                    assert response.status==201
                await page.click('#home-link')
                await page.click('#home-menu-button'); await page.click('#start-create')
                await playwright.expect(page.locator('#new-inspection-form [name="start_date"], #new-inspection-form [name="completion_date"]')).to_have_count(0)
                await playwright.expect(page.locator('#new-inspector')).to_have_value('Office technician')
                await playwright.expect(page.locator('#new-manager-name + .native-checkbox-choices input[value="Yes"]')).to_be_checked()
                await playwright.expect(page.locator('#new-store-type')).to_have_value('Warehouse')
                assert 'Walmart - Supercenter' not in await page.locator('#new-store-type option').all_text_contents()
                await playwright.expect(page.locator('label[for="new-inspector"]')).to_have_text('Lead Inspector:')
                await page.click('#cancel-new-inspection')
                await page.click('#home-menu-button'); await page.click('#refresh-inspections'); await page.locator(f'#inspection-dashboard-body a[data-inspection-id="{inspection}"]').click()
                await playwright.expect(page.locator('#inspection-inspector')).to_have_value('')
                await playwright.expect(page.locator('#inspection-store-type')).to_have_value('Walmart - Supercenter')
                await playwright.expect(page.locator('#inspection-store-type option[data-retired]')).to_have_count(1)
                await playwright.expect(page.locator('#inspection-store-type option[value="Warehouse"]')).to_have_text('Warehouse')
                await playwright.expect(page.locator('#inspection-city')).to_have_value('Norfolk')
                await playwright.expect(page.locator('label[for="inspection-inspector"]')).to_have_text('Lead Inspector:')
                await playwright.expect(page.locator('#store-data-fields > .compact-field').first).to_have_attribute('data-inspection-field','inspector_name')
                for selector, tab in (('#store-data-fields','store-data'),('#nfpa72-fields','nfpa72'),('#compliance-fields','compliance')):
                    await page.click('#inspection-tab-'+tab)
                    geometry=await page.locator(selector+' > .compact-field').evaluate_all('(fields)=>fields.slice(0,3).map(el=>{const r=el.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width}})')
                    assert len(geometry)==3
                    if tab == 'compliance':
                        assert len({round(r['x']) for r in geometry})==1
                        assert geometry[0]['y'] < geometry[1]['y'] < geometry[2]['y']
                    else:
                        assert len({round(r['x']) for r in geometry})==3
                        assert max(r['y'] for r in geometry)-min(r['y'] for r in geometry)<2
                    assert await page.locator(selector).evaluate('el=>getComputedStyle(el).backgroundColor')=='rgb(248, 251, 255)'
                await page.screenshot(path=str(tmp_path/'inspection-three-columns.png'),full_page=True)
                await page.click('#inspection-tab-store-data')
                manager_no = page.locator('#inspection-manager-name + .native-checkbox-choices input[value="No"]')
                await playwright.expect(manager_no).not_to_be_checked()
                async with page.expect_response(lambda response: response.request.method == 'PATCH' and response.url.endswith(f'/inspections/{inspection}')):
                    await manager_no.check()
                async with page.expect_response(lambda response: response.request.method == 'PATCH'
                                                and response.url.endswith(f'/inspections/{inspection}')
                                                and 'inspector_name' in response.request.post_data_json):
                    await page.locator('#inspection-inspector').select_option('Office technician')
                await playwright.expect(page.locator('#inspection-message')).to_have_text('Inspection details saved.')
                saved = await (await page.request.get(base+f'/api/inspections/{inspection}')).json()
                assert saved['inspector_name'] == 'Office technician'
                assert saved['manager_name'] == 'No'

                await playwright.expect(page.locator(f'#checklist-task-{ids["Panel condition"]}')).to_have_value('Ready')
                await playwright.expect(page.locator(f'#checklist-task-{ids["First check"]}-na')).to_be_checked()
                await playwright.expect(page.locator(f'#checklist-task-{ids["Second check"]}-no')).to_be_checked()
                await playwright.expect(page.locator(f'#checklist-task-{ids["Third check"]}-no')).to_be_checked()
                with open_store()() as session: assert session.query(InspectionChecklistDecision).count() == 0
                # An explicit clear remains cleared on reopening, without changing the default.
                await page.click('#inspection-tab-nfpa72')
                await page.locator(f'#checklist-task-{ids["First check"]}-na').uncheck()
                await playwright.expect(page.locator('#checklist-message')).to_contain_text('saved')
                await page.reload(); await playwright.expect(page.locator('#home-screen')).to_be_visible(); await page.locator(f'#inspection-dashboard-body a[data-inspection-id="{inspection}"]').click()
                await playwright.expect(page.locator(f'#checklist-task-{ids["First check"]}-na')).not_to_be_checked()
                assert errors == []
            finally: await browser.close()
    try: asyncio.run(check())
    finally: server.should_exit = True; thread.join(timeout=5); sock.close()
