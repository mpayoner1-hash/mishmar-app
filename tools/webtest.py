"""Smoke test for the door ID check: the bundled OCR and face engines must load with the internet blocked."""
import asyncio, sys, http.server, threading, functools, json
from playwright.async_api import async_playwright

ROOT = sys.argv[1] if len(sys.argv) > 1 else "www"
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8765), functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()

JS = r"""async()=>{const I=window.__idc,out={};const y=new Date().getFullYear();
 const m=I.makeMrz(I.yy(y-24)+'0312',I.yy(y+6)+'0101','039337423','SAMI','HADDAD');
 const c=document.createElement('canvas');c.width=1400;c.height=330;const x=c.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,1400,330);x.fillStyle='#111';x.font='50px monospace';
 m.forEach((l,k)=>{for(let i=0;i<30;i++)x.fillText(l[i],40+i*44,90+k*95)});
 try{const w=await I.getWorker();const r=await w.recognize(c);out.text=r.data.text;const ls=I.linesFromText(r.data.text||'');const p=ls&&I.parseMrz(ls);out.mrzOk=!!(p&&p.allOk);out.ocrEngine=I.VEND&&I.VEND.used}catch(e){out.ocrErr=String(e)}
 try{const fa=await I.faceApi();out.face=!!(fa&&fa.nets.faceRecognitionNet.isLoaded)}catch(e){out.faceErr=String(e)}
 try{out.print=I.printVerdict(I.printCheck(c,m))}catch(e){out.printErr=String(e)}
 return out}"""

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await (await b.new_context()).new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.route("**/*", lambda r: r.abort() if "127.0.0.1" not in r.request.url else r.continue_())
        await pg.goto("http://127.0.0.1:8765/id-check.html")
        res = await pg.evaluate(JS)
        print(json.dumps(res, ensure_ascii=False, indent=1)); print("errors:", errs)
        await b.close()
        vend = json.load(open(ROOT + "/vendor/vendor.json"))
        ok = (not vend["tess"] or (res.get("ocrEngine") == "local" and res.get("mrzOk"))) and (not vend["face"] or res.get("face"))
        print("vendor:", vend, "=> PASS" if ok else "=> FAIL")
        sys.exit(0 if ok else 1)

asyncio.run(main())
