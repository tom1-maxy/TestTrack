"""Schnelltest für TestTrack.

Vorher im Repo-Ordner starten:  python3 -m http.server 8771
Dann:                           python3 tools/smoke.py
Öffnet die App mit Demo-Daten, besucht alle Tabs und wichtige Sheets und meldet JS-Fehler.
"""
from playwright.sync_api import sync_playwright

URL = 'http://localhost:8771/index.html?demo'

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome')
    pg = b.new_context(service_workers='block', viewport={'width': 390, 'height': 844}).new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('dialog', lambda d: d.accept())
    pg.goto(URL)
    pg.wait_for_timeout(2000)
    for s in ['home', 'training', 'meals', 'supps', 'health', 'settings']:
        pg.evaluate(f"()=>go('{s}')")
        pg.wait_for_timeout(300)
    for js in ["A['train-stats']()", "A.konto()", "A.shakes()", "aiSheet()", "A['st-edit']({dataset:{kind:'Zubehör'}})"]:
        pg.evaluate(f"()=>{{{js}}}")
        pg.wait_for_timeout(500)
        pg.evaluate("()=>closeSheet()")
        pg.wait_for_timeout(400)
    print('JS-Fehler:', errs or 'keine')
    b.close()
