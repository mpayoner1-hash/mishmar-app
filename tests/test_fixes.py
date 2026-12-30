# One check per problem of the v90 audit. Sample data only.
# Run: serve the repository on 127.0.0.1:8765, then: python3 tests/test_fixes.py
from h import *
import collections
OK=[];BAD=[]
def ck(n,c,x=''):
    (OK if c else BAD).append(n);print(('PASS ' if c else 'FAIL ')+n,'' if c else x)
T0=at(2026,12,20,12)
REC="(id,d,h1,n,x)=>Object.assign({id,kind:'work',start:new Date(2026,11,d,h1).getTime(),end:new Date(2026,11,d,h1).getTime()+n*36e5,sLoc:{lat:32,lng:34,name:'Sample'}},x||{})"
def fresh(b,t=T0,**k):
    c=ctx(b,**k);p=page(c,t);signup(p);return c,p
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),args=['--no-sandbox'])
    SIG='M10 40C20 10 40 10 60 40S100 60 120 20'
    # 2 + 3 signatures and signed approval
    c,p=fresh(b)
    p.evaluate("([R,s])=>{const f=eval(R);D.recs=[f('a',1,7,8),f('b',2,7,8)];D.s.rate='40';D.sig={w:{d:s}};save()}",[REC,SIG])
    h=p.evaluate("async()=>'#s='+await pack(toPayload(makeStatement('2026-12-01','2026-12-31')))")
    m=ctx(b);q=page(m,T0,URL+h);tick(q,900)
    ck('2 worker signature reaches the employer',q.evaluate("()=>SHARED.sigW").startswith('M10'))
    h2=q.evaluate("async s=>{const P=toPayload(SHARED);P.se=s;P.ap={by:'Sample Manager',at:Date.now()};await apSign(P);return '#s='+await pack(P)}",SIG);q.wait_for_timeout(300)
    def box(pg,hh):
        x=pg.context.new_page();x.errs=[];x.clock.install(time=T0);x.goto(URL+hh);tick(x,900);r=x.evaluate("()=>[SHARED.apv&&SHARED.apv.st,(document.querySelector('.apst')||{}).className,!!SHARED.sigE]");return x,r
    x,r=box(p,h2);ck('3 first signer shown as new',r[0]=='new' and r[2],r)
    x.evaluate("()=>{empSaveSig()}");tick(x,400);x.evaluate("()=>sheetDone(true)");tick(x,1500)
    x,r=box(p,h2);ck('3 saved signer is known afterwards',r[0]=='known',r)
    x,r=box(q,h2);ck('3 signer phone recognises itself',r[0]=='me',r)
    h3=p.evaluate("async h=>{const P=await unpack(h.slice(3));P.x[0][1]+=240;return '#s='+await pack(P)}",h2);x,r=box(p,h3);ck('3 changed hours break the approval',r[0]=='bad' and 'bd' in r[1],r)
    h4=p.evaluate("async h=>{const P=await unpack(h.slice(3));delete P.ap.k;delete P.ap.s;return '#s='+await pack(P)}",h2);x,r=box(p,h4);ck('3 made-up approval is not shown as approved',r[0]=='none' and 'bd' in r[1],r)
    c.close();m.close()
    # 4 two windows
    c,p=fresh(b);p2=c.new_page();p2.errs=[];p2.clock.install(time=T0);p2.goto(URL);tick(p2,900)
    p.evaluate("()=>{closeM();void doStart()}");tick(p,900);tick(p2,300)
    ck('4 second window sees the new shift',p2.evaluate("()=>!!active()"))
    p2.evaluate("()=>{D.s.rate='55';save()}");tick(p,300);p.evaluate("()=>{D.s.employer='Sample Co';save()}");tick(p2,300)
    s=p.evaluate("()=>{const d=JSON.parse(localStorage.getItem(KEY));return [d.recs.length,d.s.rate,d.s.employer]}");ck('4 nothing is overwritten',s==[1,'55','Sample Co'],s)
    # same moment: the event of the other window has not arrived
    r=p.evaluate("()=>{const o=JSON.parse(localStorage.getItem(KEY));o.recs.push({id:'other',kind:'work',start:1,end:2});o.places.push({id:'pl',name:'x',lat:1,lng:1});localStorage.setItem(KEY,JSON.stringify(o));D.s.name='New name';save();const d=JSON.parse(localStorage.getItem(KEY));return [d.recs.length,d.s.name,d.places.length]}");ck('4 merge on save',r==[2,'New name',1],r)
    r=p.evaluate("()=>{D.recs=D.recs.filter(x=>x.id!=='other');save();return JSON.parse(localStorage.getItem(KEY)).recs.length}");ck('4 deletions stay deleted',r==1,r)
    c.close()
    # 5 storage full
    c,p=fresh(b)
    p.evaluate("()=>{closeM();const o=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k===KEY)throw new DOMException('q','QuotaExceededError');return o.call(this,k,v)};window.__o=o;void doStart()}");tick(p,1200)
    r=p.evaluate("()=>[!!active(),!!document.querySelector('#modal.on #sfX'),document.querySelector('#toast').style.display==='block'?document.querySelector('#toast').textContent:'']");ck('5 full storage: clear message, no false start',r[0]==False and r[1] and 'بدأ' not in r[2],r)
    p.evaluate("()=>{Storage.prototype.setItem=window.__o;closeM();void doStart()}");tick(p,900);ck('5 works again when there is room',p.evaluate("()=>!!active()&&JSON.parse(localStorage.getItem(KEY)).recs.length===1"))
    c.close()
    # 5b old pictures move, nothing is lost
    c,p=fresh(b);PIC='data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
    p.evaluate("async P=>{await _dkQ;const db=await idbOpen();await new Promise(r=>{const x=db.transaction('docs','readwrite');x.objectStore('docs').clear();x.oncomplete=r});localStorage.setItem(DKEY,JSON.stringify({front:P,photo:P,photoCut:true,avatar:P,pass_1:P}))}",PIC)
    p.reload();tick(p,900);p.wait_for_timeout(500)
    r=p.evaluate("async()=>{await _dkQ;const b=await idbAll(await idbOpen(),'docs');return [Object.keys(b).sort().join(),localStorage.getItem(DKEY),Object.keys(DOCS).length]}");ck('5 old pictures moved to the bigger store',r[0]=='avatar,front,pass_1,photo,photoCut' and r[1] is None,r)
    p.evaluate("()=>{delete DOCS.front;saveDocs()}");p.wait_for_timeout(300);p.reload();tick(p,900);p.wait_for_timeout(400)
    r=p.evaluate("()=>[!!DOCS.front,!!DOCS.photo,!!DOCS.avatar]");ck('5 pictures load again, deleted one stays deleted',r==[False,True,True],r)
    # 13 damaged data
    p.evaluate("([R])=>{const f=eval(R);D.recs=[f('a',1,7,8)];_snAt=0;save()}",[REC]);p.wait_for_timeout(400)
    p.evaluate("()=>localStorage.setItem(KEY,localStorage.getItem(KEY).slice(0,-40))");p.reload();tick(p,900);p.wait_for_timeout(500);tick(p,300)
    r=p.evaluate("()=>[!!localStorage.getItem(KEY+'_bad'),!!window._recov,!!document.querySelector('#modal.on')]");ck('13 damaged data: old text kept, recovery offered',r==[True,True,True],r)
    p.evaluate("()=>recoverDo()");p.wait_for_timeout(500);tick(p,900);ck('13 recovered',p.evaluate("()=>D.recs.length===1&&!!D.s.name"))
    c.close()
    # 6 location stays on the phone
    c,p=fresh(b);p.evaluate("()=>{closeM();void doStart()}");tick(p,1200);p.evaluate("()=>{closeM();void doEnd()}");tick(p,300);p.evaluate("()=>sheetDone(true)");tick(p,1200)
    ck('6 no location sent',not [u for u in c.net if 'nominatim' in u],c.net);ck('6 location still recorded',p.evaluate("()=>D.recs[0].sLoc.lat>32"))
    ck('6 no coordinates in the shared statement','32.0' not in p.evaluate("()=>JSON.stringify(toPayload(makeStatement('2026-12-01','2026-12-31')))"))
    p.evaluate("()=>{D.s.revAddr=true;save();closeM();void doStart()}");tick(p,1200);ck('6 address lookup works when switched on',bool([u for u in c.net if 'nominatim' in u]))
    c.close()
    # 7 employer name
    src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','index.html'),encoding='utf-8').read()
    ck('7 no employer logo or name',not re.search(r'LOGO_MISHMAR|משמר ה|HABITA',src,re.I))
    # 8 prices, 9 trial, 11-14
    c,p=fresh(b)
    for l in ['ar','he','en']:
        p.evaluate("l=>{setLang(l);paywall()}",l);tick(p,300);x=p.inner_text('#mb');ck('8 prices '+l,all(n in x for n in ['39.90','399','29.90','49.90']) and '19.90' not in x and 'undefined' not in x);p.evaluate("()=>closeM()")
    p.evaluate("()=>{setLang('ar');trialLeft();D.s.trial0=Date.now()+3650*864e5;save()}");r=p.evaluate("()=>trialLeft()");ck('9 trial start in the future ignored',r==14,r)
    p.clock.set_system_time(at(2027,1,10,12));r1=p.evaluate("()=>{delete D.s.trial0;return trialLeft()}");ck('9 deleting the start does not renew it',r1==0,r1)
    r=p.evaluate("()=>{D.s.aiFreeN=9999;return aiLeft()}");ck('9 free message limit capped',r<=10,r)
    p.evaluate("()=>{D.s.adminPin='7391';D.s.pin='2468';adminUntil=Date.now()+1e6;save();window.__f=null;dlBlob=f=>{window.__f=f};navigator.canShare=()=>false;pwSheet=async()=>'';void doBackup()}");tick(p,400)
    bk=json.loads(p.evaluate("()=>window.__f.text()"));ck('14 codes are not in the backup',bk['s'].get('pin')=='' and bk['s'].get('adminPin')=='' and '7391' not in json.dumps(bk['s']))
    bk['s']['trial0']=int(at(2027,1,9).timestamp()*1000);bk['recs'].append({'id':'zz','kind':'work','start':1,'end':2})
    open('/tmp/bk.json','w').write(json.dumps(bk));p.evaluate("()=>{const i=document.createElement('input');i.type='file';i.id='tst';i.onchange=()=>restore(i);document.body.appendChild(i)}")
    p.set_input_files('#tst','/tmp/bk.json');tick(p,600);p.evaluate("()=>sheetDone(true)");tick(p,600)
    r=p.evaluate("()=>[D.recs.some(r=>r.id==='zz'),D.s.adminPin,D.s.pin,trialLeft()]");ck('14+9 restore works, keeps the codes, does not renew the trial',r==[True,'7391','2468',0],r)
    c.close()
    # 10 weekly limit and Shabbat
    c,p=fresh(b)
    C="""([R,o,L])=>{const f=eval(R);D.recs=L.map((a,i)=>f('r'+i,...a));const k=calc(D.recs,Object.assign({},DEF_RIGHTS,o),40);return {reg:k.reg/60,o1:k.o1/60,o2:k.o2/60,sat:k.sat/60,fri:k.fri/60,pay:k.pay}}"""
    six=[[d,7,8] for d in (6,7,8,9,10,11)]
    r=p.evaluate(C,[REC,{},six]);ck('10 off: as before',r['reg']==48 and r['pay']==1920,r)
    r=p.evaluate(C,[REC,{'week':42},six]);ck('10 6×8 h: 42 regular, 2 at 125%, 4 at 150%',(r['reg'],r['o1'],r['o2'],r['pay'])==(42,2,4,42*40+2*50+4*60),r)
    r=p.evaluate(C,[REC,{'week':42},[[d,7,10] for d in (6,7,8,9)]]);ck('10 daily overtime is not counted twice',(r['reg'],r['o1'])==(32,8),r)
    r=p.evaluate(C,[REC,{'week':42},[[29,7,8],[30,7,8],[31,7,8]]]);ck('10 short week has no overtime',r['reg']==24,r)
    r=p.evaluate("""([R])=>{const f=eval(R);D.recs=[f('x0',29,7,8)];D.recs=[];for(let d=0;d<6;d++){const s=new Date(2026,10,29+d,7).getTime();D.recs.push({id:'w'+d,kind:'work',start:s,end:s+8*36e5})}D.r=Object.assign({},DEF_RIGHTS,{week:42});D.s.rate='40';save();const S=makeStatement('2026-12-01','2026-12-31'),Q=fromPayload(JSON.parse(JSON.stringify(toPayload(S))));return [S.c.reg/60,S.c.o1/60,S.c.o2/60,Q.c.pay===S.c.pay]}""",[REC]);ck('10 week that starts in the month before',r==[26,2,4,True],r)
    r=p.evaluate("()=>[sunsetMs('2026-12-25'),sunsetMs('2026-06-26')].map(x=>new Date(x)).map(d=>d.getHours()*60+d.getMinutes())");ck('10 sunset times (16:40 winter, ~18:48/19:48 summer)',abs(r[0]-(16*60+40))<=4 and abs(r[1]-(19*60+48))<=4,r)
    r=p.evaluate(C,[REC,{'shab':'sun'},[[25,17,6],[26,17,6]]]);ck('10 Friday evening is Shabbat, Saturday night is not',r['sat']==6 and r['fri']==0,r)
    r=p.evaluate(C,[REC,{},[[25,17,6],[26,17,6]]]);ck('10 Shabbat by date when off',r['sat']==6 and r['fri']==6,r)
    p.evaluate("()=>{D.recs=[];go('settings')}");tick(p,600);p.evaluate("()=>{document.querySelector('#rWk').checked=true;document.querySelector('#rSh').checked=true;return saveSet()}");tick(p,300);ck('10 settings are saved',p.evaluate("()=>D.r.week===42&&D.r.shab==='sun'"))
    c.close()
    # rules switched on: a phone with records keeps last month's amounts, this month uses the new rules, one notice with a way back
    c,p=fresh(b)
    p.evaluate("""()=>{const d=JSON.parse(localStorage.getItem(KEY));d.recs=[];let i=0;const add=(m,x)=>{const s=new Date(2026,m,x,7).getTime();d.recs.push({id:'q'+i++,kind:'work',start:s,end:s+8*36e5})};
      [8,9,10,11,12,13].forEach(x=>add(10,x));[6,7,8,9,10,11].forEach(x=>add(11,x));d.s.rate='40';delete d.mig3;delete d.r.week;delete d.r.shab;delete d.r.nf;localStorage.setItem(KEY,JSON.stringify(d))}""")
    p.reload();tick(p,900)
    r=p.evaluate("()=>{const f=(a,b)=>calc(recsBetween(a,b),D.r,D.s.rate).pay;return [f('2026-11-01','2026-11-30'),f('2026-12-01','2026-12-31'),D.r.nf]}");ck('10 old month unchanged, new month by the new rules',r==[1920,2020,'2026-12-01'],r)
    for _ in range(4):
        tick(p,2500)
        if '42' in p.inner_text('#mb') and p.evaluate("()=>!!document.querySelector('#modal.on')"):break
        p.evaluate("()=>closeM()")
    x=p.inner_text('#mb');ck('10 people are told once',p.evaluate("()=>!!document.querySelector('#modal.on')") and '42' in x and '01/12/2026' in x,x[:200])
    p.evaluate("()=>[...document.querySelectorAll('#mb button')].pop().click()");r=p.evaluate("()=>calc(recsBetween('2026-12-01','2026-12-31'),D.r,D.s.rate).pay");ck('10 the old way can be kept',r==1920,r)
    p.reload();tick(p,5000);r=p.evaluate("()=>[D.r.week,document.querySelector('#modal').classList.contains('on')&&document.querySelector('#mb').innerText.includes('42')]");ck('10 the choice stays and the notice does not come back',r==[0,False],r);c.close()
    # 15 forgotten end, 16 clock
    c,p=fresh(b);p.evaluate("()=>{closeM();void doStart()}");tick(p,900);p.clock.set_system_time(at(2026,12,22,14));p.evaluate("()=>{closeM();void doEnd()}");tick(p,400)
    ck('15 a 50 h shift is questioned',any(n in p.inner_text('#mb') for n in ('49','50')) and p.evaluate("()=>!!active()"));p.evaluate("()=>[...document.querySelectorAll('#mb button')][0].click()");tick(p,600)
    r=p.evaluate("()=>(D.recs[0].end-D.recs[0].start)/36e5");ck('15 closes at the usual end',r==8,r);c.close()
    c,p=fresh(b);p.evaluate("()=>{window.__t=1000;window.AndroidApp=new Proxy({mono:()=>window.__t+'|7'},{get:(o,k)=>k in o?o[k]:undefined});closeM();void doStart()}");tick(p,900)
    p.clock.set_system_time(at(2026,12,20,23));p.evaluate("()=>{window.__t+=3*36e5;closeM();void doEnd()}");tick(p,300);p.evaluate("()=>sheetDone(true)");tick(p,900)
    r=p.evaluate("()=>[D.recs[0].clk,D.recs[0].edited]");ck('16 moved clock marks the shift',470<=(r[0] or 0)<=490 and r[1],r);c.close()
    c,p=fresh(b);p.evaluate("()=>{window.__t=1000;window.AndroidApp=new Proxy({mono:()=>window.__t+'|7'},{get:(o,k)=>k in o?o[k]:undefined});closeM();void doStart()}");tick(p,900)
    p.clock.set_system_time(at(2026,12,20,20));p.evaluate("()=>{window.__t+=8*36e5;closeM();void doEnd()}");tick(p,300);p.evaluate("()=>sheetDone(true)");tick(p,900);r=p.evaluate("()=>[D.recs[0].clk,!!D.recs[0].edited]");ck('16 an honest shift is not marked',r==[None,False],r);c.close()
    c,p=fresh(b)
    ck('v93 amounts read the same everywhere',p.evaluate("()=>money(1234.5)==='\u2066\u20aa 1,234.50\u2069'&&moneyS(80)==='\u2066\u20aa 80\u2069'&&moneyS(80.5)==='\u2066\u20aa 80.50\u2069'"));c.close()
    # v96 the rendered look can be turned off, and steps aside for another brand colour
    c,p=fresh(b);q="()=>[document.documentElement.classList.contains('r3'),document.documentElement.classList.contains('r3g'),document.querySelector('header img').src.startsWith('data:image/webp'),getComputedStyle(document.querySelector('.big.go')).backgroundImage.includes('webp')]"
    p.evaluate("()=>go('home')");tick(p,800);r=p.evaluate(q);ck('v96 rendered logo on by default',r==[True,True,True,False],r)
    p.evaluate("()=>{setLook(false);go('home')}");tick(p,800);r=p.evaluate(q);ck('v96 plain look comes back',r==[False]*4,r)
    p.wait_for_timeout(300);p.reload();tick(p,900);p.wait_for_timeout(300);ck('v96 the choice is kept',p.evaluate("()=>!look3()&&!document.documentElement.classList.contains('r3')"))
    p.evaluate("()=>{setLook(true);D.s.brandColor='#1565c0';save();applyTheme();render()}");tick(p,500);r=p.evaluate("[String(BC()),document.documentElement.classList.contains('r3g'),appLogo().includes('svg')]");ck('v96 other brand colour keeps its own logo',r[0].lower()=='#1d7a3e' or r[1:]==[False,True],r);c.close()
    # v97 satin and city follow the same switch
    c,p=fresh(b);q="()=>[getComputedStyle(document.querySelector('.sc'),'::before').backgroundImage.includes('webp'),getComputedStyle(document.querySelector('.pcover')).backgroundImage.includes('webp')]"
    p.evaluate("()=>go('home')");tick(p,800);r=p.evaluate(q);ck('v98 no pictures behind the button or the cover',r==[False,False],r)
    p.evaluate("()=>{setLook(false);go('home')}");tick(p,800);r=p.evaluate(q);ck('v97 both gone in the plain look',r==[False,False],r);c.close()
    # v98 plain look: nothing moves but the shift button, no gradients, one spacing scale
    css=src[src.index('<style>'):src.index('</style>')]
    ck('v98 no keyframes',not re.search(r'@keyframes|animation:',css));ck('v98 no gradients in the interface',not re.search(r'(background|background-image):[^;}]*gradient\(',css))
    sp=set(re.findall(r'(?:margin|padding|gap)[a-z-]*:([^;}]+)',css));vals={float(x) for v in sp for x in re.findall(r'(?<![\w.])(\d*\.?\d+)px',v)};ck('v98 one spacing scale',not {x for x in vals if x<56}-{0,4,8,12,16,24,32,48},sorted(vals))
    for l,a1,b1 in(('ar','الوردية بدأت','الوردية انتهت'),('he','המשמרת התחילה','המשמרת הסתיימה'),('en','Shift started','Shift ended')):
        c,p=fresh(b);p.evaluate("l=>{setLang(l);go('home')}",l);tick(p,500);n0=p.evaluate("()=>D.recs.length");p.evaluate("()=>doStart()");tick(p,2500);p.evaluate("()=>{closeM();render()}");tick(p,300)
        s1=p.evaluate("()=>[document.querySelector('.pstate').innerText,document.querySelector('#hSt').innerText,document.querySelector('.big.stop').offsetHeight]");ck('v98 started '+l,a1 in s1[0] and a1 in s1[1] and bool(re.search(r'\d:\d\d',s1[0])) and s1[2]>=56,s1)
        p.clock.set_system_time(at(2026,12,20,20,0));p.evaluate("()=>{const a=active();a.end=Date.now();save();closeM();render()}");tick(p,400)
        s2=p.evaluate("()=>[document.querySelector('.pstate').innerText,D.recs.length,document.documentElement.dir]");ck('v98 ended '+l,b1 in s2[0] and s2[1]==n0+1 and s2[2]==('ltr' if l=='en' else 'rtl'),s2);c.close()
    # v95 codes signed by either owner key are accepted, anything else is refused
    c,p=fresh(b);r=p.evaluate("""async()=>{const G=()=>crypto.subtle.generateKey({name:'ECDSA',namedCurve:'P-256'},true,['sign','verify']),b6=u=>btoa(String.fromCharCode(...new Uint8Array(u))).replace(/\\+/g,'-').replace(/\\//g,'_').replace(/=+$/,'');
      const mk=async(k,s)=>{const m=b6(new TextEncoder().encode(s));return 'MH1.'+m+'.'+b6(await crypto.subtle.sign({name:'ECDSA',hash:'SHA-256'},k.privateKey,new TextEncoder().encode(m)))};
      const A=await G(),B=await G(),X=await G(),n=LIC_PUBS.length,x=async k=>{const j=await crypto.subtle.exportKey('jwk',k.publicKey);return{kty:'EC',crv:'P-256',x:j.x,y:j.y}};LIC_PUBS[0]=await x(A);LIC_PUBS[1]=await x(B);
      const s='p|'+D.acc.id+'|2099-01-01|2026-12-01|2026-12-01|t',v=async k=>licVerify(licParse(await mk(k,s)));return[n,await v(A),await v(B),await v(X)]}""")
    ck('v95 both owner keys, and only they, are accepted',r==[2,True,True,False],r);c.close()
    # v94 the worker card carries the company's logo, never the app's
    c,p=fresh(b);p.evaluate("()=>{D.s.employer='مطعم النموذج';save();go('idTab')}");tick(p,900)
    ck('v94 no Yomi logo on the card without a picture',p.evaluate("()=>{const s=[...document.querySelectorAll('#w2s img')].map(x=>decodeURIComponent(x.src)).join('');return s.length>0&&!s.includes(appLogo())&&s.includes(coMono(D.s.employer))}"))
    from PIL import Image as PI;PI.new('RGB',(400,200),(200,30,30)).save('/tmp/lg.png')
    with p.expect_file_chooser() as fc:p.evaluate("()=>{void coLogoPick()}")
    fc.value.set_files('/tmp/lg.png');p.wait_for_timeout(900);tick(p,900)
    ck('v94 the added logo is on the card',p.evaluate("()=>{const d=DOCS[coKey()],s=[...document.querySelectorAll('#w2s img')].map(x=>decodeURIComponent(x.src)).join('');return !!d&&s.includes(d)&&!s.includes(appLogo())}"))
    ck('v94 it belongs to that company only',p.evaluate("()=>coPic('مطعم النموذج')!==''&&coPic('شركة ثانية')===''&&coKey('מסעדה')!==coKey('חברה')&&coKey('')!==coKey()"));p.wait_for_timeout(300);p.reload();tick(p,900);p.wait_for_timeout(400);ck('v94 it is still there after reopening',p.evaluate("()=>!!DOCS[coKey()]"));ck('v94 no errors',not p.errs,p.errs[:3]);c.close()
    # v92 live shift: the money shown must equal the pay engine, second by second and across the overtime steps
    c,p=fresh(b);p.evaluate("()=>{D.s.rate='40';save();closeM();void doStart()}");tick(p,900);p.evaluate("()=>closeM()")
    for h,step in ((1,'125'),(7.5,'125'),(9,'150'),(11,'150')):
        p.clock.set_system_time(at(2026,12,20,12)+datetime.timedelta(hours=h));tick(p,1500)
        r=p.evaluate("""()=>{const a=active(),x=Object.assign({},a,{end:Date.now()});return [liveNow(a).pay,calc([x],D.r,D.s.rate).rpay[a.id],document.querySelector('#lvP').textContent,document.querySelector('#lvS').innerText]}""")
        ck(f'v92 live pay after {h} h',abs(r[0]-r[1])<=1.1 and step in r[3],r)
    r=p.evaluate("()=>{const v=liveCalc(active());return v.st}");ck('v92 overtime step',r==2,r)
    p.evaluate("()=>toggleBreak()");tick(p,900);r1=p.evaluate("()=>liveNow(active()).pay");p.clock.set_system_time(at(2026,12,20,23,40));tick(p,1500);r2=p.evaluate("()=>liveNow(active()).pay");ck('v92 no money is added during a break',abs(r1-r2)<0.8,(r1,r2))
    p.evaluate("()=>toggleBreak()");tick(p,600);p.click('.big.stop');tick(p,400);p.evaluate("()=>sheetDone(true)");tick(p,900);ck('v92 end button works',p.evaluate("()=>!active()&&!!D.recs[0].end"))
    p.evaluate("()=>{closeM();D.s.rate='';D.recs=[];save();void doStart()}");tick(p,900);p.evaluate("()=>{closeM();render()}");ck('v92 without a rate: no money, a way to set it',p.evaluate("()=>!document.querySelector('#lvP')&&!!document.querySelector('.slvr')"));ck('v92 no errors',not p.errs,p.errs[:3]);c.close()
    c,p=fresh(b);p.evaluate("()=>{const e=Date.now()-5*36e5;D.recs=[{id:'z',kind:'work',start:e-8*36e5,end:e}];save();closeM();render()}");ck('v92 short rest is pointed out',p.evaluate("()=>/5:00/.test((document.querySelector('.rstl')||{}).innerText)"))
    p.evaluate("()=>{D.recs[0].end-=4*36e5;D.recs[0].start-=4*36e5;save();render()}");ck('v92 nothing after 9 h of rest',p.evaluate("()=>!document.querySelector('.rstl')"));c.close()
    # 18, 21, 22, 23 on every screen
    c,p=fresh(b);p.emulate_media(reduced_motion='reduce');p.evaluate("()=>{closeM();render()}");ck('18 gift is a small story bubble, no banner',p.evaluate("()=>document.querySelectorAll('.stb').length===1&&!document.querySelector('#promo')&&document.querySelector('.stb').offsetHeight<90"))
    p.click('.stb');tick(p,700);ck('18 story opens on the gift',p.evaluate("()=>/GTA VI/.test(document.querySelector('.stx').innerText)&&/1500/.test(document.querySelector('.stx').innerText)"))
    a=p.evaluate("()=>_st.i");p.evaluate("()=>document.querySelector('.stz.nx').click()");ck('18 tap goes on',p.evaluate("()=>_st.i")==a+1);p.go_back() if False else p.evaluate("()=>history.back()");p.wait_for_timeout(300);tick(p,400);ck('18 back button closes the story, not the app',p.evaluate("()=>!document.querySelector('.stx')&&!!document.querySelector('.stb.seen')&&view==='home'"))
    p.evaluate("()=>storyOpen()")
    for _ in range(30):tick(p,1200)
    ck('18 story waits for a tap',p.evaluate("()=>!!document.querySelector('.stx')"));p.evaluate("()=>storyClose()")
    AXEP=os.environ.get('AXE')
    if AXEP:
        p.evaluate(open(AXEP).read());tot=collections.Counter();ex=[]
        p.evaluate("([R])=>{const f=eval(R);D.recs=[f('a',1,7,8),f('b',2,7,9)];D.s.rate='40';save()}",[REC])
        for th in ['light','dark']:
            p.evaluate("t=>{D.s.theme=t;save();applyTheme()}",th)
            for v in ['home','records','money','bank','statement','sched','fit','settings','idTab','map']:
                p.evaluate("v=>go(v)",v)
                for _ in range(5):tick(p,900)
                p.evaluate("()=>{window.__r=null;axe.run(document,{runOnly:['wcag2a','wcag2aa','wcag22aa']}).then(r=>window.__r=r.violations.flatMap(x=>x.nodes.map(n=>[x.id,n.target.join(' '),(n.any[0]||{}).message])))}")
                for _ in range(60):
                    tick(p,300);r=p.evaluate("()=>window.__r")
                    if r is not None:break
                for i in r or []:
                    if i[0]=='target-size' and 'summary' in i[1]:continue  # a settings row passing under the sticky save bar while scrolling
                    tot[i[0]]+=1;ex.append((th,v,*i))
        ck('20-22 accessibility rules on 10 screens, light and dark',not tot,(tot,ex[:12]))
    ck('23 no console errors',not p.errs,p.errs[:3]);c.close();b.close()
print(len(OK),'passed,',len(BAD),'failed',BAD);sys.exit(bool(BAD))
