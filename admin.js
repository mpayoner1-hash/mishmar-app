/* ================== ADMIN (separate module) ==================
   Loaded only on demand from the worker app (🔐 أدوات المدير) or as the admin panel (admin.html).
   Everything that needs the employer / admin PIN lives here so it can move to a stand-alone dashboard later. */
window.ADMIN_OK=true;
async function renewCard(){if(!await requireAdmin())return;if(!await ask(t("renewQ"),t("renew")))return;const n=Date.now(),c=D.card||{};D.card={issued:n,expires:n+YEAR,ren:(c.ren||0)+1,approved:!!c.approved};save();render();toast(t("renewed"))}
async function approveCard(on){if(!await requireAdmin())return;if(on&&!await ask(t("approveQ"),t("approve")))return;D.card.approved=!!on;save();render();toast(t("saved"))}
async function signEmployer(){if(!await requireAdmin())return;const d=await sigPad(t("erSig"));if(!d)return;D.sig=D.sig||{};D.sig.e={d,ts:Date.now()};save();render();toast(t("sigSaved"))}
/* ================== TEAM (employer: collect worker statements) ================== */
function teamKey(P){return (P.n||"")+"|"+P.f+"|"+P.t}
function teamPut(P){const k=teamKey(P),i=D.team.findIndex(x=>teamKey(x.P)===k);if(i>=0){D.team[i]={P,at:Date.now()};save();return false}D.team.push({P,at:Date.now()});save();return true}
async function teamFromText(txt){const m=String(txt||"").match(/#s=([A-Za-z0-9_\-]+)/);if(!m)return null;try{return await unpack(m[1])}catch(e){return null}}
async function teamAddLink(){const v=$("#tmL").value;const P=await teamFromText(v);if(!P||!P.x)return toast(t("teamBad"),3000);const n=teamPut(P);toast(n?t("teamAdded"):t("teamDup"));render()}
async function teamAddShared(){const h=location.hash;if(!h.startsWith("#s="))return;const P=await unpack(h.slice(3));const n=teamPut(P);toast(n?t("teamAdded"):t("teamDup"),3000)}
function teamAll(){return D.team.map((x,i)=>{try{return Object.assign(fromPayload(x.P),{_i:i})}catch(e){return null}}).filter(Boolean)}
function vTeam(){const L3=teamAll(),tot=L3.reduce((a,S)=>({d:a.d+S.c.days,h:a.h+S.c.tot,p:a.p+S.c.pay}),{d:0,h:0,p:0});
 $("#main").innerHTML=`<button class="btn sec sm" style="margin-bottom:10px" onclick="go('statement')">${t("backB")}</button>
 <div class="card"><h2>👥 ${t("team")}</h2><div class="hint" style="margin-top:0">${t("teamHint")}</div>
 <div style="display:flex;gap:8px"><input id="tmL" placeholder="${t("teamPaste")}" style="direction:ltr"><button class="btn" style="flex:0 0 auto" onclick="teamAddLink()">${t("teamAdd")}</button></div></div>
 ${L3.length?`<div class="tm-tot"><div><b>${L3.length}</b><span>${t("teamW")}</span></div><div><b class="ltr">${fH(tot.h)}</b><span>${t("totalHours")}</span></div><div><b class="ltr" style="font-size:16px">${tot.p?money(tot.p):"—"}</b><span>${t("totalPay")}</span></div></div>
 ${L3.map(S=>`<div class="tm-row"><div class="m"><b>${esc(S.name)}</b><small class="ltr">${fmtD(S.from)} – ${fmtD(S.to)}</small><small>${S.c.days} ${t("wsDays")} · ${esc(S.employer||"")}</small></div>
  <div class="v ltr">${fH(S.c.tot)}${S.c.hp?`<small>${money(S.c.pay,S.cur)}</small>`:""}</div>
  <button class="btn sec sm" onclick="teamOpen(${S._i})">${t("teamOpen")}</button><button class="btn red sm" onclick="teamDel(${S._i})">✕</button></div>`).join("")}
 <div class="act" style="margin-top:6px"><button class="btn sec" onclick="teamXlsx()">📊 ${t("xlsx")}</button><button class="btn" onclick="teamPDF()">📄 ${t("teamPdf")}</button></div><div class="hint">${t("teamPdfHint")}</div>`:`<div class="card empty">${t("teamEmpty")}</div>`}`}
function teamOpen(i){const S=fromPayload(D.team[i].P);const el=document.createElement("div");el.className="fv";el.style.background="var(--bg)";
 el.innerHTML=`<div class="cl"><button class="btn" data-a="x" style="background:var(--g);color:#fff">${t("close")}</button><button class="btn" data-a="x2" style="background:var(--g);color:#fff">${t("xlsx")}</button></div>${statementHTML(S,true)}`;
 el.querySelector('[data-a="x"]').onclick=()=>el.remove();el.querySelector('[data-a="x2"]').onclick=()=>exportXlsx(S);document.body.appendChild(el)}
async function teamDel(i){if(!await ask(t("teamDel"),t("del"),true))return;D.team.splice(i,1);save();render()}
async function teamPDF(){const L3=teamAll();if(!L3.length)return;toast(t("preparing"));const anyPay=L3.some(S=>S.c.hp);
 const sum=L3.reduce((a,S)=>({d:a.d+S.c.days,s:a.s+(S.c.shiftsN||0),h:a.h+S.c.tot,p:a.p+S.c.pay}),{d:0,s:0,h:0,p:0});
 const LR=x=>"\u2066"+x+"\u2069",cols=[["#",50],[t("fullN"),220],[t("period"),230],[t("shiftsN"),140],[t("hours"),130]].concat(anyPay?[[t("fixTag"),150],[t("totalPay"),180]]:[]);
 const sumPage=await paintTable({title:t("teamPdfT"),employer:L3[0].employer||COMPANY,meta:[[t("teamW"),String(L3.length)],[t("period"),[...new Set(L3.map(S=>LR(fmtD(S.from)+" – "+fmtD(S.to))))].slice(0,2).join(" / ")]],
  hero:[[t("teamW"),String(L3.length)],[t("totalHours"),fH(sum.h)]].concat(anyPay?[[t("totalPay"),money(sum.p,L3[0].cur)]]:[]),cols,boldCol:anyPay?6:4,
  rows:L3.map((S,i)=>[String(i+1),S.name,LR(fmtD(S.from).slice(0,5)+" – "+fmtD(S.to)),String(S.c.shiftsN||0),fH(S.c.tot)].concat(anyPay?[String(S.c.fix?S.c.fix.n:0),S.c.hp?money(S.c.pay,S.cur):"—"]:[])),
  total:["",t("teamTot"),"",String(sum.s),fH(sum.h)].concat(anyPay?["",money(sum.p,L3[0].cur)]:[]),foot:t("teamPdfFoot")});
 const pages=[sumPage];for(const S of L3)pages.push(...await buildPages(S));
 const blob=makePDF(pages),fname=`${t("team")}_${ymd(new Date())}.pdf`;if(await nativeShare(blob,fname,"application/pdf",""))return;dlBlob(blob,fname)}
async function teamXlsx(){const L3=teamAll();if(!L3.length)return;const hd=a=>a.map(v=>({v,s:1}));
 const rows=[hd([t("fullN"),t("period"),t("totalDays"),t("totalHours"),t("regular"),t("otL")+" 1",t("otL")+" 2",t("friH"),t("satH"),t("rate"),t("totalPay")])];let th=0,tp=0,td=0;
 L3.forEach(S=>{const c=S.c;th+=c.tot;tp+=c.pay;td+=c.days;rows.push([S.name,fmtD(S.from)+" – "+fmtD(S.to),c.days,H2(c.tot),H2(c.reg),H2(c.o1),H2(c.o2),H2(c.fri),H2(c.sat),c.rate||"",c.hp?Math.round(c.pay*100)/100:""])});
 rows.push([{v:t("teamTot"),s:2},"",{v:td,s:2},{v:H2(th),s:2},"","","","","","",{v:Math.round(tp*100)/100,s:2}]);
 const sh=[{name:t("team"),rows,widths:[22,24,10,10,10,10,10,10,10,9,12]}];L3.forEach(S=>{const d=stSheets(S)[1];d.name=(S.name||"?").slice(0,24)+" "+S.from.slice(5);sh.push(d)});
 const b=makeXlsx(sh),name=`${t("team")}_${ymd(new Date())}.xlsx`;if(window.AndroidApp){nativeShare(b,name,b.type);return}dlBlob(new File([b],name,{type:b.type}),name)}

function adminSheet(){ensureCard();const cs=cardState();
 modal(`<h2>🔐 ${t("admT")}</h2><div class="hint" style="margin-top:0">${t("admH")}</div>
 <div class="w2seg">${[["c","🛡",t("admCard")],["s","✍️",t("erSig")],["t","👥",t("team")],["p","🔑",t("adminPin")]].map(([k,i,l],j)=>`<button data-s="${k}" class="${j?"":"on"}">${i} ${l}</button>`).join("")}</div>
 <div class="w2pane on" data-p="c"><div style="margin:4px 0 10px"><span class="vchip ${cs.st}">${cs.lbl}${cs.left>=0?" · "+cs.left+" "+t("daysLeft"):""}</span> <span class="vchip ${D.card.approved?"ok":"wr"}">${D.card.approved?"✓ "+t("approvedL"):"! "+t("sampleL")}</span></div>
  <div class="cardacts"><button class="btn ${cs.st==="ok"?"sec":""}" onclick="closeM();renewCard()">${t("renew")}</button>${D.card.approved?`<button class="btn sec" onclick="closeM();approveCard(false)">${t("unapprove")}</button>`:`<button class="btn" onclick="closeM();approveCard(true)">${t("approve")}</button>`}</div></div>
 <div class="w2pane" data-p="s">${sigBlock("e")}<div class="hint">${t("erSigHint")}</div></div>
 <div class="w2pane" data-p="t"><div class="hint" style="margin-top:0">${t("teamHint")}</div><button class="btn w" onclick="closeM();go('team')">👥 ${t("teamBtn")}</button><a class="btn sec w" style="margin-top:8px" href="admin.html">🖥 ${t("admPanel")}</a></div>
 <div class="w2pane" data-p="p"><div class="f"><label>${t("adminPin")}</label><input id="admP" type="password" inputmode="numeric" maxlength="4" value="${esc(D.s.adminPin||"")}"></div><div class="hint">${t("pinHint")}</div><button class="btn w" onclick="const v=$('#admP').value.trim();if(v&&!/^\\d{4}$/.test(v))return toast(t('pinBad'));D.s.adminPin=v;save();closeM();toast(t('saved'))">${t("save")}</button></div>
 <button class="btn sec w" style="margin-top:12px" onclick="adminLeave()">${t("close")}</button>`);
 const mb=$("#mb");mb.querySelectorAll(".w2seg button").forEach(b=>b.onclick=()=>{mb.querySelectorAll(".w2seg button").forEach(x=>x.classList.toggle("on",x===b));mb.querySelectorAll(".w2pane").forEach(x=>x.classList.toggle("on",x.dataset.p===b.dataset.s))})}
function adminLeave(){adminUntil=0;closeM()}
function vAdminHome(){const L3=D.team.length;$("#main").innerHTML=`<div class="card admh"><div class="gic">🖥</div><h2>${t("admPanel")}</h2><p class="muted">${t("admPanelS")}</p>
 <div class="tm-tot"><div><b>${L3}</b><span>${t("teamW")}</span></div></div><button class="btn w" onclick="go('team')">👥 ${t("teamBtn")}</button><button class="btn sec w" style="margin-top:8px" onclick="adminSheet()">🔐 ${t("admT")}</button>
 <a class="btn sec w" style="margin-top:8px" href="index.html">↩ ${t("admBack")}</a></div>`}

/* ================== v71: إدارة البنرات والحملات الإعلانية (owner only) ==================
   The campaigns live in promo/campaigns.json on the app's GitHub Pages site. The app downloads that file,
   so publishing here changes what every user sees without touching the code. Publishing uses the owner's
   GitHub token, kept on this device only. Open once with index.html?admin=1&owner=1 to show this tab. */
const PA_KEY="yPromoDraft",GH_KEY="yGH";
function paDraft(){if(!window._prDraft){try{window._prDraft=JSON.parse(localStorage.getItem(PA_KEY)||"null")}catch(e){}if(!window._prDraft)window._prDraft=JSON.parse(JSON.stringify(promoData()))}return window._prDraft}
function paSave(re){try{localStorage.setItem(PA_KEY,JSON.stringify(window._prDraft))}catch(e){toast("⚠ الصور كبيرة على ذاكرة الجهاز – انشر هلّق",4000)}if(re!==false)vPromoAdm()}
let paSel=0;
function paCamp(){const d=paDraft();if(paSel>=d.campaigns.length)paSel=0;return d.campaigns[paSel]}
function paSt(id){try{return(JSON.parse(localStorage.getItem("yPromoSt")||"{}")[id])||{v:0,c:0,s:0}}catch(e){return{v:0,c:0,s:0}}}
function paGH(){try{return JSON.parse(localStorage.getItem(GH_KEY)||"{}")}catch(e){return{}}}
function vPromoAdm(){const d=paDraft(),c=paCamp(),gh=paGH(),L3=["ar","he","en"],LN={ar:"عربي",he:"עברית",en:"English"};
 const fld=(lab,html)=>`<div class="f"><label>${lab}</label>${html}</div>`;
 const camps=d.campaigns.map((x,i)=>{const s=paSt(x.id);return `<button class="pac ${i===paSel?"on":""}" onclick="paSel=${i};vPromoAdm()"><b>${esc(x.id)}</b><small>${x.on===false?"⏸ موقوفة":"▶ شغّالة"} · ${t("rw_"+x.prize)}</small><small class="ltr">👁 ${s.v} · 👆 ${s.c} · ⭐ ${s.s}</small></button>`}).join("");
 $("#main").innerHTML=`<div class="card"><h2>📣 إدارة البنرات والحملات الإعلانية</h2>
 <div class="hint" style="margin-top:0">التعديلات بتنحفظ كمسودة على هاد الجهاز. لما تكبس «نشر» بتنرفع على موقع التطبيق، وبتوصل للمستخدمين خلال دقائق بدون تعديل كود.</div>
 <div class="pacs">${camps}<button class="pac add" onclick="paNew()">＋ حملة جديدة</button></div></div>
 ${c?`<div class="card"><h2>⚙️ الحملة: ${esc(c.id)} <label class="pasw"><input type="checkbox" ${c.on!==false?"checked":""} onchange="paCamp().on=this.checked;paSave()"><span></span></label></h2>
 ${fld("الجائزة المرتبطة",`<select onchange="paCamp().prize=this.value;paSave()">${RWD.map(r=>`<option value="${r.k}" ${c.prize===r.k?"selected":""}>${r.ic} ${t("rw_"+r.k)} – ${r.p} نقطة</option>`).join("")}</select>`)}
 <div class="row2">${fld("بداية الحملة",`<input type="date" value="${c.from||""}" onchange="paCamp().from=this.value;paSave()">`)}${fld("نهاية الحملة (فاضي = مفتوحة)",`<input type="date" value="${c.to||""}" onchange="paCamp().to=this.value;paSave()">`)}</div>
 ${fld("مين بيشوفها",`<select onchange="paCamp().aud=this.value;paSave()">${[["all","الكل"],["free","غير المشتركين بس"],["sub","المشتركين بس"]].map(([k,l])=>`<option value="${k}" ${(c.aud||"all")===k?"selected":""}>${l}</option>`).join("")}</select>`)}
 <h3 class="pth">✏️ النصوص والأزرار</h3>
 ${L3.map(l=>`<details class="pracc"${l==="ar"?" open":""}><summary><span>🌐</span><b>${LN[l]}</b><i>⌄</i></summary><div class="prbody">
  ${[["chip","الشارة (فوق)"],["title","اسم الجائزة"],["sub","السطر تحت الاسم"],["tag","العنوان التسويقي بالنافذة"]].map(([k,lab])=>fld(lab,`<input dir="${l==="en"?"ltr":"rtl"}" value="${esc(((c.txt||{})[l]||{})[k]||"")}" onchange="paTxt('${l}','${k}',this.value)">`)).join("")}
 </div></details>`).join("")}
 <div class="hint">أزرار البنر والنافذة بتتغيّر لحالها حسب حالة المستخدم (مش مشترك / بيجمع نقاط / وصل / الحملة انتهت)، فما في داعي تكتبها.</div>
 <h3 class="pth">🖼 الصور (${(c.slides||[]).length}) – اسحب لتغيير الترتيب</h3>
 <div id="paSl">${(c.slides||[]).map((s,i)=>`<div class="pasl ${s.on===false?"off":""}" draggable="true" data-i="${i}">
  <span class="pagr">⋮⋮</span><img src="${esc(prImg(s.img))}" alt="">
  <div class="pasf"><label><input type="checkbox" ${s.on!==false?"checked":""} onchange="paSl(${i},'on',this.checked)"> ظاهرة</label>
   <label>⏱ <select onchange="paSl(${i},'dur',+this.value)">${[3,4,5,6,7,8,10].map(n=>`<option ${(+s.dur||5)===n?"selected":""}>${n}</option>`).join("")}</select> ث</label>
   <label>💡 <input type="color" value="${s.glow||"#19b3a4"}" onchange="paSl(${i},'glow',this.value)"></label>${s._new?`<small class="ltr">⬆ جديدة</small>`:""}</div>
  <div class="pabt"><button class="btn sec sm" onclick="paMove(${i},-1)">↑</button><button class="btn sec sm" onclick="paMove(${i},1)">↓</button><button class="btn sec sm" onclick="paRepl(${i})">🔁</button><button class="btn sec sm" onclick="paDel(${i})">🗑</button></div></div>`).join("")}</div>
 <label class="btn sec w" style="margin-top:8px">➕ رفع صور (بتتحوّل لـ WebP 1200×480)<input type="file" accept="image/*" multiple hidden onchange="paAdd(this.files)"></label>
 <div class="hint">النسبة 5:2. الجزء اليمين من الصورة بيتغطّى بالنص، فخلي المشهد المهم على اليسار.</div>
 <h3 class="pth">📊 الإحصائيات</h3><div class="hint" style="margin-top:0">👁 ${paSt(c.id).v} مشاهدة · 👆 ${paSt(c.id).c} ضغطة · ⭐ ${paSt(c.id).s} ضغطة «اشترك» – <b>على هاد الجهاز بس</b> (ما في سيرفر يجمعها من كل الأجهزة). الاشتراكات اللي جت من الحملة بتوصلك برسالة الواتساب مكتوب فيها «📣 حملة: ${esc(c.id)}».</div>
 <div class="act"><button class="btn sec" onclick="paPreview()">👁 معاينة</button><button class="btn sec" onclick="paDelCamp()">🗑 حذف الحملة</button></div></div>`:""}
 ${paClubAdm()}
 <div class="card"><h2>🚀 النشر</h2>
 ${fld("GitHub token (بيضل على هاد الجهاز بس)",`<input type="password" dir="ltr" value="${esc(gh.tok||"")}" placeholder="github_pat_…" onchange="paGHset('tok',this.value)">`)}
 <div class="row2">${fld("المستودع",`<input dir="ltr" value="${esc(gh.repo||"mpayoner1-hash/mishmar-app")}" onchange="paGHset('repo',this.value)">`)}${fld("الفرع",`<input dir="ltr" value="${esc(gh.br||"main")}" onchange="paGHset('br',this.value)">`)}</div>
 <div class="hint">اعمل token من GitHub ← Settings ← Developer settings ← Fine-grained tokens، للمستودع هاد بس، وصلاحية Contents: Read and write.</div>
 <button class="btn w" onclick="paPublish()">🚀 نشر للمستخدمين</button>
 <div class="act"><button class="btn sec" onclick="paLoad()">⬇ جيب النسخة المنشورة</button><button class="btn sec" onclick="paExport()">💾 تنزيل JSON</button></div></div>`;
 paDnD()}
function paTxt(l,k,v){const c=paCamp();c.txt=c.txt||{};c.txt[l]=c.txt[l]||{};c.txt[l][k]=v;paSave(false)}
function paSl(i,k,v){paCamp().slides[i][k]=v;paSave(k!=="glow")}
function paMove(i,dd){const a=paCamp().slides,j=i+dd;if(j<0||j>=a.length)return;[a[i],a[j]]=[a[j],a[i]];paSave()}
async function paDel(i){if(!await ask("تحذف هالصورة من الحملة؟","حذف",true))return;paCamp().slides.splice(i,1);paSave()}
function paDnD(){let from=null;document.querySelectorAll(".pasl").forEach(el=>{el.ondragstart=()=>{from=+el.dataset.i;el.classList.add("drag")};el.ondragend=()=>el.classList.remove("drag");
 el.ondragover=e=>e.preventDefault();el.ondrop=e=>{e.preventDefault();const to=+el.dataset.i;if(from===null||from===to)return;const a=paCamp().slides,[x]=a.splice(from,1);a.splice(to,0,x);from=null;paSave()}})}
function paToWebp(file){return new Promise((res,rej)=>{const u=URL.createObjectURL(file),im=new Image();im.onload=()=>{const W=1200,H=480,cv=document.createElement("canvas");cv.width=W;cv.height=H;const x=cv.getContext("2d");
 const r=Math.max(W/im.width,H/im.height),w=im.width*r,h=im.height*r;x.drawImage(im,(W-w)/2,(H-h)/2,w,h);URL.revokeObjectURL(u);
 const d=cv.toDataURL("image/webp",.8);res(d.startsWith("data:image/webp")?d:cv.toDataURL("image/jpeg",.85))};im.onerror=rej;im.src=u})}
async function paAdd(files){const c=paCamp();for(const f of files){try{const img=await paToWebp(f);c.slides.push({img,dur:5,on:true,glow:"#19b3a4",_new:1})}catch(e){toast("⚠ "+f.name)}}paSave()}
function paRepl(i){const inp=document.createElement("input");inp.type="file";inp.accept="image/*";inp.onchange=async()=>{if(!inp.files[0])return;const s=paCamp().slides[i];s.img=await paToWebp(inp.files[0]);s._new=1;paSave()};inp.click()}
async function paNew(){const id=await askText("اسم الحملة (أحرف إنجليزي، مثلاً iphone18)","");if(!id)return;const k=id.trim().toLowerCase().replace(/[^a-z0-9-]/g,"");if(!k)return;
 const d=paDraft();if(d.campaigns.some(c=>c.id===k))return toast("الاسم موجود");d.campaigns.push({id:k,on:false,prize:"g",from:today0(),to:"",aud:"all",slides:[],txt:{ar:{chip:"هدية المشتركين",title:"",sub:"",tag:""},he:{chip:"מתנת המנויים",title:"",sub:"",tag:""},en:{chip:"Subscribers' gift",title:"",sub:"",tag:""}}});paSel=d.campaigns.length-1;paSave()}
async function paDelCamp(){if(!await ask("تحذف الحملة كلها من المسودة؟","حذف",true))return;paDraft().campaigns.splice(paSel,1);paSel=0;paSave()}
function paPreview(){const d=paDraft();window._prSave=PR;PR=d;_prI=0;const html=promoBlock(d,true);
 modal(`<h2>👁 معاينة</h2>${html||`<div class="hint">ما في بنر ظاهر حسب الإعدادات (الحملة موقوفة، أو التاريخ لسا ما بلّش، أو كل الصور مخفية، أو الجمهور مش مناسب لهالجهاز).</div>`}<div class="hint">اكبس على البنر لتشوف النافذة اللي بتطلع من تحت.</div><button class="btn w" onclick="paPvClose()">إغلاق المعاينة</button>`);setTimeout(prMount,0)}
function paPvClose(){PR=window._prSave||null;prStop();closeM();vPromoAdm()}
function paGHset(k,v){const g=paGH();g[k]=v.trim();localStorage.setItem(GH_KEY,JSON.stringify(g))}
function paClean(d){const st=o=>{if(!o)return o;const x=JSON.parse(JSON.stringify(o));delete x._new;delete x._open;return x};
 return{v:1,updated:today0(),campaigns:d.campaigns.map(c=>Object.assign({},c,{slides:(c.slides||[]).map(s=>{const o=Object.assign({},s);delete o._new;return o})})),
  partners:(d.partners||[]).map(st),grand:st(d.grand||{on:false}),draw:st(d.draw||{on:false})}}
function paExport(){const blob=new Blob([JSON.stringify(paClean(paDraft()),null,1)],{type:"application/json"});const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="campaigns.json";a.click()}
async function paLoad(){if(!await ask("تبدّل المسودة بالنسخة المنشورة؟","جيب"))return;localStorage.removeItem("yPromo");await promoFetch(true);window._prDraft=JSON.parse(JSON.stringify(promoData()));paSave();toast("✓")}
async function paPublish(){const g=paGH(),repo=g.repo||"mpayoner1-hash/mishmar-app",br=g.br||"main";if(!g.tok)return toast("حط الـ token أول",3500);
 const d=paDraft(),api="https://api.github.com/repos/"+repo+"/contents/",H={Authorization:"Bearer "+g.tok,Accept:"application/vnd.github+json"};
 const put=async(path,b64,msg)=>{let sha;try{const r=await fetch(api+path+"?ref="+br,{headers:H});if(r.ok)sha=(await r.json()).sha}catch(e){}
  const r=await fetch(api+path,{method:"PUT",headers:H,body:JSON.stringify({message:msg,content:b64,branch:br,sha})});if(!r.ok)throw new Error(path+" "+r.status);return r};
 try{toast("⏳ عم ينرفع…",20000);let n=0;
  for(const c of d.campaigns)for(const s of c.slides||[])if(s._new&&/^data:/.test(s.img)){const ext=s.img.startsWith("data:image/webp")?"webp":"jpg",name="promo/"+c.id+"-"+Date.now().toString(36)+(n++)+"."+ext;
   await put(name,s.img.split(",")[1],"campaign "+c.id+": new banner");s.img=name;delete s._new}
  const up=async(o,k,tag)=>{if(o&&o._new&&/^data:/.test(o[k]||"")){const ext=o[k].startsWith("data:image/webp")?"webp":"jpg",name="promo/"+tag+"-"+Date.now().toString(36)+(n++)+"."+ext;await put(name,o[k].split(",")[1],tag+": new image");o[k]=name;delete o._new}};
  for(const p of d.partners||[])await up(p,"logo","partner-"+(p.id||"x"));await up(d.grand,"img","grand");await up(d.draw,"img","draw");
  const json=JSON.stringify(paClean(d),null,1);await put("promo/campaigns.json",btoa(unescape(encodeURIComponent(json))),"campaigns: update from admin panel");
  paSave(false);localStorage.setItem("yPromo",JSON.stringify({at:Date.now(),d:paClean(d)}));PR=null;toast("✓ انتشر – بيوصل للمستخدمين خلال دقائق",5000);vPromoAdm()}
 catch(e){toast("⛔ ما زبط النشر: "+e.message+" – تأكد من الـ token والصلاحيات",6000)}}
/* ---------- v81: partners club, grand prize and permitted draw – same file (promo/campaigns.json), same publish button ---------- */
function paSet(path,v,re){const d=paDraft(),k=path.split(".");let o=d;for(let i=0;i<k.length-1;i++){const n=k[i];if(o[n]==null||typeof o[n]!=="object")o[n]=/^\d+$/.test(k[i+1])?[]:{};o=o[n]}o[k[k.length-1]]=v;paSave(re===true)}
function paSqWebp(file,S){S=S||256;return new Promise((res,rej)=>{const u=URL.createObjectURL(file),im=new Image();im.onload=()=>{const cv=document.createElement("canvas");cv.width=cv.height=S;const x=cv.getContext("2d");x.fillStyle="#fff";x.fillRect(0,0,S,S);
 const r=Math.max(S/im.width,S/im.height),w=im.width*r,h=im.height*r;x.drawImage(im,(S-w)/2,(S-h)/2,w,h);URL.revokeObjectURL(u);const d=cv.toDataURL("image/webp",.85);res(d.startsWith("data:image/webp")?d:cv.toDataURL("image/jpeg",.88))};im.onerror=rej;im.src=u})}
async function paImg(path,file,sq){if(!file)return;try{const v=sq?await paSqWebp(file):await paToWebp(file);paSet(path,v);paSet(path.replace(/\.[^.]+$/,"._new"),true,true)}catch(e){toast("⛔ الصورة ما انقرت")}}
function paTri(path,obj,lab,ta){const LN={ar:"عربي",he:"עברית",en:"English"};obj=obj||{};
 return `<div class="f"><label>${lab}</label>${["ar","he","en"].map(l=>{const v=esc(typeof obj==="string"?(l==="ar"?obj:""):(obj[l]||"")),dir=l==="en"?"ltr":"rtl";
  return ta?`<textarea rows="3" dir="${dir}" placeholder="${LN[l]}" onchange="paSet('${path}.${l}',this.value)">${v}</textarea>`:`<input dir="${dir}" placeholder="${LN[l]}" value="${v}" onchange="paSet('${path}.${l}',this.value)">`}).join("")}</div>`}
function paClubAdm(){const d=paDraft(),P=d.partners||(d.partners=[]),G=d.grand||(d.grand={on:false}),W=d.draw||(d.draw={on:false,perMonth:1,perRef:5,free:1});
 const fld=(lab,html)=>`<div class="f"><label>${lab}</label>${html}</div>`,inp=(path,v,type,ph)=>`<input ${type?`type="${type}"`:""} dir="${type==="number"||type==="date"||type==="url"||type==="tel"?"ltr":"auto"}" value="${esc(v==null?"":String(v))}" ${ph?`placeholder="${esc(ph)}"`:""} onchange="paSet('${path}',${type==="number"?"this.value===''?'':+this.value":"this.value"})">`;
 const canDraw=!!(String(W.permit||"").trim()&&W.from&&W.to&&W.id);
 return `<div class="card"><h2>🤝 الشركاء (${P.length})</h2><div class="hint" style="margin-top:0">محلات ومطاعم ومحطات بتعطي أعضاء يومي خصم أو هدية. العامل بيفرجيهم «بطاقة العضو» من التطبيق. حط بس شركاء اتفقت معهم فعلاً.</div>
 ${P.map((p,i)=>`<details class="pracc"${p._open?" open":""}><summary><span>${p.on===false?"⏸":"🏪"}</span><b>${esc(p.name||"شريك جديد")}</b><i>⌄</i></summary><div class="prbody">
  <label class="ckrow"><input type="checkbox" ${p.on!==false?"checked":""} onchange="paSet('partners.${i}.on',this.checked)"> ظاهر بالتطبيق</label>
  <div class="paplg">${p.logo?`<img src="${esc(prImg(p.logo))}" alt="">`:"<span>🖼</span>"}<label class="btn sec sm">رفع شعار<input type="file" accept="image/*" hidden onchange="paImg('partners.${i}.logo',this.files[0],1)"></label></div>
  ${fld("اسم المصلحة",inp(`partners.${i}.name`,p.name))}<div class="row2">${fld("النوع (مطعم، سوبر، وقود…)",inp(`partners.${i}.cat`,p.cat))}${fld("المدينة",inp(`partners.${i}.city`,p.city))}</div>
  ${paTri(`partners.${i}.offer`,p.offer,"العرض (مثلاً: 10% خصم على كل شي)")}${paTri(`partners.${i}.how`,p.how,"كيف بيستفيد (اختياري)")}
  <div class="row2">${fld("هاتف",inp(`partners.${i}.phone`,p.phone,"tel"))}${fld("رابط الموقع/الخريطة",inp(`partners.${i}.map`,p.map,"url","https://maps.google.com/…"))}</div>
  <div class="row2">${fld("لغاية (فاضي = مفتوح)",inp(`partners.${i}.until`,p.until,"date"))}${fld("لمين",`<select onchange="paSet('partners.${i}.aud',this.value)"><option value="all" ${p.aud!=="sub"?"selected":""}>الكل</option><option value="sub" ${p.aud==="sub"?"selected":""}>المشتركين بس</option></select>`)}</div>
  <div class="act"><button class="btn sec sm" onclick="paPMove(${i},-1)">↑</button><button class="btn sec sm" onclick="paPMove(${i},1)">↓</button><button class="btn sec sm" onclick="paPDel(${i})">🗑 حذف</button></div></div></details>`).join("")}
 <button class="btn sec w" onclick="paPAdd()">＋ شريك جديد</button></div>
 <div class="card"><h2>👑 الجائزة الكبرى بالنقاط <label class="pasw"><input type="checkbox" ${G.on?"checked":""} onchange="paSet('grand.on',this.checked,true)"><span></span></label></h2>
 <div class="hint" style="margin-top:0">مضمونة وبدون حظ: أي مشترك بيوصل للنقاط بيطلبها بالواتساب، وبتفحصه بمولّد الأكواد. حط سعر نقاط عالي وكمية محدودة عشان تضل رابح.</div>
 ${paTri("grand.title",G.title,"اسم الجائزة")}${paTri("grand.sub",G.sub,"سطر توضيحي (اختياري)")}
 <div class="row2">${fld("كم نقطة",inp("grand.pts",G.pts,"number","5000"))}${fld("الكمية (فاضي = بدون حد)",inp("grand.qty",G.qty,"number"))}</div>${fld("لغاية (فاضي = مفتوحة)",inp("grand.until",G.until,"date"))}
 <div class="paplg wide">${G.img?`<img src="${esc(prImg(G.img))}" alt="">`:"<span>🖼</span>"}<label class="btn sec sm">صورة الجائزة<input type="file" accept="image/*" hidden onchange="paImg('grand.img',this.files[0])"></label></div></div>
 <div class="card"><h2>🎟 القرعة <label class="pasw"><input type="checkbox" ${W.on&&canDraw?"checked":""} ${canDraw?"":"disabled"} onchange="paSet('draw.on',this.checked,true)"><span></span></label></h2>
 <div class="warn">⚖️ قرعة على جائزة بتحتاج <b>تصريح رسمي لقرعة إعلانية</b> حسب قانون العقوبات، زي ما مكتوب بإعلان am:pm. الزر بيضل مطفي لحد ما تكتب رقم التصريح والتواريخ. خلّي محامي يراجع الشروط قبل التشغيل.</div>
 <div class="row2">${fld("رقم التصريح *",inp("draw.permit",W.permit))}${fld("المشرف (محامي/محاسب)",inp("draw.sup",W.sup))}</div>
 ${fld("معرّف القرعة (إنجليزي، مثلاً car2027) *",inp("draw.id",W.id))}
 ${paTri("draw.title",W.title,"العنوان")}${paTri("draw.prize",W.prize,"الجائزة")}
 <div class="row2">${fld("من *",inp("draw.from",W.from,"date"))}${fld("لغاية *",inp("draw.to",W.to,"date"))}</div>${fld("موعد السحب",inp("draw.at",W.at,"date"))}
 <div class="row2">${fld("فرص لكل شهر اشتراك",inp("draw.perMonth",W.perMonth,"number"))}${fld("فرص لكل صاحب بيشترك",inp("draw.perRef",W.perRef,"number"))}</div>${fld("فرص للتسجيل المجاني",inp("draw.free",W.free,"number"))}
 ${paTri("draw.rules",W.rules,"الشروط (من التقنون اللي راجعه المحامي)",true)}
 <div class="paplg wide">${W.img?`<img src="${esc(prImg(W.img))}" alt="">`:"<span>🖼</span>"}<label class="btn sec sm">صورة القرعة<input type="file" accept="image/*" hidden onchange="paImg('draw.img',this.files[0])"></label></div>
 <div class="hint">السحب نفسه بتعمله بمولّد الأكواد (تبويب 🎟 قرعة): بيحسب فرص كل حساب من الأكواد اللي طلّعتها، بيضيف التسجيلات المجانية، وبيطلّع محضر السحب.</div></div>`}
function paPAdd(){const d=paDraft();(d.partners||(d.partners=[])).push({id:"p"+Date.now().toString(36),on:true,name:"",_open:true});paSave()}
function paPMove(i,dd){const a=paDraft().partners,j=i+dd;if(j<0||j>=a.length)return;[a[i],a[j]]=[a[j],a[i]];paSave()}
async function paPDel(i){if(!await ask("تحذف هالشريك؟","حذف",true))return;paDraft().partners.splice(i,1);paSave()}
