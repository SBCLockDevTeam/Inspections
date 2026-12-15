"""Compact controls and stable panel-scoped NFPA accordion answers."""
import asyncio
import os
import pytest
from playwright import async_api as playwright
from test_panel_category_browser import category_browser_app, panel_app
from test_pdf_integrations_browser import login

pytestmark = pytest.mark.skipif(os.getenv('INSPECTIONS_RUN_BROWSER_TESTS') != '1', reason='Opt-in browser checks')


def test_panel_nfpa_sections_and_compact_controls(category_browser_app):
    base, inspection, store = category_browser_app
    async def check():
        async with playwright.async_playwright() as p:
            browser=await p.chromium.launch(headless=True,args=['--no-sandbox'])
            page=await browser.new_page(viewport={'width':390,'height':844}); errors=[]
            page.on('pageerror', lambda error: errors.append(str(error)))
            try:
                await login(page,base)
                task=(await (await page.request.post(base+'/api/admin/inspection-tasks',data={'text':'Panel serial number','section':'nfpa72','input_type':'textbox'})).json())['task']
                retired=[]
                for label in ('Panel Model','Firmware version'):
                    retired.append((await (await page.request.post(base+'/api/admin/inspection-tasks',data={'text':label,'section':'nfpa72','input_type':'textbox'})).json())['task']['id'])
                await page.locator(f'a[data-inspection-id="{inspection}"]').click()
                assert await page.locator('#change-panel-type').count()==0
                await page.click('#inspection-tab-nfpa72')
                await playwright.expect(page.locator('#nfpa-empty-message')).to_be_visible()
                await page.click('#inspection-tab-panel')
                await page.select_option('#inspection-panel-count','2')
                await playwright.expect(page.locator('#inspection-panels details')).to_have_count(2)
                await page.select_option('#panel-1-category','Fire')
                await playwright.expect(page.locator('#panel-message')).to_have_text('Panels saved.')
                await page.check('#panel-1-nfpa72')
                await playwright.expect(page.locator('#nfpa-form-sections details')).to_have_count(1)
                await page.locator('details[data-panel-index="1"] summary').click()
                await page.select_option('#panel-2-category','Fire')
                await playwright.expect(page.locator('#panel-message')).to_have_text('Panels saved.')
                await page.check('#panel-2-nfpa72')
                await playwright.expect(page.locator('#nfpa-form-sections details')).to_have_count(2)
                await page.click('#inspection-tab-nfpa72')
                assert await page.locator('#refresh-nfpa72').count()==0
                for ident in retired: assert await page.locator(f'#checklist-task-{ident}').count()==0
                control=page.locator(f'#checklist-task-{task["id"]}')
                await control.fill('Panel A'); await control.press('Tab')
                await playwright.expect(page.locator('#checklist-message')).to_contain_text('saved')
                await page.locator('#nfpa-form-sections summary').nth(1).click()
                # Immediate typing must wait for the new form instead of editing the old one.
                await control.fill('Panel B'); await control.press('Tab')
                await playwright.expect(page.locator('#checklist-message')).to_contain_text('saved')
                await page.locator('#nfpa-form-sections summary').nth(0).click()
                await playwright.expect(control).to_have_value('Panel A')
                await page.locator('#nfpa-form-sections summary').nth(0).click()
                await playwright.expect(control).to_be_hidden()
                await page.locator('#nfpa-form-sections summary').nth(0).click()
                await playwright.expect(control).to_have_value('Panel A')
                await page.click('#inspection-tab-panel'); await page.uncheck('#panel-1-nfpa72')
                await playwright.expect(page.locator('#nfpa-form-sections details')).to_have_count(1)
                await page.check('#panel-1-nfpa72')
                await playwright.expect(page.locator('#nfpa-form-sections details')).to_have_count(2)
                await page.select_option('#panel-1-category','Burglar')
                await playwright.expect(page.locator('#nfpa-form-sections summary').first).to_contain_text('Burglar')
                await page.click('#inspection-tab-nfpa72');await page.locator('#nfpa-form-sections summary').first.click()
                await playwright.expect(control).to_have_value('Panel A')
                await page.reload();await page.locator(f'a[data-inspection-id="{inspection}"]').click();await page.click('#inspection-tab-nfpa72')
                await playwright.expect(control).to_have_value('Panel A')
                await page.route('**/checklist?nfpa_form_id=*', lambda route: route.fulfill(status=503,json={'detail':'Retry loading this section.'}))
                await page.locator('#nfpa-form-sections summary').nth(1).click()
                await playwright.expect(page.locator('#checklist-message')).to_contain_text('Retry loading this section.')
                await playwright.expect(control).to_have_count(0)
                await page.unroute('**/checklist?nfpa_form_id=*')
                await playwright.expect(control).to_have_value('Panel B', timeout=12000)
                for width in (390,1280):
                    await page.set_viewport_size({'width':width,'height':900})
                    for tab in ('points','panel','store-data','nfpa72','compliance'):
                        await page.click('#inspection-tab-'+tab)
                        oversized=await page.locator('button:visible').evaluate_all('(buttons)=>buttons.filter(b=>b.getBoundingClientRect().width>Math.min(353,innerWidth-32)).map(b=>b.id||b.textContent)')
                        assert oversized==[],oversized
                    await page.click('#inspection-tab-panel')
                    panel_style=await page.locator('#panel-1-model').evaluate('(el)=>getComputedStyle(el.parentElement).gridTemplateColumns')
                    await page.click('#inspection-tab-store-data')
                    store_style=await page.locator('#inspection-inspector').evaluate('(el)=>getComputedStyle(el.parentElement).gridTemplateColumns')
                    assert panel_style != 'none' and store_style != 'none'
                await page.locator('#avatar-button').click(button='right');await page.click('#avatar-menu-option-admin')
                for tab in ('points','panel-types','store-data','nfpa72','compliance','users','help'):
                    await page.click('#admin-tab-'+tab)
                    oversized=await page.locator('button:visible').evaluate_all('(buttons)=>buttons.filter(b=>b.getBoundingClientRect().width>353).map(b=>b.id||b.textContent)')
                    assert oversized==[],oversized
                assert errors==[]
            finally: await browser.close()
    asyncio.run(check())
