# «Altes Gerät»-Test (v101): Laptop lange zu, Uhr 3 Std. vor; iPhone trägt ein, ändert, löscht. Nichts darf verloren gehen.
# Start im Repo: python3 -m http.server 8771 & python3 tools/stale_test.py
import json
exec(open('tools/sync_test.py').read().split('with sync_playwright() as p:')[0])
from playwright.sync_api import sync_playwright
def login(P,first):
    P.evaluate("()=>{const i=$('#intro');if(i)i.remove()}")
    if first: P.evaluate("()=>A['sync-open']()")
    else: P.click('#onb [data-act=sync-open] >> nth=0')
    P.wait_for_timeout(300);P.evaluate("()=>{$('#sy-em').value='j@t.ch';$('#sy-pw').value='geheim123'}")
    P.click('[data-act=sync-reg]' if first else '[data-act=sync-login]');P.wait_for_timeout(3000);P.evaluate("()=>closeSheet()")
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
    A,eA=newpage(b,'http://localhost:8771/index.html?demo')
    A.evaluate("()=>{S.mcheck=false;S.splash=false;S.eat[iso(new Date())]=[{id:'alt',name:'Alt',kcal:1}];localStorage.setItem('testtrack-v1',JSON.stringify(S));localStorage.setItem('testtrack-intro','1')}")
    A.goto('http://localhost:8771/index.html');A.wait_for_timeout(1500);login(A,True)
    B,eB=newpage(b,'http://localhost:8771/index.html')
    B.context.add_init_script("{const n=Date.now;Date.now=()=>n()+3*3600e3}")
    B.goto('http://localhost:8771/index.html');B.wait_for_timeout(2500);login(B,False)
    B.evaluate("()=>{S.notes=(S.notes||'')+'x';save()}");B.wait_for_timeout(4000)   # Laptop schreibt mit Uhr in der Zukunft
    sid=A.evaluate("()=>S.stock[0].id")
    # iPhone: neue Einträge, Änderung, Löschung
    for n in ['Fr','Sa','So','Mo']:
        A.evaluate("n=>{S.eat[iso(new Date())].push({id:n,name:n,kcal:100});save()}",n);A.wait_for_timeout(3000)
    A.evaluate("id=>{S.stock.find(x=>x.id===id).qty=1;S.eat[iso(new Date())]=S.eat[iso(new Date())].filter(e=>e.id!=='alt');S.trainLog[iso(new Date())]={t:'iPhone-Training'};save()}",sid);A.wait_for_timeout(4000)
    # Laptop öffnet wieder: ändert vor dem Abgleich selbst etwas (altes Lager, eigener Eintrag)
    B.evaluate("()=>{syncPulledAt=Date.now();S.eat[iso(new Date())].push({id:'PC',name:'PC',kcal:1});S.weights=(S.weights||[]);save()}");B.wait_for_timeout(4500)
    B.evaluate("async()=>{await syncPull();await syncPush()}");B.wait_for_timeout(1500)
    A.evaluate("async()=>{await syncPull()}");A.wait_for_timeout(1500)
    for nm,P in [('iPhone',A),('Laptop',B)]:
        r=P.evaluate("id=>({eat:eatList(iso(new Date())).map(e=>e.name),qty:S.stock.find(x=>x.id===id).qty,tr:(S.trainLog[iso(new Date())]||{}).t})",sid);print(nm,r)
        ok&=set(r['eat'])=={'Fr','Sa','So','Mo','PC'} and r['qty']==1 and r['tr']=='iPhone-Training'
    # Manuell: «Alles vom Konto holen» auf dem Laptop
    B.evaluate("()=>{S.eat[iso(new Date())]=[];localStorage.setItem(KEY,JSON.stringify(S))}")
    B.evaluate("()=>A['sync-open']()");B.wait_for_timeout(800);print('Geräteliste:',B.evaluate("()=>$('#sy-devs').innerText.replace(/\\n/g,' | ')"))
    B.click('[data-act=sync-get]');B.wait_for_timeout(3000)
    g=B.evaluate("()=>eatList(iso(new Date())).map(e=>e.name)");print('Laptop nach «Alles vom Konto holen»:',g);ok&=len(g)==5
    B.evaluate("()=>A['sync-open']()");B.wait_for_timeout(900);B.screenshot(path='/tmp/konto.png');print('Fehler:',eA,eB);print('OK' if ok and not(eA or eB) else 'FEHLER');b.close()
