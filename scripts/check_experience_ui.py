"""Optional Chromium DOM smoke test of generated HTML (no server/network).

Install playwright separately and provide an approved Chromium executable. This
checks the static document as content; it does not certify hosting or browsers.
"""
from __future__ import annotations
import argparse
import re
from pathlib import Path


def check_figure_display(page, scope):
    from playwright.sync_api import expect
    display = scope.locator('.figure-display').first
    frame = display.locator('.figure-native')
    img = frame.locator('img')
    expect(frame).to_be_visible()
    expect(img).to_have_count(1)
    img.scroll_into_view_if_needed()
    img.evaluate('(img)=>img.decode()')
    expect(display).to_have_attribute('data-mode', 'native')
    natural = img.evaluate('(img)=>img.naturalWidth')
    assert abs(img.evaluate('(img)=>img.getBoundingClientRect().width')-natural) <= 1.5
    wide = frame.evaluate('(el)=>el.scrollWidth>el.clientWidth+1')
    toggle = display.locator('.figure-scale-toggle')
    if wide:
        expect(toggle).to_be_visible()
        expect(toggle).to_have_text('全体表示')
        expect(frame).to_have_attribute('tabindex','0')
        toggle.click()
        expect(display).to_have_attribute('data-mode','fit')
        expect(toggle).to_have_text('原寸表示')
        assert frame.evaluate('(el)=>el.scrollWidth<=el.clientWidth+1')
        toggle.click()
        expect(display).to_have_attribute('data-mode','native')
        expect(toggle).to_have_text('全体表示')
        assert frame.evaluate('(el)=>el.scrollWidth>el.clientWidth+1')
    else:
        expect(toggle).not_to_be_visible()


