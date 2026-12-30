#!/usr/bin/env python3
"""turns the v97 template into the plain one: flat colours, one font, one spacing scale, one motion"""
import re,json,base64,colorsys,sys
SRC='<path>';OUT='<path>'
t=open(SRC).read()
def r(a,b,n=None):
    global t
    k=t.count(a);assert k>=1 if n is None else k==n,(k,a[:90]);t=t.replace(a,b)
# ---------- colours
def hx(c):return tuple(int(c[i:i+2],16) for i in(0,2,4))
NE=['ffffff','f4f6f5','e3e8e5','c3cbc6','94a59c','6b746e','56605a','3a433e','26332d','1a211d','141c19','0b0b0b','000000']
GR=['e6f3ea','bfe3cb','6fdc9c','1d7a3e','145a2d','123d22','0b2a20']
RE=['fde8ea','f2a5a5','ff8a80','c62828','8e1b1b','3a1a1a']
def lum(c):f=[(v/12.92 if v<=.03928 else ((v+.055)/1.055)**2.4) for v in(x/255 for x in c)];return .2126*f[0]+.7152*f[1]+.0722*f[2]
def near(c,P):l=lum(c)**.45;return min(P,key=lambda p:abs(lum(hx(p))**.45-l))
def snap(h6):
    c=hx(h6);h,l,s=colorsys.rgb_to_hls(*[x/255 for x in c]);h*=360;ch=(max(c)-min(c))/255
    if ch<.07:return near(c,NE)
    if h>=340 or h<=14:return near(c,RE)
    if 85<=h<=185:return near(c,GR)
    if l>.86 or l<.24:return near(c,NE)
    if l>=.58:return '6fdc9c'
    return near(c,['1d7a3e','145a2d']) if ch>.35 else near(c,NE)
def hexes(s):
    def f(m):
        h=m[1]
        if len(h) in(3,4):h=''.join(x*2 for x in h)
        a=h[6:] if len(h)==8 else '';o='#'+snap(h[:6].lower())+a
        if not a and o[1]==o[2] and o[3]==o[4] and o[5]==o[6]:o='#'+o[1]+o[3]+o[5]
        return o
    s=re.sub(r'#([0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{4}|[0-9a-fA-F]{3})\b(?![\w-])',f,s)
    def g(m):
        n=[int(float(x)) for x in m[1].split(',')[:3]];k=snap('%02x%02x%02x'%tuple(n));a=m[1].split(',')[3:];q=hx(k);return 'rgba(%d,%d,%d,%s)'%(*q,(a or['1'])[0].strip())
    return re.sub(r'rgba?\(([\d., ]+)\)',g,s)
# ---------- gradients -> the colour that carries the surface
def split(s,sep=','):
    o=[];d=0;b=''
    for c in s:
        if c=='(':d+=1
        if c==')':d-=1
        if c==sep and d==0:o.append(b.strip());b=''
        else:b+=c
    return o+[b.strip()]
COL=re.compile(r'^(#[0-9a-fA-F]{3,8}|rgba?\(.*\)|color-mix\(.*\)|var\(.*\)|white|black)$')
def clear(c):
    if re.match(r'^#(0000|fff0|[0-9a-f]{6}00)$',c,re.I):return True
    m=re.match(r'^rgba\((.*)\)$',c);return bool(m and float(m[1].split(',')[-1])<.5) or bool(re.match(r'^#[0-9a-f]{6}([0-7][0-9a-f])$',c,re.I)) or bool(re.match(r'^#[0-9a-f]{3}[0-7]$',c,re.I)) or ('transparent' in c)
def flat(g):   # g: whole gradient(...) text
    st=split(g[g.index('(')+1:-1]);cs=[]
    for s in st:
        w=split(s,' ')
        if w and COL.match(w[0]):cs.append(w[0])
        elif w[0]=='transparent':cs.append('#0000')
    ok=[c for c in cs if not clear(c)]
    return ok[0] if ok else None
GRD=re.compile(r'(?:repeating-)?(?:linear|radial|conic)-gradient\(')
def ungrad(v):
    L=split(v);out=[]
    for l in L:
        m=GRD.search(l)
        if not m:out.append(l);continue
        d=0
        for i in range(m.end()-1,len(l)):
            d+=l[i]=='(';d-=l[i]==')'
            if d==0:break
        out.append(flat(l[m.start():i+1]))
    keep=[x for x in out if x]
    if not keep:return 'none'
    img=[x for x in keep if 'url(' in x];
    if img:return ','.join(img)
    return keep[-1]
# ---------- sizes
SC=[4,8,12,16,24,32,48]
def sp(m):
    v=float(m[1])
    if v==0:return '0'
    if v>=56:return m[0]
    k={10:8,9:8,14:12,13:12,20:16,18:16,28:24,22:24,26:24,40:48}.get(v)
    return '%dpx'%(k or min(SC,key=lambda s:(abs(s-v),s)))
def fs(v):
    v=float(v)
    if v<9:return v
    return 12 if v<13 else 14 if v<15 else 16 if v<18 else 20 if v<22 else 24 if v<28 else 32 if v<38 else 48
