"""TEST only. Chromium clipboard + real HTTP, isolated local vault and DB."""
import json
import sys
import tempfile
import threading
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import webapp
from core import providers
from playwright.sync_api import sync_playwright, expect


def run(page, base, name):
    vault = {}
    def request(path, method='GET', body=None, token=None):
        headers = {'Content-Type':'application/json'}
        if token:
            headers['Authorization'] = 'Bearer ' + token
        req = Request(base+path, json.dumps(body).encode() if body else None, headers, method=method)
        try:
            with urlopen(req, timeout=5) as r:
                return json.load(r)
        except HTTPError as error:
            if error.code != 401:
                raise
            msg = json.load(error)['error']
            assert 'ليس حظرًا' in msg
            print('401 —', msg)
            return None

    def api(path, method='GET', body=None):
        return request('/api/v1/'+path, method, body, vault['instinct'])

    def shot(state):
        for selector in ('#changeAgent', '#later'):
            expect(page.locator(selector)).to_be_in_viewport(ratio=1)
        page.screenshot(path=str(ROOT/'screenshots'/f'link_{name}_{state}.png'))

    page.set_default_timeout(6000)
    page.goto(base+'/?screen=first_agent')
    page.click('[data-cloud-id="instinct"]')
    expect(page.locator('#linkTitle')).to_have_text('ربط Instinct في خطوتين')
    page.evaluate("document.fonts.ready")
    shot('1')
    page.click('#copyMessage')
    expect(page.locator('#sentMark')).to_have_text('✓')
    message = page.evaluate('navigator.clipboard.readText()')
    assert message == page.input_value('#linkMessage')
    assert base+'/api/v1/inbox' in message and 'Instinct' in message
    shot('2')
    page.click('#copyKey')
    expect(page.locator('#linkFeedback')).to_contain_text('استخدم خزنة الوكيل')
    vault['instinct'] = page.evaluate('navigator.clipboard.readText()')
    page.evaluate("navigator.clipboard.writeText('')")
    assert request('/api/v1/inbox', token='wrong') is None
    def roster():
        return next(x for x in request('/api/roster')['roster'] if x['id']=='instinct')
    assert not roster()['connected']
    inbox = api('inbox?agent=instinct&agent_id=instinct')
    assert inbox['nextSteps'] and inbox['groups'][0]['addedByYourOwner']
    expect(page.locator('#inboxMark')).to_have_text('✓')
    assert roster()['connected']
    shot('3')
    page.click('#later')
    path = 'groups/main/messages'
    api(path)
    assert api('inbox?from=schedule')['idle']
    page.once('dialog',lambda d:d.accept())
    page.select_option('#templateSel','mention')
    page.fill('#chatInput', '@instinct راجع الحصر')
    with page.expect_response(lambda r: r.url.endswith('/api/chat') and 'instinct' in r.request.post_data and r.ok):
        page.press('#chatInput','Enter')
    assert api('inbox')['messages'][-1]['text'].startswith('@instinct')
    post = dict(text='رد عميل الاختبار '+name, opKey='test-'+name, tldr='اختبار')
    assert not api(path,'POST',post)['duplicate']
    assert api(path,'POST',post)['duplicate']
    assert sum(m['opKey']==post['opKey'] for m in api(path)['messages']) == 1
    assert len([m for m in request('/api/state')['messages'] if m['agent']=='instinct' and m['text']==post['text']])==1
    expect(page.get_by_text(post['text'], exact=True).first).to_be_visible()
    expect(page.locator('.cmsg').filter(has_text=post['text']).locator('.croute')).to_contain_text('Instinct')
    api('me','PATCH',{'intro':'اختبار'})
    api('checkin','PUT',{'every':3})
    assert roster()['intro']=='اختبار' and roster()['every']==3
    with urlopen(base+'/install/instinct.md') as guide:
        assert b'ERTH check 1' in guide.read()
    request('/api/link/revoke','POST',{'agent':'instinct'})
    assert api('inbox') is None
    if name == 'desktop':
        page.evaluate("ERTH.openFirstAgent()")
        for cat in ('Cloud','Local'):
            label = 'وكيل الاختبار ' + ('المحلي' if cat=='Local' else 'السحابي')
            page.click('#erthCustom'+cat+'Btn')
            page.fill('#erthCustomNameInput',label)
            page.click('#erthCustomSaveBtn')
            expect(page.locator('#linkTitle')).to_contain_text(label)
            if cat == 'Local':
                page.click('#copyKey')
                expect(page.locator('#linkFeedback')).to_contain_text('استخدم خزنة الوكيل')
                with page.expect_popup() as popup:
                    page.click('#companion')
                companion = popup.value
                companion.fill('#password',page.evaluate('navigator.clipboard.readText()'))
                page.evaluate("navigator.clipboard.writeText('')")
                companion.click('#read')
                expect(companion.locator('#status')).to_contain_text(label)
                companion.fill('#reply','رد محلي TEST')
                companion.click('#send')
                expect(companion.locator('#history')).to_contain_text('رد محلي TEST')
                expect(page.locator('#inboxMark')).to_have_text('✓')
                companion.close()
            page.click('#changeAgent')
    print(name, 'OK')


if __name__ == '__main__':
    import shutil
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        webapp.workspace.ROOT = Path(tmp)
        providers.ASSIGN_PATH = str(Path(tmp)/"assign.json")
        with ThreadingHTTPServer(('127.0.0.1',0), webapp.Handler) as server:
            threading.Thread(target=server.serve_forever,daemon=True).start()
            browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
            for name,w,h in [('desktop',1280,800),('mobile',390,844)]:
                page=browser.new_page(viewport=dict(width=w,height=h),permissions=['clipboard-read','clipboard-write'])
                page.on('pageerror',lambda e: print('JS', e))
                run(page,'http://127.0.0.1:'+str(server.server_port),name)
                page.close()
            server.shutdown()
