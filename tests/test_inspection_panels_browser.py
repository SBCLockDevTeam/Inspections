"""Panel autosave, per-panel reviewed uploads and matching Administration tabs."""
import asyncio
import io
import os
import pytest
from openpyxl import Workbook
from playwright import async_api as playwright
from test_panel_category_browser import category_browser_app, panel_app
from test_pdf_integrations_browser import login

pytestmark = pytest.mark.skipif(os.getenv('INSPECTIONS_RUN_BROWSER_TESTS') != '1', reason='Opt-in real browser tests')


def test_panels_and_reviewed_upload(category_browser_app):
    base, inspection, store = category_browser_app
    async def check():
        async with playwright.async_playwright() as p:
            browser = await p.chromium.launch(headless=True, args=['--no-sandbox'])
            page, other = await browser.new_page(), await browser.new_page()
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            try:
                for tab in (page, other):
                    await login(tab, base)
                    await tab.locator(f'#inspection-dashboard-body a[data-inspection-id="{inspection}"]').click()
                await page.locator('#avatar-button').click(button='right'); await page.click('#avatar-menu-option-admin')
                await playwright.expect(page.locator('.admin-tabs button').nth(0)).to_have_text('Points')
                assert (await page.locator('.admin-tabs button').all_text_contents())[:5] == ['Points','Panel','Store Data','NFPA 72','Compliance']
                await page.click('#admin-tab-panel-types')
                await page.fill('#panel-type-name', 'Browser Panel')
                await page.click('#add-panel-type')
                await playwright.expect(page.locator('#panel-types-body')).to_contain_text('Browser Panel')
                for key, section in [('store-data','store_data'),('nfpa72','nfpa72'),('compliance','compliance')]:
                    await page.click('#admin-tab-' + key)
                    await playwright.expect(page.locator('.admin-data-section:visible')).to_have_count(1)
                    await playwright.expect(page.locator(f'.admin-data-section[data-section="{section}"]')).to_be_visible()
                await page.click('#admin-tab-points')
                await playwright.expect(page.locator('#admin-panel-points')).to_contain_text('Points Lists & Events')
                await page.click('#back-home-from-admin')
                await page.locator(f'#inspection-dashboard-body a[data-inspection-id="{inspection}"]').click()
                assert await page.locator('#inspection-menu-option-add-point-list').count() == 0
                await page.click('#inspection-tab-panel')
                await page.select_option('#inspection-panel-count', '4')
                await playwright.expect(page.locator('#inspection-panels details')).to_have_count(4)
                await page.select_option('#inspection-panel-count', '2')
                await playwright.expect(page.locator('#inspection-panels details')).to_have_count(2)
                await page.select_option('#panel-1-category', 'Browser Panel')
                await playwright.expect(page.locator('#panel-message')).to_have_text('Panels saved.')
                await page.fill('#panel-1-manufacturer', 'Acme')
                await page.fill('#panel-1-model', 'M100')
                await page.fill('#panel-1-firmware', '1.2.3')
                await page.click('#inspection-tab-points')
                await playwright.expect(other.locator('#panel-1-firmware')).to_have_value('1.2.3', timeout=12000)
                await playwright.expect(other.locator('#panel-1-model')).to_have_value('M100')
                await page.click('#inspection-tab-panel')
                await page.locator('details[data-panel-index="1"] summary').click()
                await page.select_option('#panel-2-category', 'Browser Panel')
                await playwright.expect(page.locator('#panel-message')).to_have_text('Panels saved.')
                await page.select_option('#inspection-panel-count', '1')
                await playwright.expect(page.locator('#panel-message')).to_contain_text('cannot be removed')
                await playwright.expect(page.locator('#inspection-panel-count')).to_have_value('2')
                await page.locator('[data-upload-panel="1"]').click()
                await playwright.expect(page.locator('#point-list-category')).to_have_value('Browser Panel')
                await playwright.expect(page.locator('#point-list-category')).to_be_disabled()
                book=Workbook(); book.active.append(['Point','Text']); book.active.append([1,'Smoke']); book.active.append([2,'Unassigned'])
                data=io.BytesIO(); book.save(data)
                await page.locator('input[name="points_files"]').set_input_files({'name':'synthetic.xlsx','mimeType':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','buffer':data.getvalue()})
                await page.click('#preview-list')
                await playwright.expect(page.locator('#preview-modal')).to_be_visible()
                await playwright.expect(page.locator('#preview-body tr')).to_have_count(2)
                await page.locator('#preview-body input').first.fill('Reviewed smoke')
                await page.locator('#preview-modal .delete-review-action').click()
                await page.locator('#preview-modal .save-review-action').click()
                await playwright.expect(page.locator('#inspection-screen')).to_be_visible()
                await playwright.expect(page.locator('#panel-section')).to_be_visible()
                await page.click('#inspection-tab-points')
                await playwright.expect(page.locator('#inspection-point-list-selector')).to_be_enabled()
                await playwright.expect(page.locator('#accepted-points-body')).to_contain_text('Reviewed smoke')
                await playwright.expect(page.locator('#inspection-point-list-selector')).to_contain_text('Browser Panel - 0042 - Norfolk')
                saved = await (await page.request.get(base+f'/api/inspections/{inspection}')).json()
                assert saved['panels'][0]['point_list_id'] is None
                assert saved['panels'][1]['point_list_id'] == saved['point_lists'][0]['id']
                await page.reload();await page.locator(f'#inspection-dashboard-body a[data-inspection-id="{inspection}"]').click()
                await page.click('#inspection-tab-panel')
                await playwright.expect(page.locator('#panel-1-manufacturer')).to_have_value('Acme')
                await page.set_viewport_size({'width':390,'height':844})
                await playwright.expect(page.locator('#panel-1-firmware')).to_be_visible()
                assert await page.locator('#panel-section').evaluate('(el)=>el.scrollWidth <= el.clientWidth')
                # Private edits remain visible when a concurrent update causes a conflict.
                await page.fill('#panel-1-model', 'Private model')
                remote = (await (await other.request.get(base+f'/api/inspections/{inspection}')).json())['panels']
                changed = [dict(panel) for panel in remote]; changed[0]['firmware'] = 'Remote firmware'
                response = await other.request.put(base+f'/api/inspections/{inspection}/panels', data={'expected_panels':remote,'panels':changed})
                assert response.status == 200
                await page.click('#inspection-tab-points')
                await playwright.expect(page.locator('#panel-message')).to_contain_text('changed on another device')
                await page.click('#inspection-tab-panel')
                await playwright.expect(page.locator('#panel-1-model')).to_have_value('Private model')
                page.once('dialog', lambda dialog: dialog.accept())
                await page.click('#reload-panels')
                await playwright.expect(page.locator('#panel-1-firmware')).to_have_value('Remote firmware')
                await playwright.expect(page.locator('#panel-1-model')).to_have_value('M100')
                assert errors == []
            finally: await browser.close()
    asyncio.run(check())
