# Sync-Test mit nachgebautem Firebase (tools/mockfb). Start im Repo: python3 -m http.server 8771 & python3 tools/sync_test.py
import json
from playwright.sync_api import sync_playwright
STORE={};USERS={};REQ=[]
def deep(a,b):
    for k,v in b.items():
        if isinstance(v,dict) and isinstance(a.get(k),dict): deep(a[k],v)
        else: a[k]=v
def mockfs(op,path,data):
    REQ.append(op)
    if op=='get': return json.dumps(STORE.get(path))
    if op=='batch':
        for o in json.loads(data):
            if o[0]=='set':
                if o[3] and path!=None and o[1] in STORE: deep(STORE[o[1]],o[2])
                else: STORE[o[1]]=json.loads(json.dumps(o[2]))
            else: STORE.pop(o[1],None)
        return 'ok'
def mockauth(kind,em,pw):
    if '@' not in em: return json.dumps({'err':'auth/invalid-email'})
    if kind=='reg':
        if em in USERS: return json.dumps({'err':'auth/email-already-in-use'})
        if len(pw)<6: return json.dumps({'err':'auth/weak-password'})
        USERS[em]={'pw':pw,'uid':'U'+str(len(USERS)+1)}
    u=USERS.get(em)
    if not u or u['pw']!=pw: return json.dumps({'err':'auth/invalid-credential'})
    return json.dumps({'user':{'uid':u['uid'],'email':em}})
