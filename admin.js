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
