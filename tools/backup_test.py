# Test Online-Sicherungen + «altes Gerät» (Mock-Firebase). Start im Repo: python3 -m http.server 8771 & python3 tools/backup_test.py
import json,sys
sys.argv=['x'];exec(open('tools/sync_test.py').read().split('with sync_playwright() as p:')[0])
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
    A.evaluate("()=>{S.mcheck=false;S.splash=false;localStorage.setItem('testtrack-v1',JSON.stringify(S));localStorage.setItem('testtrack-intro','1')}")
    A.goto('http://localhost:8771/index.html');A.wait_for_timeout(1500);login(A,True)
    # B = PC, meldet sich an (Stand «Freitag»), wird dann nicht mehr benutzt
    B,eB=newpage(b,'http://localhost:8771/index.html');B.wait_for_timeout(2500);login(B,False)
    # A (iPhone) trägt 3 Tage lang ein
    for n in ['Fr-Abend','Sa','So']:
        A.evaluate("n=>{(S.eat[iso(new Date())]=S.eat[iso(new Date())]||[]).push({id:n,name:n,kcal:100});save()}",n);A.wait_for_timeout(3500)
    A.evaluate("async()=>{await bakMaybe(true)}");A.wait_for_timeout(500)
    meta=STORE.get('users/U1/ttbak/meta');print('Sicherungen:',len([k for k,v in meta['l'].items() if not v.get('del')]) if meta else 0)
    # B (alt) öffnet wieder: Migration ändert eat lokal + neuer Eintrag am PC, OHNE vorher zu holen
    B.evaluate("()=>{syncPulledAt=Date.now();(S.eat[iso(new Date())]=S.eat[iso(new Date())]||[]).push({id:'PC',name:'PC',kcal:1});save()}");B.wait_for_timeout(5000)
    A.evaluate("async()=>{await syncPull()}");A.wait_for_timeout(1500)
    la=A.evaluate("()=>eatList(iso(new Date())).map(e=>e.name)");print('iPhone nach PC-Eintrag:',la)
    ok&=all(x in la for x in ['Fr-Abend','Sa','So','PC'])
    # Notfall: Daten weg → aus Online-Sicherung zurückholen
    A.evaluate("()=>{S.eat[iso(new Date())]=[];save()}");A.wait_for_timeout(500)
    A.evaluate("()=>A['sync-open']()");A.wait_for_timeout(300);A.click('[data-act=bak-list]');A.wait_for_timeout(1000)
    A.click('[data-act=bak-use] >> nth=0');A.wait_for_timeout(1500)
    lr=A.evaluate("()=>eatList(iso(new Date())).map(e=>e.name)");print('Nach Wiederherstellen:',lr);ok&=all(x in lr for x in ['Fr-Abend','Sa','So'])
    # Warnkarte bei Fehler
    A.evaluate("()=>{const st=syncSt();st.err='Bitte neu anmelden';st.last=Date.now()-3600e3;syncSave(st);go('home')}")
    w=A.evaluate("()=>!!document.querySelector('.sync-warn')");print('Warnkarte (nach 30 s Startzeit):',w)
    # Anmelden mit Daten auf beiden Seiten → «zusammenführen»
    C,eC=newpage(b,'http://localhost:8771/index.html?demo')
    C.evaluate("()=>{S.mcheck=false;S.splash=false;(S.eat[iso(new Date())]=S.eat[iso(new Date())]||[]).push({id:'C1',name:'C-Gerät',kcal:5});localStorage.setItem('testtrack-v1',JSON.stringify(S));localStorage.setItem('testtrack-intro','1')}")
    C.goto('http://localhost:8771/index.html');C.wait_for_timeout(1500);C.evaluate("()=>A['sync-open']()");C.wait_for_timeout(300)
    C.evaluate("()=>{$('#sy-em').value='j@t.ch';$('#sy-pw').value='geheim123'}");C.click('[data-act=sync-login]');C.wait_for_timeout(2500)
    C.click('[data-act=sync-pick][data-v=merge]');C.wait_for_timeout(4000)
    lc=C.evaluate("()=>eatList(iso(new Date())).map(e=>e.name)");print('Gerät C zusammengeführt:',lc);ok&=('C-Gerät' in lc and 'Sa' in lc)
    print('Fehler:',eA,eB,eC);print('OK' if ok and not(eA or eB or eC) else 'FEHLER');b.close()
