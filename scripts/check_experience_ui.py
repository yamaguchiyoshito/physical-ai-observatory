"""Optional Chromium DOM smoke test of generated HTML (no server/network).

Install playwright separately and provide an approved Chromium executable. This
checks the static document as content; it does not certify hosting or browsers.
"""
from __future__ import annotations
import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', type=Path, required=True)
    parser.add_argument('--chromium', required=True)
    parser.add_argument('--approved-site', type=Path)
    args = parser.parse_args()
    from playwright.sync_api import sync_playwright, expect
    html = (args.site / 'index.html').read_text(encoding='utf-8')
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=args.chromium)
        page = browser.new_page(viewport={'width':1440, 'height':1000})
        page.on('pageerror', lambda err: errors.append(str(err)))
        page.set_content(html)
        expect(page.locator('#content h1')).to_have_text('Knowledge Overview')
        assert page.locator('.metric strong').count() == 4
        for nav, title in [('Reports','Reports'), ('Timeline','Timeline'),
                           ('Living Lexicon','Living Lexicon'), ('Players','Players'),
                           ('Atlas','Atlas'), ('Evidence Radar','Evidence Radar'),
                           ('Figure Library','Figure Library'), ('Business','Business & Strategy'),
                           ('Evidence','Evidence')]:
            page.locator('#nav button').filter(has_text=nav).last.click()
            expect(page.locator('#content h1')).to_have_text(title)
        data = page.evaluate('JSON.parse(document.getElementById("knowledge").textContent)')
        if any(r['id']=='ent-vla' and r['revision']==1 for r in data['records']):
            page.get_by_label('知識横断検索').fill('ＶＬＡ')
            expect(page.locator('#content h1')).to_have_text('Search')
            page.get_by_label('知識の種類').select_option('entity')
            page.get_by_role('button',name='Vision-Language-Action',exact=True).click()
            expect(page.locator('#detail h2')).to_have_text('Vision-Language-Action')
            page.get_by_role('button',name='関係図で探索').click()
            expect(page.locator('#content h1')).to_have_text('Atlas')
            expect(page.get_by_label('中心語彙')).to_have_value('ent-vla')
            page.evaluate("location.hash='#view=lexicon&record=ent-vla.v1'")
            expect(page.locator('#detail h2')).to_have_text('Vision-Language-Action')
        if data['counts'].get('figure', 0):
            page.locator('#nav button').filter(has_text='Figure Library').click()
            expect(page.locator('#content h1')).to_have_text('Figure Library')
            page.locator('.card button').first.click()
            page.locator('#detail img').first.scroll_into_view_if_needed()
            page.wait_for_function('document.querySelector("#detail img").naturalWidth > 0')
        mobile = browser.new_page(viewport={'width':390,'height':844})
        mobile.on('pageerror',lambda err:errors.append(str(err)))
        mobile.set_content(html)
        expect(mobile.locator('#content h1')).to_have_text('Knowledge Overview')
        assert mobile.evaluate('document.documentElement.scrollWidth <= innerWidth')
        if args.approved_site:
            approved = browser.new_page()
            approved.on('pageerror',lambda err:errors.append(str(err)))
            approved.set_content((args.approved_site/'index.html').read_text(encoding='utf-8'))
            expect(approved.locator('#content h1')).to_have_text('Knowledge Overview')
            assert not approved.evaluate('JSON.parse(document.getElementById("knowledge").textContent).preview')
        browser.close()
    if errors:
        raise RuntimeError(f'Browser errors: {errors}')
    print('Knowledge Experience browser smoke: OK (DOM, not hosted integration)')


if __name__=='__main__':
    main()
