import json,sys,time
from playwright.sync_api import sync_playwright
SKIP={'reset','sync-out','pres-on','pres-off','export','ics','push-on','push-off','push-test','scan','supp-scan','supp-scan-photo','supp-scan-old','scan-live-old','sh-scan','sc-go','supp-photo','ph-go','close','go','intro','sync-login','sync-reg','sync-reset','sync-now','rv-ai','dr-pdf','nu-pdf','tr-pdf','bp-pdf','h-pdf','health-pdf','hab-pdf','blood-pdf','blood-report','blood-orig','backup-later'}
W=int(sys.argv[1]) if len(sys.argv)>1 else 390
PAGES=sys.argv[2].split(',')
res={'errs':[],'clicked':0,'sheets':set()}
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
    pg=b.new_context(service_workers='block',viewport={'width':W,'height':844}).new_page()
    cur={'where':''}
    pg.on('pageerror',lambda e:(res['errs'].append(cur['where']+' :: '+str(e)[:200]),print('ERR',cur['where'],str(e)[:200],flush=True)))
    pg.on('dialog',lambda d:d.dismiss())
    pg.goto('http://localhost:8771/index.html?demo');pg.wait_for_timeout(1500);pg.evaluate("()=>{if($('#mc'))mcClose()}")
    acts_js="""(sel)=>[...document.querySelectorAll(sel+' [data-act]')].filter(e=>e.offsetParent||e.closest('.sheet')).map((e,i)=>({i,act:e.dataset.act,key:e.dataset.act+'|'+JSON.stringify(e.dataset)}))"""
    def reset_state(page):
        pg.evaluate("()=>{closeSheet();if($('#mc'))mcClose();const i=$('#intro');if(i)i.remove()}");pg.wait_for_timeout(150)
        pg.evaluate(f"()=>go('{page}')");pg.wait_for_timeout(200)
    def click_nth(sel,i):
        return pg.evaluate("""([sel,i])=>{const L=[...document.querySelectorAll(sel+' [data-act]')].filter(e=>e.offsetParent||e.closest('.sheet'));const e=L[i];if(!e)return false;e.click();return true}""",[sel,i])
    for page in PAGES:
        reset_state(page)
        L=pg.evaluate(acts_js,'#'+page)
        seen=set()
        for a in L:
            if a['act'] in SKIP or a['key'] in seen:continue
            seen.add(a['key'])
            reset_state(page);cur['where']=f'{page}>{a["act"]}'
            if not click_nth('#'+page,a['i']):continue
            res['clicked']+=1;pg.wait_for_timeout(220)
            if pg.evaluate("()=>document.body.classList.contains('open')"):
                title=pg.evaluate("()=>($('#sheet-c .st')||{}).textContent||''");
                if title in res['sheets']:continue
                res['sheets'].add(title)
                SL=pg.evaluate(acts_js,'#sheet-c');sseen=set()
                for s in SL[:40]:
                    if s['act'] in SKIP or s['key'] in sseen:continue
                    sseen.add(s['key'])
                    reset_state(page);click_nth('#'+page,a['i']);pg.wait_for_timeout(200)
                    cur['where']=f'{page}>{a["act"]}>[{title}]>{s["act"]}'
                    if click_nth('#sheet-c',s['i']):res['clicked']+=1;pg.wait_for_timeout(150)
    b.close()
print('FERTIG',PAGES,'Klicks:',res['clicked'],'Fenster:',len(res['sheets']))
print('\n'.join(sorted(set(res['errs']))) or 'keine JS-Fehler')