SRC={'firebase-app.js':open('tools/mockfb/app.js').read(),'firebase-auth.js':open('tools/mockfb/auth.js').read(),'firebase-firestore.js':open('tools/mockfb/fs.js').read()}
def newpage(b,url):
    ctx=b.new_context(service_workers='block',viewport={'width':390,'height':844},device_scale_factor=2,timezone_id='Europe/Zurich')
    ctx.expose_function('__mockFS',mockfs);ctx.expose_function('__mockAuth',mockauth)
    ctx.route('https://www.gstatic.com/firebasejs/**',lambda r:r.fulfill(status=200,content_type='application/javascript',headers={'Access-Control-Allow-Origin':'*'},body=SRC[r.request.url.split('/')[-1]]))
    pg=ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('dialog',lambda d:d.accept())
    pg.goto(url);pg.wait_for_timeout(1500);return pg,errs
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
    # Gerät A: Demo-Daten laden, dann als "echte" Daten (ohne ?demo) neu öffnen
    A,eA=newpage(b,'http://localhost:8771/index.html?demo')
    A.evaluate("()=>{S.mcheck=false;S.splash=false;localStorage.setItem('testtrack-v1',JSON.stringify(S))}")
    A.goto('http://localhost:8771/index.html');A.wait_for_timeout(1500)
    A.evaluate("()=>{go('settings')}");A.wait_for_timeout(500)
    print('A label:',A.evaluate("()=>$('#sync-rs').textContent"))
    A.click('[data-act=sync-open]');A.wait_for_timeout(500)
    A.fill('#sy-em','julian@test.ch');A.fill('#sy-pw','123');A.click('[data-act=sync-reg]');A.wait_for_timeout(800)
    print('A schwaches PW:',A.evaluate("()=>$('#sy-msg').textContent"))
    A.fill('#sy-pw','geheim123');A.click('[data-act=sync-reg]');A.wait_for_timeout(2500)
    print('A nach Registrierung: store keys',len(STORE),'| sync',A.evaluate("()=>{const s=syncSt();return [s.uid,s.email,Object.keys(s.h).length,s.err||'']}"))
    A.screenshot(path='/tmp/s_a1.png')
    # Gerät B: frisch, Onboarding -> "Schon ein Konto? Anmelden"
    B,eB=newpage(b,'http://localhost:8771/index.html');B.wait_for_timeout(3500);B.evaluate("()=>{const i=$('#intro');if(i)i.remove()}")
    print('B onboarding:',B.evaluate("()=>!!$('#onb')"))
    B.click('#onb [data-act=sync-open] >> nth=0');B.wait_for_timeout(500)
    B.fill('#sy-em','julian@test.ch');B.fill('#sy-pw','falsch');B.click('[data-act=sync-login]');B.wait_for_timeout(800)
    print('B falsches PW:',B.evaluate("()=>$('#sy-msg').textContent"))
    B.fill('#sy-pw','geheim123');B.click('[data-act=sync-login]');B.wait_for_timeout(2500)
    print('B nach Login: onb weg',not B.evaluate("()=>!!$('#onb')"),'| lager',B.evaluate("()=>S.stock.length"),'vs A',A.evaluate("()=>S.stock.length"),'| shakes',B.evaluate("()=>(S.shakes||[]).length"))
    # Änderung auf A -> B holt sie
    A.evaluate("()=>{S.stock[0].name='GEÄNDERT auf A';save()}");A.wait_for_timeout(3500)
    B.evaluate("()=>syncPull().then(n=>window.__n=n)");B.wait_for_timeout(1000)
    print('B sieht Änderung:',B.evaluate("()=>[window.__n,S.stock[0].name]"))
    # Änderung auf B -> A holt per Neustart
    B.evaluate("()=>{S.profile.name='Julian B';save()}");B.wait_for_timeout(3500)
    A.reload();A.wait_for_timeout(3500)
    print('A nach Neustart:',A.evaluate("()=>S.profile.name"),'| status',A.evaluate("()=>syncLabel()"))
    # Gerät C: hat eigene Daten -> Auswahl
    C,eC=newpage(b,'http://localhost:8771/index.html?demo')
    C.evaluate("()=>{S.splash=false;S.mcheck=false;S.profile.name='C eigene';localStorage.setItem('testtrack-v1',JSON.stringify(S))}");C.goto('http://localhost:8771/index.html');C.wait_for_timeout(1500)
    C.evaluate("()=>A['sync-open']()");C.wait_for_timeout(500);C.fill('#sy-em','julian@test.ch');C.fill('#sy-pw','geheim123');C.click('[data-act=sync-login]');C.wait_for_timeout(1500)
    print('C Auswahl:',C.evaluate("()=>document.querySelector('.sheet').innerText.slice(0,40)"))
    C.screenshot(path='/tmp/s_c1.png')
    C.click('[data-act=sync-pick][data-v=cloud]');C.wait_for_timeout(2500)
    print('C nach Cloud laden:',C.evaluate("()=>S.profile.name"),'| Sicherung vorhanden',C.evaluate("()=>!!localStorage.getItem(KEY+'-vor-sync')"))
    # Abmelden
    C.evaluate("()=>{S.profile.name='C kurz vor Abmelden';save()}")
    C.evaluate("()=>A['sync-open']()");C.wait_for_timeout(500);C.screenshot(path='/tmp/s_c2.png');C.click('[data-act=sync-out]');C.wait_for_timeout(3500)
    print('C abgemeldet + geleert:',C.evaluate("()=>[Object.keys(localStorage).filter(k=>/^testtrack/.test(k)).filter(k=>k!=='testtrack-v1'||JSON.parse(localStorage[k]).profile.onboarded),S.stock.length,!!$('#onb')]"))
    print('Letzte Änderung online:',json.loads(STORE[[k for k in STORE if 'k_profile' in k][0]]['d'])['name'])
    C.evaluate("()=>{const i=$('#intro');if(i)i.remove()}");C.click('#onb [data-act=sync-open] >> nth=0');C.wait_for_timeout(500);C.fill('#sy-em','julian@test.ch');C.fill('#sy-pw','geheim123');C.click('[data-act=sync-login]');C.wait_for_timeout(2500)
    print('C wieder angemeldet:',C.evaluate("()=>[S.profile.name,S.stock.length,!!$('#onb')]"))
    # Demo: nichts
    D,eD=newpage(b,'http://localhost:8771/index.html?demo');print('Demo label:',D.evaluate("()=>syncLabel()"))
    print('Firestore-Dokumente:',sorted(STORE.keys())[:6],'...',len(STORE))
    print('errs',eA,eB,eC,eD);b.close()
