"""Private drafts survive conflicts and an expired-session sign-in."""
import asyncio
import os
from datetime import datetime, timedelta, timezone
import pytest
from playwright import async_api as playwright
from test_panel_category_browser import category_browser_app, panel_app
from test_pdf_integrations_browser import login
from alarm_inspection.storage import UserSession

pytestmark=pytest.mark.skipif(os.getenv('INSPECTIONS_RUN_BROWSER_TESTS')!='1',reason='Opt-in browser test')


def test_conflict_and_session_expiry_preserve_private_draft(category_browser_app):
    base,ident,store=category_browser_app
    async def check():
        async with playwright.async_playwright() as p:
            browser=await p.chromium.launch(headless=True,args=['--no-sandbox']);page=await browser.new_page()
            try:
                await login(page,base)
                await page.locator(f'a[data-inspection-id="{ident}"]').click()
                await page.click('#inspection-tab-store-data')
                await page.fill('#inspection-manager-name','Private draft')
                response=await page.request.patch(base+f'/api/inspections/{ident}',data={'manager_name':'Remote edit','expected':{'manager_name':''}})
                assert response.status==200
                await page.locator('#inspection-manager-name').press('Tab')
                await playwright.expect(page.locator('#inspection-message')).to_contain_text('changed on another device')
                await playwright.expect(page.locator('#inspection-manager-name')).to_have_value('Private draft')
                await page.click('#save-all-inspection')
                await playwright.expect(page.locator('#inspection-message')).to_contain_text('changed')
                await playwright.expect(page.locator('#inspection-manager-name')).to_have_value('Private draft')
                cookies=await page.context.cookies();token=next(c['value'] for c in cookies if c['name']=='inspection_session')
                with store.begin() as db:
                    db.query(UserSession).filter_by(session_token=token).one().expires_at=datetime.now(timezone.utc)-timedelta(seconds=1)
                await playwright.expect(page.locator('#login-screen')).to_be_visible(timeout=12000)
                await page.fill('#login-email','john.porter@securitybuildingcontrols.com')
                await page.fill('#login-password','TestBootstrapPassword42!')
                await page.locator('#login-form button').click()
                await playwright.expect(page.locator('#inspection-screen')).to_be_visible()
                await playwright.expect(page.locator('#inspection-manager-name')).to_have_value('Private draft')
                assert (await (await page.request.get(base+f'/api/inspections/{ident}')).json())['manager_name']=='Remote edit'
            finally: await browser.close()
    asyncio.run(check())


def test_expired_preview_can_be_reloaded_and_approved(category_browser_app):
    import io
    from openpyxl import Workbook
    from alarm_inspection.storage import PointListPreview
    base,ident,store=category_browser_app
    async def check():
        async with playwright.async_playwright() as p:
            browser=await p.chromium.launch(headless=True,args=['--no-sandbox']);page=await browser.new_page()
            try:
                await login(page,base);await page.locator(f'a[data-inspection-id="{ident}"]').click();await page.click('#inspection-tab-panel')
                await page.select_option('#panel-1-category','Fire');await playwright.expect(page.locator('#panel-message')).to_have_text('Panels saved.')
                await page.locator('[data-upload-panel="0"]').click()
                book=Workbook();book.active.append(['Point','Text']);book.active.append([1,'Smoke']);data=io.BytesIO();book.save(data)
                await page.locator('input[name="points_files"]').set_input_files({'name':'test.xlsx','mimeType':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','buffer':data.getvalue()})
                await page.click('#preview-list');await playwright.expect(page.locator('#preview-modal')).to_be_visible()
                with store.begin() as db:
                    db.query(PointListPreview).one().expires_at=datetime.now(timezone.utc)-timedelta(seconds=1)
                await page.locator('#preview-modal .save-review-action').click()
                await playwright.expect(page.locator('#preview-summary')).to_contain_text('expired')
                await page.click('#close-preview');await page.click('#preview-list')
                await playwright.expect(page.locator('#preview-summary')).not_to_contain_text('expired')
                await page.locator('#preview-modal .save-review-action').click();await playwright.expect(page.locator('#panel-section')).to_be_visible()
            finally:await browser.close()
    asyncio.run(check())
