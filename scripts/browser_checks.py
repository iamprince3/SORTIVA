"""Chromium smoke tests against the local SORTIVA app, with live backend assertions."""
import argparse
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]

def run(url, executable):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=executable, args=['--enable-unsafe-swiftshader'])
        context = browser.new_context(viewport={'width': 1520, 'height': 1000}, accept_downloads=True)
        page = context.new_page()
        page.set_default_timeout(20000)
        # Retain actual browser WebSocket instances so a live disconnect can be
        # triggered without mocking the server, state or reconnection logic.
        page.add_init_script('''window.__testSockets=[];
          window.WebSocket=class extends window.WebSocket {
            constructor(...args){super(...args);window.__testSockets.push(this);}
          };''')
        errors, frames = [], []
        page.on('pageerror', lambda exc: errors.append(str(exc)))
        def socket_open(ws):
            ws.on('framereceived', lambda _: frames.append(1))
        page.on('websocket', socket_open)
        def state():
            response = page.request.get(url+'/campus/state')
            assert response.ok
            return response.json()
        def button(id):
            return page.locator('#'+id)
        def wait_status(s):
            expect(button('run-state')).to_have_text(s)
        def tab(name):
            page.locator(f'nav button[data-tab="{name}"]').click()
        page.goto(url, wait_until='domcontentloaded')
        expect(page.locator('canvas')).to_be_visible()
        expect(button('connected')).to_contain_text('Connected')
        expect(button('scene-error')).to_be_hidden()
        expect(button('facility').locator('option')).to_have_count(10)
        expect(button('entrance')).to_be_visible()
        button('enter').click()
        expect(button('entrance')).to_be_hidden()
        assert state()['facility']['door_open']
        assert page.wait_for_function("!document.getElementById('scene-error').textContent", timeout=2000)
        for zone in ('receiving','storage','sortation','charging','docks'):
            button('zone-camera').select_option(zone)
            expect(button('zone-camera')).to_have_value('')
        button('walk').click()
        expect(button('walk')).to_have_attribute('aria-pressed','true')
        page.keyboard.down('w');page.wait_for_timeout(150);page.keyboard.up('w')
        page.keyboard.press('Escape')
        expect(button('walk')).to_have_attribute('aria-pressed','false')
        print('PASS entrance, five scene camera presets, walk on/off')

        tab('map')
        expect(button('site-map')).to_be_visible()
        button('map-wh-7').press('Space')
        expect(button('entry-label')).to_have_text('WH-07')
        assert state()['selected']==7
        button('facility').select_option('1')
        expect(button('entry-label')).to_have_text('WH-01')
        assert state()['selected']==1
        tab('energy')
        expect(page.locator('.battery')).to_have_count(10)
        tab('route')
        expect(button('legend')).to_be_visible()
        tab('nav')
        expect(button('nav-panel')).to_be_visible()
        button('robot-select').select_option(index=0)
        rid=button('robot-select').input_value()
        button('locate').click()
        expect(button('robot-data')).to_contain_text(rid)
        # A selected robot is centered on the orbit target; use actual pointer events.
        canvas=page.locator('canvas').bounding_box()
        cx=canvas['x']+canvas['width']/2
        cy=canvas['y']+canvas['height']/2
        found=None
        for dx,dy in ((0,0),(0,9),(0,18),(0,31),(-8,14),(8,14),(-15,22),(15,22)):
            page.mouse.move(cx+dx,cy+dy)
            if button('tooltip').is_visible() and rid in button('tooltip').inner_text():
                found=(cx+dx,cy+dy);break
        assert found, 'No actual robot hover picking in the expected viewport region'
        page.mouse.click(*found)
        assert not next(x for x in state()['facility']['fleet'] if x['id']==rid)['held']
        button('resume').click()
        expect(button('resume')).to_have_text('Resume')
        assert next(x for x in state()['facility']['fleet'] if x['id']==rid)['held']
        held=next(x for x in state()['facility']['fleet'] if x['id']==rid)['cell']
        before=state()['time']
        button('step').click()
        expect(button('toast')).to_contain_text('advanced')
        assert state()['time']==before+5
        assert next(x for x in state()['facility']['fleet'] if x['id']==rid)['cell']==held
        button('resume').click()
        expect(button('resume')).to_have_text('Hold')
        assert not next(x for x in state()['facility']['fleet'] if x['id']==rid)['held']
        button('follow').click()
        expect(button('robot-data')).to_contain_text(rid)
        print('PASS five workspaces, warehouse switching, selection and hover, authoritative hold/resume and clock step; follow control invoked')

        tab('live')
        button('speed').select_option('15')
        expect(button('toast')).to_contain_text('acceleration')
        button('toggle').click()
        wait_status('RUNNING')
        page.wait_for_function("document.getElementById('clock').textContent!=='00:00:05'", timeout=10000)
        button('toggle').click()
        wait_status('PAUSED')
        assert not state()['running']
        button('settings').click()
        expect(button('config')).to_be_visible()
        button('robots').fill('6')
        button('parcels').fill('40')
        page.get_by_role('button',name='Apply & reset').click()
        expect(button('config')).to_be_hidden()
        assert len(state()['facility']['fleet'])==6 and state()['time']==0
        assert state()['facility']['total']==40

        with page.expect_download() as result:
            page.get_by_text('Current Excel report').click()
        download=result.value
        assert download.suggested_filename=='SORTIVA_Operations_Current.xlsx'
        with ZipFile(download.path()) as archive:
            assert archive.testzip() is None
            assert 'xl/workbook.xml' in archive.namelist()
        assert len(frames)>2
        page.evaluate("window.__testSockets.at(-1).close()")
        expect(button('connected')).to_have_text('Disconnected')
        expect(button('connected')).to_contain_text('Connected', timeout=15000)
        assert page.evaluate("window.__testSockets.length") >= 2
        assert state()['facility']['robots']==6
        assert not errors, errors
        print('PASS run/pause, scenario reset, real WebSocket traffic and reconnection, genuine XLSX download/CRC, zero uncaught page errors')
        browser.close()

def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--executable', help='Optional installed Chromium/Edge path')
    args=args.parse_args()
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        port=s.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    with tempfile.TemporaryFile() as log:
        server=subprocess.Popen([sys.executable,'-m','uvicorn','run_control_room:build_app','--factory',
                                 '--host','127.0.0.1','--port',str(port)],cwd=ROOT,stdout=log,stderr=log,
                                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            for _ in range(100):
                if server.poll() is not None:
                    raise RuntimeError('Local app stopped before the test')
                try:
                    with urlopen(url+'/campus/state',timeout=.5):
                        break
                except OSError:
                    time.sleep(.15)
            else:
                raise RuntimeError('Local simulation never became ready')
            run(url,args.executable)
        except Exception:
            log.seek(0)
            print(log.read().decode('utf-8',errors='replace'),file=sys.stderr)
            raise
        finally:
            if server.poll() is None:
                server.terminate()
                try: server.wait(5)
                except subprocess.TimeoutExpired: server.kill();server.wait(5)

if __name__=='__main__':
    main()
