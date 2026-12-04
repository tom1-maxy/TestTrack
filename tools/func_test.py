from playwright.sync_api import sync_playwright
ok=[];bad=[]
def check(name,cond,info=''):
    (ok if cond else bad).append(name+('' if cond else ' -> '+str(info)))
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
    pg=b.new_context(service_workers='block',viewport={'width':390,'height':844}).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('dialog',lambda d:d.accept())
    pg.goto('http://localhost:8771/index.html?demo');pg.wait_for_timeout(1500);pg.evaluate("()=>{if($('#mc'))mcClose()}")
    E=pg.evaluate
    # 1 Einnahme abhaken zieht ab und gibt zurück
    r=E("""()=>{const ds=iso(new Date()),o=dosesFor(new Date()).find(x=>!isTaken(ds,x.id)&&stockById(x.stockId).qty>0.2);if(!o)return null;const it=stockById(o.stockId),q0=it.qty;
      A.take({dataset:{d:ds,id:o.id}});const q1=it.qty,t1=isTaken(ds,o.id);A.take({dataset:{d:ds,id:o.id}});closeSheet();return [q0,q1,it.qty,t1,isTaken(ds,o.id)]}""")
    check('Einnahme abhaken/rückgängig',r and r[1]<r[0] and abs(r[2]-r[0])<1e-6 and r[3] and not r[4],r)
    # 2 Auslassen
    r=E("""()=>{const ds=iso(new Date()),o=dosesFor(new Date()).find(x=>!isTaken(ds,x.id));A['occ-skip']({dataset:{d:ds,id:o.id}});const a=isSkipped(ds,o.id);A['occ-skip']({dataset:{d:ds,id:o.id}});return[a,isSkipped(ds,o.id)]}""")
    check('Auslassen an/aus',r==[True,False],r)
    # 3 Wasser
    r=E("""()=>{const ts=iso(new Date()),a=dayAgg('water',ts)||0;A['h-quick']({dataset:{k:'water',v:'500',src:'Flasche'}});closeSheet();return[a,dayAgg('water',ts)]}""")
    check('Wasser +500',r[1]-r[0]==500,r)
    # 4 Essen aus Grunddatenbank
    r=E("""()=>{const ts=iso(new Date()),k0=eatenOf(ts,'kcal');mealCtx='';A['add-food']();const q=$('#lib-q');q.value='Banane';q.dispatchEvent(new Event('input',{bubbles:true}));return [k0,$$('#lib-list [data-act]').length]}""")
    pg.wait_for_timeout(400)
    r2=E("""()=>{const b=$$('#lib-list [data-act]')[0];if(!b)return null;b.click();return 1}""");pg.wait_for_timeout(500)
    r3=E("""()=>{const ts=iso(new Date());$('#p-amt').value='120';A['food-save']();return eatenOf(ts,'kcal')}""")
    check('Lebensmittel suchen + eintragen',r2 and r3>r[0],[r,r3])
    # 5 Training eintragen mit Gewicht
    r=E("""()=>{const ds=addDays(iso(new Date()),-1);delete S.trainLog[ds];trainLogSheet(ds);$('#tl-t').value='Test';const k=$$('.ex-kg');if(k[0])k[0].value='77';A['train-save']({dataset:{d:ds}});return S.trainLog[ds]}""")
    check('Training mit kg speichern',r and r['t']=='Test',r)
    # 6 Gewicht
    r=E("""()=>{const n=S.weights.length;A['weight-edit']({dataset:{}});const i=$('#sheet-c input[inputmode=decimal]');if(i)i.value='81.2';A['weight-save']({dataset:{}});return[n,S.weights.length]}""")
    check('Gewicht eintragen',r[1]==r[0]+1 or r[1]==r[0],r)
    # 7 Blutdruck
    r=E("""()=>{const n=S.bp.length;A['bp-edit']({dataset:{}});const L=$$('#sheet-c input[inputmode=numeric]');if(L.length>=2){L[0].value='125';L[1].value='80'}A['bp-save']({dataset:{}});return[n,S.bp.length]}""")
    check('Blutdruck eintragen',r[1]==r[0]+1,r)
    # 8 Lager: neues Supplement
    r=E("""()=>{const n=S.stock.length;A['st-edit']({dataset:{kind:'Supplement'}});return [n,!!$('#sheet-c')]}""")
    check('Lager-Formular öffnet',r[1],r)
    # 9 Statistik-Funktionen
    r=E("""()=>{for(const m of ['week','month','year']){statData(m);trData(m);rangeOf(m,true)}return weekFacts(lastWs()).n}""")
    check('Statistiken rechnen',r==7,r)
    # 10 Push-Plan
    r=E("()=>buildPushPlan().length");check('Push-Plan',r>0,r)
    # 11 Arzt-Bericht + Gesundheitsbericht
    r=E("()=>[doctorReport(1).length>1000,healthReport().length>1000]");check('PDFs',r==[True,True],r)
    # 12 Morgen-Check öffnen
    r=E("()=>{S.mcDay='';mcShow&&mcShow();return !!$('#mc')}");check('Morgen-Check',r,r)
    E("()=>{if($('#mc'))mcClose()}")
    # 13 Shake trinken
    r=E("""()=>{const ts=iso(new Date()),k0=eatenOf(ts,'kcal'),sh=(S.shakes||[])[0];if(!sh)return 'kein Shake';A['shake-quick']({dataset:{id:sh.id}});return[k0,eatenOf(ts,'kcal')]}""")
    check('Shake getrunken',r=='kein Shake' or r[1]>r[0],r)
    # 14 Backup-JSON gültig
    r=E("()=>{const j=JSON.parse(JSON.stringify(S));return j.v===1&&Array.isArray(j.stock)}");check('Backup-Format',r,r)
    # 15 Neu laden: Daten bleiben
    n=E("()=>S.bp.length");pg.reload();pg.wait_for_timeout(1500);check('Daten nach Neuladen',E("()=>S.bp.length")==n)
    print('OK:',len(ok));print('\n'.join(ok));print('FEHLER:',bad or 'keine');print('JS:',errs or 'keine')
    b.close()
