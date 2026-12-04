# CashTrack-Sync-Test mit nachgebautem Firebase (tools/mockfb): Konto, Sync zwischen Geräten und Käufe aus TestTrack.
# Start im Repo: python3 -m http.server 8771 & python3 tools/fin_sync_test.py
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
    ok=lambda c,m:print(('OK  ' if c else 'FEHLER ')+m)
    # Gerät 1: TestTrack mit Konto, echte Daten
    T,eT=newpage(b,'http://localhost:8771/index.html?demo')
    T.evaluate("()=>{S.mcheck=false;S.splash=false;localStorage.setItem('testtrack-v1',JSON.stringify(S));localStorage.setItem('testtrack-intro','1')}")
    T.goto('http://localhost:8771/index.html');T.wait_for_timeout(1500)
    T.evaluate("()=>{['#intro','#mc','#onb'].forEach(s=>{const i=$(s);if(i)i.remove()})}")
    T.evaluate("()=>syncSheet()");T.fill('#sy-em','j@x.ch');T.fill('#sy-pw','geheim1');T.evaluate("()=>syncAuth('reg')");T.wait_for_timeout(1500)
    id=T.evaluate("S.stock.find(it=>unitPrice(it)>0).id")
    T.evaluate(f"()=>A.plus1({{dataset:{{id:'{id}'}}}})");T.wait_for_timeout(3500)
    ok('users/U1/tt/k_buys_0' in STORE and len(json.loads(STORE['users/U1/tt/k_buys_0']['d']))==1,'TestTrack: Kauf online')
    # Gerät 2: CashTrack (eigener Speicher wie Home-Bildschirm-App am iPhone)
    C,eC=newpage(b,'http://localhost:8771/finanz/index.html')
    C.evaluate("()=>syncSheet()");C.fill('#sy-em','j@x.ch');C.fill('#sy-pw','geheim1');C.evaluate("()=>syncAuth('login')");C.wait_for_timeout(2000)
    ok(C.evaluate("syncSt().uid")=='U1','CashTrack angemeldet')
    ok(C.evaluate("F.tx.filter(x=>x.src==='tt').length")==1,'Kauf aus TestTrack übernommen')
    ok(C.evaluate("F.ttSum&&F.ttSum.total")==T.evaluate('r2(spentAll())') and C.evaluate('F.ttSum.monthly')==T.evaluate('S.ttSum.monthly'),'Gesundheits-Total und Kosten pro Monat übernommen')
    ok(abs(C.evaluate('fixMonth()')-C.evaluate('F.ttSum.monthly'))<.01,'Monatskosten in den Fixkosten')
    C.evaluate("()=>A['tx-new']({dataset:{v:'out'}})");C.fill('#tx-amt','8.50');C.fill('#tx-note','Kebab');C.click('#snav-r .strong');C.wait_for_timeout(3500)
    ok(any(k.startswith('users/U1/fin/k_tx_') for k in STORE),'CashTrack-Daten online unter /fin')
    ok(not any(k.startswith('users/U1/tt/k_tx') for k in STORE),'TestTrack-Daten unberührt')
    # Gerät 3: zweites Gerät lädt alles
    D,eD=newpage(b,'http://localhost:8771/finanz/index.html')
    D.evaluate("()=>syncSheet()");D.fill('#sy-em','j@x.ch');D.fill('#sy-pw','geheim1');D.evaluate("()=>syncAuth('login')");D.wait_for_timeout(2000)
    ok(D.evaluate("F.tx.some(x=>x.note==='Kebab')") and D.evaluate("F.tx.filter(x=>x.src==='tt').length")==1,'Zweites Gerät hat alle Buchungen (ohne doppelten Kauf)')
    # weiterer Kauf in TestTrack -> erscheint nach Rückkehr in CashTrack
    T.evaluate(f"()=>A.plus1({{dataset:{{id:'{id}'}}}})");T.wait_for_timeout(3500)
    C.evaluate("()=>{ttAt=0;return ttRun()}");C.wait_for_timeout(800)
    ok(C.evaluate("F.tx.filter(x=>x.src==='tt').length")==2,'Zweiter Kauf übernommen')
    C.evaluate("()=>syncOut()");C.wait_for_timeout(2500)
    ok(C.evaluate("Object.keys(localStorage).filter(k=>/^finanz-v1$/.test(k)).length")==0,'Abmelden leert CashTrack auf dem Gerät')
    print('JS-Fehler:',eT,eC,eD)
    b.close()
