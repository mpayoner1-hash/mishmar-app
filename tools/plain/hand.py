# ---- pieces changed by hand
i=t.index('<div id="intro"');j=t.index('</script>',i)+9;t=t[:i]+t[j:]                     # the opening film is gone
i=t.index('function confetti(){');j=t.index('/* ---------- year wrapped',i);t=t[:i]+'function confetti(){}\n\n'+t[j:]
r('for(const k of["go","stop","tile","cover","live","silk","silkL"])','for(const k of["live"])',1)
r('if(fly.animate)fly.animate(','if(0)fly.animate(',1);r('if(fly.animate&&document.body.contains(src))','if(0)',1)
r('behavior:"smooth"','behavior:"auto"')
r('b.textContent=(c?c+" ":"")+x.toLocaleString("en-US");if(p<1&&el.isConnected)requestAnimationFrame(st)','b.textContent=(c?c+" ":"")+v.toLocaleString("en-US")',1)
r('b.style.transition="width 5s linear";b.style.width="100%"','b.style.width="100%"',1);r('clearTimeout(tm);tm=setTimeout(()=>show(i+1),5000);vib(8)','vib(8)',1)   # pages turn by tap
r('if(!X.hold&&!document.hidden){X.p+=','if(0){X.p+=',1);r('scaleX(${k<X.i?1:0})','scaleX(${k<=X.i?1:0})',1)
r('speed:1.4,essential:true','duration:0')
r('.plive">● ${t("onShift")}</span>`:""}</div>','X') if 0 else None
r(' ${a?`<span class="plive">● ${t("onShift")}</span>`:""}</div>','</div><div class="pstate">${shState(a)}</div>',1)
r('st.textContent="● "+t("onShift")','st.innerHTML=t("shOn").replace("{x}",`<bdi class="ltr">${fT(a.start)}</bdi>`)',1)
r('function profHead(){','''function shState(a){if(a)return t("shOn").replace("{x}",`<bdi class="ltr">${fT(a.start)}</bdi>`);
 const k=ymd(new Date()),l=D.recs.filter(r=>r.end&&kindOf(r)==="work"&&ymd(new Date(r.end))===k).sort((x,y)=>y.end-x.end)[0];
 return l?t("shOff").replace("{a}",`<bdi class="ltr">${fT(l.start)}</bdi>`).replace("{b}",`<bdi class="ltr">${fT(l.end)}</bdi>`):t("shNone")}
function profHead(){''',1)
r('const GW={','''Object.assign(T.ar,{shOn:"الوردية بدأت {x}",shOff:"الوردية انتهت {b} (بدأت {a})",shNone:"ما بدأت وردية اليوم"});
Object.assign(T.he,{shOn:"המשמרת התחילה ב־{x}",shOff:"המשמרת הסתיימה ב־{b} (התחילה ב־{a})",shNone:"לא התחלת משמרת היום"});
Object.assign(T.en,{shOn:"Shift started {x}",shOff:"Shift ended {b} (started {a})",shNone:"No shift started today"});
const GW={''',1)
r('ar:["كل ساعة محسوبة","⏱','ar:["سجّل ساعات عملك بضغطة، واستلم كشفك الشهري PDF","⏱',1)
r('he:["כל שעה נספרת","⏱','he:["רשמו את שעות העבודה בלחיצה, וקבלו דוח חודשי ב־PDF","⏱',1)
r('en:["Every hour counts","⏱','en:["Log your work hours with one tap and get your monthly PDF statement","⏱',1)
r('<div class="g-tag">${w[0]}</div>','<h1 class="g-tag">${w[0]}</h1>',1)
r('<div class="g-pts"><span>${w[1]}</span><span>${w[2]}</span><span>${w[3]}</span></div>','<ul class="g-pts"><li>${w[1]}</li><li>${w[2]}</li><li>${w[3]}</li></ul>',1)
r('"lk3": "شكل واقعي فخم", "lk3H": "شعار وأزرار من زجاج وذهب. طفّيه إذا بدك الشكل العادي."','"lk3": "شعار واقعي", "lk3H": "الساعة الرملية من زجاج وذهب. طفّيه إذا بدك الشعار المرسوم."',1)
r('"lk3": "מראה מציאותי יוקרתי", "lk3H": "לוגו וכפתורים מזכוכית וזהב. אפשר לכבות ולחזור למראה הרגיל."','"lk3": "לוגו מציאותי", "lk3H": "שעון חול מזכוכית וזהב. אפשר לכבות ולחזור ללוגו המצויר."',1)
r('"lk3": "Rich realistic look", "lk3H": "Logo and buttons in glass and gold. Turn it off for the plain look."','"lk3": "Realistic logo", "lk3H": "The hourglass in glass and gold. Turn it off for the drawn logo."',1)
r('APP_VER="97"','APP_VER="98"',1)
