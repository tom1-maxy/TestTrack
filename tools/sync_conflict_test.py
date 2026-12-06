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
    A,eA=newpage(b,'http://localhost:8771/index.html?demo')
    A.evaluate("()=>{S.mcheck=false;S.splash=false;localStorage.setItem('testtrack-v1',JSON.stringify(S));localStorage.setItem('testtrack-intro','1')}")
    A.goto('http://localhost:8771/index.html');A.wait_for_timeout(1500)
    A.evaluate("()=>A['sync-open']()");A.wait_for_timeout(300);A.evaluate("()=>{$('#sy-em').value='j@t.ch';$('#sy-pw').value='geheim123'}");A.click('[data-act=sync-reg]');A.wait_for_timeout(2500);A.evaluate("()=>closeSheet()")
    B,eB=newpage(b,'http://localhost:8771/index.html');B.wait_for_timeout(2500);B.evaluate("()=>{const i=$('#intro');if(i)i.remove()}")
    B.click('#onb [data-act=sync-open] >> nth=0');B.wait_for_timeout(300);B.evaluate("()=>{$('#sy-em').value='j@t.ch';$('#sy-pw').value='geheim123'}");B.click('[data-act=sync-login]');B.wait_for_timeout(3000);B.evaluate("()=>closeSheet()")
    ts=A.evaluate("()=>iso(new Date())")
    # A (iPhone) trägt ein und schickt; B (PC) trägt gleichzeitig ein, ohne vorher zu holen
    A.evaluate("()=>{(S.eat[iso(new Date())]=S.eat[iso(new Date())]||[]).push({id:'A1',name:'iPhone-Essen',kcal:500});save()}");A.wait_for_timeout(4000)
    B.evaluate("()=>{syncPulledAt=Date.now();(S.eat[iso(new Date())]=S.eat[iso(new Date())]||[]).push({id:'B1',name:'PC-Essen',kcal:300});save()}")
    A.wait_for_timeout(3500);B.wait_for_timeout(4000)
    cloud=json.loads(STORE['users/U1/tt/k_eat_0']['d'])[ts]
    print('Konto heute:',[e['name'] for e in cloud])
    A.evaluate("async()=>{await syncPull()}");A.wait_for_timeout(1500)
    print('A heute:',A.evaluate("()=>eatList(iso(new Date())).map(e=>e.name)"))
    print('B heute:',B.evaluate("()=>eatList(iso(new Date())).map(e=>e.name)"))
    print('Schnappschüsse A/B:',A.evaluate("()=>JSON.parse(localStorage.getItem(KEY+'-snap')||'[]').length"),B.evaluate("()=>JSON.parse(localStorage.getItem(KEY+'-snap')||'[]').length"))
    print('B dbg:',B.evaluate("async()=>{const st=syncSt();const m=await FB.fs.getDoc(metaRef(st.uid));return JSON.stringify({lt:st.t.eat,rt:m.data().k.eat,lh:st.h.eat,cur:hashStr(JSON.stringify(S.eat)),keys:Object.keys(st.h).length})}"));print('B push direkt:',B.evaluate("async()=>{try{await syncPush();return JSON.stringify(syncSt().err||'ok')}catch(e){return String(e)}}"));print('B sync:',B.evaluate("()=>JSON.stringify({err:syncSt().err,busy:syncBusy,uid:syncSt().uid})"));B.wait_for_timeout(4000);print('B danach:',B.evaluate("()=>eatList(iso(new Date())).map(e=>e.name)"),'Konto:',[e['name'] for e in json.loads(STORE['users/U1/tt/k_eat_0']['d'])[ts]])
    print('errs',eA,eB);b.close()
