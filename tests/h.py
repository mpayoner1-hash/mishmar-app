import json,sys,os,time,datetime,re
from playwright.sync_api import sync_playwright
URL='http://127.0.0.1:8765/index.html';SH=os.environ.get('SHOTS','/tmp/')
TZ=datetime.timezone(datetime.timedelta(hours=2))
def at(y,m,d,h=0,mi=0):return datetime.datetime(y,m,d,h,mi,tzinfo=TZ)
def ctx(b,w=390,h=844,geo='ok',**k):
    c=b.new_context(viewport={'width':w,'height':h},timezone_id='Asia/Jerusalem',locale='he-IL',permissions=['geolocation'] if geo=='ok' else [],geolocation={'latitude':32.0601,'longitude':34.7702} if geo=='ok' else None,**k)
    c.net=[]
    def ext(r):
        u=r.request.url
        if u.startswith('http://127.0.0.1'):return r.continue_()
        c.net.append(u)
        if 'nominatim' in u and 'reverse' in u:return r.fulfill(json={'display_name':'רחוב הדוגמה 1, עיר לדוגמה, ישראל'},headers={'access-control-allow-origin':'*'})
        return r.abort()
    c.route('**/*',ext);return c
def page(c,t=None,url=URL):
    p=c.new_page();p.errs=[]
    p.on('pageerror',lambda e:p.errs.append('PAGEERR '+str(e)[:200]))
    p.on('console',lambda m:p.errs.append(m.type+': '+m.text[:200]) if m.type in('error',) and 'ERR_FAILED' not in m.text else None)
    if t:p.clock.install(time=t)
    p.goto(url);p.wait_for_timeout(100);tick(p,900);return p
def tick(p,ms):
    try:p.clock.run_for(ms)
    except Exception:p.wait_for_timeout(ms)
    p.wait_for_timeout(120)
def go_to(p,t):p.clock.pause_at(t) if False else p.clock.set_system_time(t)
def signup(p,lang='ar',name='عامل تجريبي'):
    p.evaluate("l=>setLang(l)",lang);tick(p,200)
    p.fill('#wN',name)
    p.evaluate("()=>{const a=document.querySelector('#wA');a.checked=true;const i=document.querySelector('#wP');i.value='0501234567'}")
    p.click('#wGo');tick(p,1500)
    p.evaluate("()=>{D.s.tour=2;const x=document.querySelector('#tour');if(x)x.remove();save();render()}");tick(p,300)
def modalOK(p):
    r=p.evaluate("""()=>{const b=[...document.querySelectorAll('#modal.on #mb button')];return b.map(x=>x.textContent.trim())}""")
    return r