def check_reader_evidence(page, product, data):
    """Exact revision coverage, no artificial citations or duplicate sources."""
    from playwright.sync_api import expect
    def key(record):
        return record["id"]+".v"+str(record["revision"])

    records = {key(r):r for r in data["records"]}
    def direct(value):
        if isinstance(value,dict):
            if set(value)=={"id","revision"} and isinstance(value["revision"],int):
                return {key(value)} & records.keys()
            return set().union(*(direct(v) for v in value.values()))
        if isinstance(value,list):
            return set().union(*(direct(v) for v in value))
        return set()

    closure=set()
    todo=list(direct(product))
    while todo:
        k=todo.pop()
        if k in closure:
            continue
        closure.add(k)
        todo.extend(direct(records[k])-closure)
    reader=page.locator('.reader-article')
    expect(reader).to_be_visible()
    expect(reader).to_have_attribute('data-record',key(product))
    expected_markers=[]
    def collect(refs):
        expected_markers.extend(dict.fromkeys(key(x) for x in refs if key(x) in records))
    placement=data["presentation"]["figure_placements"].get(key(product),{})
    rendered=[f for f in product["figure_refs"] if key(f) in records and key(f) in data["figures"]]
    for i,section in enumerate(product["sections"]):
        for block in section["blocks"]:
            collect(block["refs"])
        for f in rendered:
            if placement.get(key(f))==i:
                collect(records[key(f)]["refs"])
    for f in rendered:
        if key(f) not in placement:
            collect(records[key(f)]["refs"])
    markers=reader.locator('.citation-marker').evaluate_all(
        '(nodes)=>nodes.map(n=>[n.dataset.record,n.textContent])')
    assert [k for k,_ in markers]==expected_markers
    numbered=dict(markers)
    assert all(v==numbered[k] for k,v in markers)
    expected_numbers=list(dict.fromkeys(k for k,_ in markers))
    assert [numbered[k] for k in expected_numbers]==[f'[{n}]' for n in range(1,len(expected_numbers)+1)]
    figures=set(reader.locator('.reader-figure').evaluate_all('(nodes)=>nodes.map(n=>n.dataset.figure)'))
    extras={k for k in direct(product)-set(numbered)-figures if records[k]["type"]!="source"}
    sources={k for k in closure if records[k]["type"]=="source"}
    expected=set(numbered)|extras|sources
    details=reader.locator('#reader-evidence')
    jump=page.locator('.reader-evidence-jump')
    assert reader.get_by_role('heading',name='参照と根拠資料',exact=True).count()==0
    assert reader.get_by_role('heading',name='一次・二次情報源',exact=True).count()==0
    assert reader.locator('.reader-toc .toc-link').filter(has_text='参照・出典').count()==0
    assert page.locator('.reader-chapter-select option[value="reader-evidence"]').count()==0
    if not expected:
        expect(details).to_have_count(0)
        expect(jump).to_have_count(0)
        return
    expect(details).to_have_count(1)
    expect(jump).to_have_count(1)
    assert details.evaluate('(el)=>!el.open')
    expect(details.locator('.evidence-entry').first).not_to_be_visible()
    rows=details.locator('.evidence-entry').evaluate_all('(nodes)=>nodes.map(n=>n.dataset.record)')
    assert set(rows)==expected and len(rows)==len(expected)
    refs=details.locator('.reader-refs > li').evaluate_all('(nodes)=>nodes.map(n=>[n.dataset.record,n.value])')
    assert refs==[[k,n] for n,k in enumerate(expected_numbers,1)]
    assert set(details.locator('.reader-extra-refs > li').evaluate_all('(nodes)=>nodes.map(n=>n.dataset.record)'))==extras
    assert set(details.locator('.reader-sources > li').evaluate_all('(nodes)=>nodes.map(n=>n.dataset.record)'))==sources-set(numbered)
    source_links=details.locator('.evidence-entry:has(.reader-source-meta)').evaluate_all(
        '(nodes)=>nodes.map(n=>[n.dataset.record,n.querySelector("a").getAttribute("href")])')
    expected_urls={k:records[k]["url"] for k in sources|{k for k in numbered if records[k]["type"]=="source"}}
    assert dict(source_links)==page.evaluate('(urls)=>Object.fromEntries(Object.entries(urls).map(([k,v])=>[k,new URL(v).href]))',expected_urls)
    jump.click()
    expect(details.locator('summary')).to_be_focused()
    assert details.locator('summary').evaluate('(el)=>el.tabIndex')==0
    assert details.evaluate('(el)=>el.open')
    expect(details.locator('.evidence-entry').first).to_be_visible()
    entry=details.locator('.reference-title').first
    record_key=entry.locator('..').get_attribute('data-record')
    entry.scroll_into_view_if_needed()
    entry.click()
    expect(page.locator('#detail h2')).to_have_text(records[record_key].get("canonical_name") or records[record_key]["title"])
    page.keyboard.press('Escape')
    expect(page.locator('#detail')).not_to_be_visible()
    expect(entry).to_be_focused()
    assert details.evaluate('(el)=>el.open')
    details.locator('summary').focus()
    details.locator('summary').press('Enter')
    assert details.evaluate('(el)=>!el.open')
    expect(details.locator('.evidence-entry').first).not_to_be_visible()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', type=Path, required=True)
    parser.add_argument('--chromium', help='Optional approved Chromium executable; default is Playwright Chromium')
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
        expect(page.locator('#content h1')).to_have_text('概要')
        assert page.locator('.metric, .month-chart, .rail-foot').count() == 0
        assert '件' not in page.locator('#snapshot').inner_text()
        assert page.locator('#breadcrumb').count() == 0
        assert page.locator('.edition-item').evaluate_all('(nodes)=>nodes.every(n=>getComputedStyle(n).borderTopWidth==="0px"&&getComputedStyle(n).borderRightWidth==="0px")')
        data = page.evaluate('JSON.parse(document.getElementById("knowledge").textContent)')
        build = data['presentation'].get('build_revision')
        def no_diagnostics(p):
            assert p.locator('.site-diagnostics, .detail-audit, .reader-audit').count() == 0
            text = p.locator('#main').text_content() or ''
            for label in ('記録の版・生成情報', '記録の版・技術情報', '配信build ID：', '生成モデル：', 'Manifest：', '記録時刻：'):
                assert label not in text
            if build:
                assert build not in text

        no_diagnostics(page)
        assert page.locator(".nav-group").count() == 4
        assert page.locator("#nav button").count() == 10
        assert page.locator('#nav button .ui-glyph[aria-hidden="true"]').count() == 10
        expect(page.get_by_role('button',name='検索をクリア')).to_have_attribute('aria-label','検索をクリア')
        for route, title in [('reports','レポート'), ('timeline','タイムライン'),
                             ('lexicon','用語集'), ('players','プレイヤー'),
                             ('atlas','知識アトラス'), ('radar','観測分布'),
                             ('figures','図解ライブラリ'), ('business','事業機会'),
                             ('evidence','根拠資料')]:
            page.locator(f'#nav button[data-view="{route}"]').click()
            expect(page.locator('#content h1')).to_have_text(title)
            expect(page.locator(f'#nav button[data-view="{route}"]')).to_have_attribute('aria-current','page')
            no_diagnostics(page)
            if route == 'figures':
                for entry in page.locator('.figure-entry').all():
                    assert not entry.get_by_text(re.compile(r'根拠\s*\d+件|参照レポート\s*\d+本')).count()
        page.locator('#nav button[data-view="today"]').click()
        expect(page.locator('#content h1')).to_have_text('概要')
        data = page.evaluate('JSON.parse(document.getElementById("knowledge").textContent)')
        if any(r['id']=='ent-vla' and r['revision']==1 for r in data['records']):
            page.get_by_label('知識横断検索').fill('ＶＬＡ')
            expect(page.locator('#content h1')).to_have_text('検索結果')
            page.get_by_label('知識の種類').select_option('entity')
            page.get_by_role('button',name='Vision-Language-Action',exact=True).click()
            expect(page.locator('#detail h2')).to_have_text('Vision-Language-Action')
            no_diagnostics(page)
            assert 'ent-vla.v1' not in page.locator('#detail').text_content()
            expect(page.locator('#detail .detail-title')).to_contain_text('第1版')
            page.get_by_role('button',name='関係図で探索').click()
            expect(page.locator('#content h1')).to_have_text('知識アトラス')
            expect(page.get_by_label('中心語彙',exact=True)).to_have_value('ent-vla')
            page.evaluate("location.hash='#view=lexicon&record=ent-vla.v1'")
            expect(page.locator('#detail h2')).to_have_text('Vision-Language-Action')
        if data['counts'].get('figure', 0):
            page.locator('#nav button[data-view="figures"]').click()
            expect(page.locator('#content h1')).to_have_text('図解ライブラリ')
            page.locator('.card button').first.click()
            page.locator('#detail img').first.scroll_into_view_if_needed()
            page.wait_for_function('document.querySelector("#detail img").naturalWidth > 0')
        if data['counts'].get('product', 0):
            page.locator('#nav button[data-view="reports"]').click()
            expect(page.locator('#content h1')).to_have_text('レポート')
            assert page.locator('.report-actions small').count() == 0
            expect(page.locator('.report-item .profile-label').first).to_be_visible()
            expect(page.locator('.report-item .status-mark').first).to_be_visible()
            first_profile = next(r['profile'] for r in data['records'] if r['type']=='product')
            page.get_by_label('読者プロファイル').select_option(first_profile)
            chip = page.locator('.filter-chip').first
            expect(chip).to_be_visible()
            chip.click()
            expect(page.get_by_label('読者プロファイル')).to_have_value('')
            expect(page.get_by_label('読者プロファイル')).to_be_focused()
            page.get_by_role('button', name='高密度', exact=True).click()
            expect(page.locator('.report-list')).to_have_attribute('data-density','compact')
            page.get_by_role('button', name='標準', exact=True).click()
            chosen_key = page.locator('.report-title').first.get_attribute('data-record')
            page.locator('.report-title').first.click()
            expect(page.locator('.reader-article h1')).to_be_visible()
            expect(page.locator('.reader-toolbar')).to_be_visible()
            no_diagnostics(page)
            expect(page.locator('.reader-toolbar .ui-glyph').first).to_be_visible()
            expect(page.locator('.reader-kind').first).to_be_visible()
            chosen = next(r for r in data['records'] if r['id']+'.v'+str(r['revision'])==chosen_key)
            expected_kinds = [b['kind'] for section in chosen['sections'] for b in section['blocks']]
            expected_runs = [b['kind'] for section in chosen['sections'] for i,b in enumerate(section['blocks']) if i==0 or b['kind']!=section['blocks'][i-1]['kind']]
            assert page.locator('.reader-block').evaluate_all('(nodes)=>nodes.map(n=>n.dataset.kind)') == expected_kinds
            assert page.locator('.reader-kind-group').evaluate_all('(nodes)=>nodes.map(n=>n.dataset.kind)') == expected_runs
            assert page.locator('.reader-kind').count() == len(expected_runs)
            assert page.locator('.reader-paragraph').evaluate_all('(nodes)=>nodes.map(n=>n.firstChild?.nodeValue||"")') == [b['text'] for section in chosen['sections'] for b in section['blocks']]
            assert page.locator('.reader-kind-group').evaluate_all('(nodes)=>nodes.every(n=>document.getElementById(n.getAttribute("aria-labelledby"))&&Array.from(n.querySelectorAll(".reader-block")).every(b=>b.dataset.kind===n.dataset.kind))')
            check_reader_evidence(page,chosen,data)
            page.evaluate('window.scrollTo(0,0)')
            assert page.locator('.reader-meta').count() == 1
            assert '字' not in page.locator('.reader-meta').inner_text()
            if data['preview']:
                expect(page.locator('.reader-header .notice-text')).to_have_text(page.locator('.mode-label').inner_text())
            expect(page.locator('.rail')).not_to_be_visible()
            expect(page.locator('.topbar')).not_to_be_visible()
            assert page.locator('.reader-article').bounding_box()['width'] <= 704
            page.get_by_label('章へ移動').select_option('reader-section-0')
            expect(page.locator('#reader-section-0')).to_be_focused()
            assert page.locator('#reader-section-0').bounding_box()['y'] >= page.locator('.reader-toolbar').bounding_box()['height'] - 2
            page.locator('#reader-nav-toggle').click()
            expect(page.locator('.rail')).to_be_visible()
            page.locator('#reader-nav-toggle').click()
            expect(page.locator('.rail')).not_to_be_visible()
            page.evaluate('window.scrollTo(0,0)')
            expect(page.locator('#detail')).not_to_be_visible()
            assert page.locator('.reader-article').evaluate('(el)=>el.getBoundingClientRect().width') <= 802
            assert page.locator('.reader-paragraph').first.evaluate('(el)=>getComputedStyle(el).fontSize') == '17px'
            if page.locator('.citation-marker').count():
                marker = page.locator('.citation-marker').first
                marker.scroll_into_view_if_needed()
                before = page.evaluate('window.scrollY')
                page.evaluate('window.readerTestNode=document.querySelector(".reader-article")')
                marker.click()
                expect(page.locator('#detail')).to_be_visible()
                no_diagnostics(page)
                assert page.evaluate('document.querySelector(".reader-article")===window.readerTestNode')
                assert abs(page.evaluate('window.scrollY')-before) <= 2
                page.keyboard.press('Escape')
                expect(page.locator('#detail')).not_to_be_visible()
                expect(marker).to_be_focused()
            if page.locator('.reader-figure').count():
                check_figure_display(page,page.locator('.reader-figure').first)
            page.get_by_role('button',name='一覧に戻る',exact=True).click()
            expect(page.locator('#content h1')).to_have_text('レポート')
        if data['counts'].get('event', 0):
            page.locator('#nav button[data-view="timeline"]').click()
            expect(page.locator('.timeline-entry').first).to_be_visible()
            expect(page.locator('.timeline-entry .event-mark').first).to_be_visible()
            page.get_by_label('時間軸', exact=True).select_option('observed')
            expect(page.locator('.timeline-date small').first).to_have_text('観測日')
            page.get_by_label('時間軸', exact=True).select_option('event')
            page.get_by_label('並び順', exact=True).select_option('asc')
        if any(r['id']=='ent-vla' and r['revision']==1 for r in data['records']):
            page.locator('#nav button[data-view="lexicon"]').click()
            page.get_by_label('用語・別名を検索').fill('ＶＬＡ')
            assert all(len(entry.locator('.category-tags .category-tag').all()) <= 3 for entry in page.locator('.dictionary-entry').all())
            page.get_by_role('button',name='Vision-Language-Action',exact=True).click()
            page.get_by_role('button',name='関係図で探索').click()
            expect(page.locator('.atlas-center h2')).to_have_text('Vision-Language-Action')
            expect(page.get_by_label('中心語彙',exact=True)).to_have_value('ent-vla')
            if page.locator('.atlas-neighbor button').count():
                before = page.locator('.atlas-trail button').count()
                page.locator('.atlas-neighbor button').first.click()
                expect(page.locator('.atlas-trail button')).to_have_count(min(before + 1, 10))
                page.locator('.atlas-trail button').nth(min(before + 1, 10) - 2).click()
                expect(page.locator('.atlas-center h2')).to_have_text('Vision-Language-Action')
                page.get_by_label('記録方向',exact=True).select_option('in')
                assert page.locator('.atlas-lane').count() == 1
        if any(r.get('entity_type') in ('organization','person') for r in data['records']):
            page.locator('#nav button[data-view="players"]').click()
            expect(page.locator('.player-entry').first).to_be_visible()
            assert page.locator('.player-monogram').count() == 0
            expect(page.locator('.player-entry .entity-type-mark').first).to_be_visible()
            assert page.locator('.player-entry .explore-related button').filter(has_text='最近の出来事').count() == 0
        if any(r.get('figure_kind')=='quantitative' for r in data['records']):
            page.locator('#nav button[data-view="figures"]').click()
            page.get_by_label('図解の種類').select_option('quantitative')
            page.locator('.figure-entry .explore-title').first.click()
            expect(page.locator('#detail h2')).to_be_visible()
            check_figure_display(page,page.locator('#detail'))
            page.locator('#detail summary').filter(has_text='数値・関係').click()
            expect(page.locator('#detail .figure-data')).to_be_visible()
        for width in (320, 390, 768, 1024, 1440, 1920):
            mobile = browser.new_page(viewport={'width':width,'height':844})
            mobile.on('pageerror',lambda err:errors.append(str(err)))
            mobile.set_content(html)
            expect(mobile.locator('#content h1')).to_have_text('概要')
            assert mobile.locator('.metric, .month-chart, .rail-foot').count() == 0
            no_diagnostics(mobile)
            assert mobile.evaluate('document.documentElement.scrollWidth <= innerWidth')
            assert mobile.locator('.rail').evaluate('(el) => getComputedStyle(el).backgroundColor') == 'rgb(255, 255, 255)'
            if width <= 860:
                expect(mobile.locator('#nav')).not_to_be_visible()
                mobile.locator('#nav-toggle').click()
                expect(mobile.locator('#nav-toggle')).to_have_attribute('aria-expanded','true')
                mobile.locator('#nav button[data-view="timeline"]').click()
                expect(mobile.locator('#content h1')).to_have_text('タイムライン')
                expect(mobile.locator('#nav')).not_to_be_visible()
                assert mobile.evaluate('document.documentElement.scrollWidth <= innerWidth')
            products = [r for r in data['records'] if r['type']=='product']
            if products:
                r = next((p for p in products if p['figure_refs']), products[0])
                mobile.evaluate("(key)=>location.hash='#view=reports&record='+key",r['id']+'.v'+str(r['revision']))
                expect(mobile.locator('.reader-article h1')).to_be_visible()
                no_diagnostics(mobile)
                assert mobile.locator('#reader-evidence[open]').count()==0
                assert mobile.evaluate('document.documentElement.scrollWidth <= innerWidth')
                if mobile.locator('.reader-figure').count():
                    check_figure_display(mobile,mobile.locator('.reader-figure').first)
                    assert mobile.evaluate('document.documentElement.scrollWidth <= innerWidth')
            for route in ('timeline','lexicon','players','atlas','figures'):
                mobile.evaluate("(view)=>location.hash='#view='+view",route)
                expect(mobile.locator('#nav button[data-view="'+route+'"]')).to_have_attribute('aria-current','page')
                assert mobile.evaluate('document.documentElement.scrollWidth <= innerWidth')
            mobile.close()
        # Exercise every existing report, plus a reference-free synthetic copy.
        review = browser.new_page(viewport={'width':1440,'height':1000})
        review.on('pageerror',lambda err:errors.append(str(err)))
        review.set_content(html)
        products = [r for r in data['records'] if r['type']=='product']
        for product in products:
            product_key=product['id']+'.v'+str(product['revision'])
            review.evaluate('(k)=>location.hash="#view=reports&record="+k',product_key)
            expect(review.locator('.reader-article h1')).to_have_text(product['title'])
            check_reader_evidence(review,product,data)
        if products:
            import copy
            import json
            fixture=copy.deepcopy(data)
            product=next(r for r in fixture['records'] if r['type']=='product')
            def strip_refs(value):
                if isinstance(value,list):
                    value[:]=[v for v in value if not (isinstance(v,dict) and set(v)=={'id','revision'})]
                    for v in value: strip_refs(v)
                elif isinstance(value,dict):
                    for v in value.values(): strip_refs(v)
            strip_refs(product)
            fixture_json=json.dumps(fixture,ensure_ascii=True).replace('<',chr(92)+'u003c').replace('>',chr(92)+'u003e').replace('&',chr(92)+'u0026')
            fixture_html=re.sub(r'(<script id="knowledge" type="application/json">).*?(</script>)',lambda m:m[1]+fixture_json+m[2],html,flags=re.S,count=1)
            empty=browser.new_page()
            empty.on('pageerror',lambda err:errors.append(str(err)))
            empty.set_content(fixture_html)
            empty.evaluate('(k)=>location.hash="#view=reports&record="+k',product['id']+'.v'+str(product['revision']))
            expect(empty.locator('.reader-article h1')).to_have_text(product['title'])
            check_reader_evidence(empty,product,fixture)
            empty.close()
        review.close()
        if args.approved_site:
            approved = browser.new_page()
            approved.on('pageerror',lambda err:errors.append(str(err)))
            approved.set_content((args.approved_site/'index.html').read_text(encoding='utf-8'))
            expect(approved.locator('#content h1')).to_have_text('概要')
            assert not approved.evaluate('JSON.parse(document.getElementById("knowledge").textContent).preview')
        browser.close()
    if errors:
        raise RuntimeError(f'Browser errors: {errors}')
    print('Knowledge Experience browser smoke: OK (DOM, not hosted integration)')


if __name__=='__main__':
    main()