CARDCSS=re.compile(r'^NEVER')      # wallpapers the user picks
def decls(b,sel=''):
    o=[]
    for d in split(b,';'):
        if not d:continue
        if ':' not in d:o.append(d);continue
        p,v=d.split(':',1);p=p.strip();v=v.strip();q=p.lower()
        if re.match(r'(-webkit-)?(animation|transition)',q) or q in('text-shadow','letter-spacing','text-transform','will-change') or 'backdrop-filter' in q:continue
        if 'mask' in q:o.append(d);continue
        if q=='font-style' and 'italic' in v:continue
        if q=='filter' and 'drop-shadow' in v:continue
        if q=='box-shadow':
            k=[x for x in split(v.replace('!important','')) if re.match(r'^(inset )?0 0 0 [\d.]+px',x) or x in('none',)]
            if v.startswith('var(--sh)'):k=['var(--sh)']
            v=','.join(k) or 'none'
        if 'gradient(' in v and not CARDCSS.match(sel):
            if q in('background','background-image') or q.startswith('--'):
                im=v.endswith('!important');v=ungrad(v.replace('!important','').strip())
                if q=='background-image' and v!='none' and 'url(' not in v:p='background'
                if im:v+='!important'
            else:continue
        if re.match(r'(margin|padding|gap|row-gap|column-gap)',q):v=re.sub(r'(?<![\w.])(\d*\.?\d+)px',sp,v)
        if q=='font-size':v=re.sub(r'(?<![\w.])(\d*\.?\d+)px',lambda m:'%gpx'%fs(m[1]),v) if 'clamp' not in v and 'max(' not in v else v
        if q=='font':v=re.sub(r'(\d*\.?\d+)px',lambda m:'%gpx'%fs(m[1]),v)
        if q in('font-family','font') and 'monospace' in v:
            v='inherit' if q=='font-family' else re.sub(r'(ui-)?monospace.*$','inherit',v)
        if not CARDCSS.match(sel):v=hexes(v)
        o.append(p+':'+v)
    return ';'.join(o)
def css(s):
    s=re.sub(r'/\*.*?\*/','',s,flags=re.S);out=[];i=0
    while i<len(s):
        j=s.find('{',i)
        if j<0:break
        sel=s[i:j].strip();d=0
        for k in range(j,len(s)):
            d+=s[k]=='{';d-=s[k]=='}'
            if d==0:break
        body=s[j+1:k];i=k+1
        if sel.startswith('@keyframes') or 'prefers-reduced-motion' in sel or sel.startswith('#intro'):continue
        if sel.startswith('@media') or sel.startswith('@supports'):x=css(body);out.append(sel+'{'+x.replace('\n','')+'}') if x else None;continue
        x=decls(body,sel)
        if x:out.append(sel+'{'+x+'}')
    return '\n'.join(out)
a=t.index('<style>')+7;z=t.index('</style>',a);base=css(t[a:z])
# drawn-in icons are simply there
base=re.sub(r'stroke-dasharray:1;stroke-dashoffset:1;?|(?<=\{)stroke-dashoffset:1;?','',base)
FT='/tmp/rb/package/files/rubik-%s-wght-normal.woff2';RNG={'arabic':'U+0600-06FF,U+0750-077F,U+0870-088E,U+0890-0891,U+0897-08E1,U+08E3-08FF,U+200C-200E,U+2010-2011,U+204F,U+2E41,U+FB50-FDFF,U+FE70-FE74,U+FE76-FEFC','hebrew':'U+0307-0308,U+0590-05FF,U+200C-2010,U+20AA,U+25CC,U+FB1D-FB4F','latin':'U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215'}
face=''.join("@font-face{font-family:Rubik;font-weight:300 900;font-display:block;src:url(data:font/woff2;base64,%s) format('woff2');unicode-range:%s}\n"%(base64.b64encode(open(FT%k,'rb').read()).decode(),u) for k,u in RNG.items())
extra=open('extra.css').read()
z2=t.index('</style>',t.index('<style id="r3css">'))+8
head,mid,tail=t[:a-7],None,t[z2:]
t=head+'<style>\n/* Rubik – SIL Open Font License 1.1, The Rubik Project Authors */\n'+face+base+'\n'+extra+'</style>'+tail
# ---------- inline styles inside the templates
b0=t.index('</head>');H,B=t[:b0],t[b0:]
def ist(m):
    s=m[1]
    if '${' in s:                       # protect the live parts
        P=[];
        def hold(q):P.append(q[0]);return 'QZ%dZQ'%(len(P)-1)
        s=re.sub(r'\$\{(?:[^{}]|\{[^{}]*\})*\}',hold,s)
        if '${' in s:return m[0]
        s=decls(s)
        for i,x in enumerate(P):s=s.replace('QZ%dZQ'%i,x)
        if any(('QZ' in s,)):return m[0]
        if sum(x in s for x in P)!=len(P):return m[0]
        return 'style="'+s+'"'
    return 'style="'+decls(s)+'"'
B=re.sub(r'style="([^"]*)"',ist,B);t=H+B
exec(open('hand.py').read())
R3=json.loads(re.search(r'const R3=(\{.*?\});',open(OUT).read())[1]) if 0 else None
sys.path.insert(0,'<path>3d')
A=json.load(open('r3.json'));t=t.replace('{/*R3*/}',json.dumps(A));open(OUT,'w').write(t);print('written',len(t)//1024,'KB')
