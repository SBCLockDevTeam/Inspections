"""Administration navigation, row layout, and the user account lifecycle."""
import asyncio
import os

import pytest
from playwright import async_api as playwright
from test_pdf_integrations_browser import login
from test_panel_category_browser import category_browser_app, panel_app

pytestmark = pytest.mark.skipif(os.getenv('INSPECTIONS_RUN_BROWSER_TESTS') != '1', reason='Opt-in real browser tests')


def test_admin_user_controls_and_login(category_browser_app, panel_app):
    base, inspection, store = category_browser_app
    client, _ = panel_app
    assert client.patch('/api/admin/settings', json={'default_password': 'TemporaryPassword42!', 'force_password_reset_default': False}).status_code == 200
    async def check():
        async with playwright.async_playwright() as p:
            browser = await p.chromium.launch(headless=True, args=['--no-sandbox'])
            page = await browser.new_page(viewport={'width': 1280, 'height': 900})
            try:
                await login(page, base)
                home = page.get_by_role('link', name='Home', exact=True)
                await playwright.expect(home).to_have_count(1)
                assert (await home.bounding_box())['y'] < (await page.locator('h1').bounding_box())['y']
                await page.locator('#avatar-button').click(button='right')
                await playwright.expect(page.locator('#avatar-menu')).to_be_hidden()
                await page.keyboard.press('Escape')
                await page.locator('#avatar-button').click()
                await page.click('#avatar-menu-option-admin')
                await page.click('#admin-tab-points')
                points = page.locator('#admin-panel-points .help-admin-row')
                await playwright.expect(points.first).to_be_visible()
                for width in (390, 1280):
                    await page.set_viewport_size({'width': width, 'height': 900})
                    assert await points.evaluate_all('''rows => rows.every(row => {
                        const center = el => el.getBoundingClientRect().y + el.getBoundingClientRect().height / 2;
                        const button = row.querySelector('button');
                        return Math.abs(center(row.querySelector('input')) - center(button)) < 1
                            && button.offsetHeight <= 32 && row.offsetHeight <= 48;
                    })''')
                await page.click('#admin-tab-users')
                await page.click('#open-admin-add-user')
                await page.fill('#admin-add-user-id', 'Inspector 42')
                assert await page.locator('#admin-add-user-email').get_attribute('required') is not None
                await page.fill('#admin-add-user-email', 'inspector42@example.com')
                await page.click('#confirm-admin-add-user')
                await playwright.expect(page.locator('#admin-add-user-modal')).not_to_be_visible()
                row = page.locator('#admin-users-body tr').filter(has=page.locator('[aria-label="Email for inspector42@example.com"]'))
                await playwright.expect(row).to_be_visible()
                user_id = await row.get_attribute('data-user-id')
                row = page.locator(f'#admin-users-body tr[data-user-id="{user_id}"]')
                id_input = row.locator('input[type=text]')
                email = row.locator('input[type=email]')
                status = row.get_by_role('combobox')
                edit = row.locator('.edit-user')
                save = row.locator('.save-user')
                await playwright.expect(id_input).not_to_be_editable()
                await playwright.expect(email).not_to_be_editable()
                await playwright.expect(status).to_be_disabled()
                await playwright.expect(save).to_be_disabled()
                await edit.click()
                await playwright.expect(save).to_be_enabled()
                await id_input.fill('Discard this change')
                await status.select_option('Archive')
                await edit.click()
                await playwright.expect(status).to_have_value('Active')
                await playwright.expect(id_input).to_have_value('Inspector 42')
                await edit.click()
                await id_input.fill('Inspector-007')
                await email.fill('invalid@domain')
                await save.click()
                await playwright.expect(page.locator('#admin-message')).to_contain_text('valid email')
                await playwright.expect(id_input).to_have_value('Inspector-007')
                await playwright.expect(save).to_be_enabled()
                await email.fill('updated@example.com')
                await status.select_option('Suspended')
                await save.click()
                await playwright.expect(page.locator('#admin-message')).to_contain_text('Saved Inspector-007')
                await playwright.expect(status).to_be_disabled()
                await playwright.expect(save).to_be_disabled()
                await playwright.expect(id_input).not_to_be_editable()
                await playwright.expect(email).not_to_be_editable()
                await playwright.expect(email).to_have_value('updated@example.com')
                failed = client.post('/api/auth/login', json={'username': 'Inspector-007', 'password': 'TemporaryPassword42!'})
                assert failed.status_code == 401
                await edit.click()
                await status.select_option('Active')
                await save.click()
                await playwright.expect(edit).to_have_attribute('aria-label', 'Edit user')
                page.once('dialog', lambda dialog: dialog.dismiss())
                await row.get_by_role('button', name='Reset Password', exact=True).click()
                page.once('dialog', lambda dialog: dialog.accept())
                await row.get_by_role('button', name='Reset Password', exact=True).click()
                await playwright.expect(page.locator('#admin-message')).to_contain_text('Password reset for Inspector-007')
                await page.screenshot(path='/tmp/inspections-admin-users-desktop.png', full_page=True)
                await page.set_viewport_size({'width': 390, 'height': 844})
                assert await page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth')
                await page.screenshot(path='/tmp/inspections-admin-users-mobile.png', full_page=True)
                tech = await browser.new_page()
                await tech.goto(base)
                await tech.fill('#login-email', 'Inspector-007')
                await tech.fill('#login-password', 'TemporaryPassword42!')
                await tech.locator('#login-form button').click()
                await playwright.expect(tech.locator('#password-reset-form')).to_be_visible()
                await playwright.expect(tech.locator('#reset-current-password')).to_have_count(0)
                await playwright.expect(tech.locator('#active-user-label')).to_contain_text('Inspector-007')
                await tech.fill('#reset-new-password', 'NewPersonalPassword42!')
                await tech.fill('#reset-confirm-password', 'DifferentPassword42!')
                await tech.locator('#password-reset-form button').click()
                await playwright.expect(tech.locator('#login-message')).to_contain_text('must match')
                await tech.fill('#reset-confirm-password', 'NewPersonalPassword42!')
                await tech.locator('#password-reset-form button').click()
                await playwright.expect(tech.locator('#home-screen')).to_be_visible()
                await edit.click()
                await status.select_option('Delete')
                page.once('dialog', lambda dialog: dialog.dismiss())
                await save.click()
                await playwright.expect(save).to_be_enabled()
                await playwright.expect(row).to_be_visible()
                page.once('dialog', lambda dialog: dialog.accept())
                await save.click()
                await playwright.expect(row).to_have_count(0)
                await home.click()
                await playwright.expect(page.locator('#home-screen')).to_be_visible()
            finally:
                await browser.close()
    asyncio.run(check())
