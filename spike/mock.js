
/* ---------- sample data (invented for this mockup) ---------- */
const COL={Apple:['#d7d9de','#3c4252'],Samsung:['#3b4a6b','#a9b8d8'],Google:['#bfd4c8','#2f4a3c'],Fairphone:['#7a8f7f','#e7efe9'],Xiaomi:['#e6dfd2','#5a4b36'],OnePlus:['#d9453a','#ffd9d4'],Nothing:['#f1f1f1','#2a2a2a'],Sony:['#2b2b33','#9aa0b4'],Motorola:['#4b6fb0','#d8e3f7'],Oppo:['#d9c7a3','#4a3d25']};
const P=[
 [1,'Apple','iPhone 17 Pro',2025,7,158,152,138,9.1,'A19 Pro','6.3" LTPO OLED, 120 Hz','4400 mAh','199 g','12 GB'],
 [2,'Samsung','Galaxy S26 Ultra',2026,4,154,155,141,8.8,'Snapdragon 8 Elite Gen 5','6.9" Dynamic AMOLED, 120 Hz','5200 mAh','218 g','12 GB'],
 [3,'Google','Pixel 10 Pro',2025,6,150,146,139,8.6,'Tensor G5','6.3" LTPO OLED, 120 Hz','4870 mAh','207 g','16 GB'],
 [4,'Fairphone','Fairphone 6',2025,10,null,null,null,7.9,'Snapdragon 7s Gen 3','6.31" LTPO OLED, 120 Hz','4415 mAh','212 g','8 GB'],
 [5,'Xiaomi','15 Ultra',2025,null,152,null,134,8.2,'Snapdragon 8 Elite','6.73" LTPO AMOLED, 120 Hz','5410 mAh','226 g','16 GB'],
 [6,'OnePlus','13',2025,null,null,148,null,null,'Snapdragon 8 Elite','6.82" LTPO AMOLED, 120 Hz','6000 mAh','210 g','12 GB'],
 [7,'Nothing','Phone (3)',2025,7,null,null,null,null,'Snapdragon 8s Gen 4','6.67" LTPO AMOLED, 120 Hz','5150 mAh','218 g','12 GB'],
 [8,'Apple','iPhone 17',2025,7,146,141,130,null,'A19','6.3" OLED, 120 Hz','3692 mAh','177 g','8 GB'],
 [9,'Samsung','Galaxy S25',2025,5,141,143,132,null,'Snapdragon 8 Elite','6.2" Dynamic AMOLED, 120 Hz','4000 mAh','162 g','12 GB'],
 [10,'Google','Pixel 9a',2025,8,null,134,null,null,'Tensor G4','6.3" pOLED, 120 Hz','5100 mAh','186 g','8 GB'],
 [11,'Sony','Xperia 1 VII',2025,null,null,null,null,null,'Snapdragon 8 Elite','6.5" OLED, 120 Hz','5000 mAh','197 g','12 GB'],
 [12,'Motorola','Edge 60 Pro',2025,null,null,138,null,null,'Dimensity 8350','6.7" pOLED, 120 Hz','6000 mAh','186 g','12 GB'],
 [13,'Oppo','Find X8 Pro',2024,null,148,145,null,null,'Dimensity 9400','6.78" LTPO AMOLED, 120 Hz','5910 mAh','215 g','16 GB'],
 [14,'Apple','iPhone 16 Pro',2024,4,149,148,134,null,'A18 Pro','6.3" LTPO OLED, 120 Hz','3582 mAh','199 g','8 GB'],
 [15,'Samsung','Galaxy S24',2024,null,144,146,null,null,'Exynos 2400','6.2" Dynamic AMOLED, 120 Hz','4000 mAh','167 g','8 GB'],
 [16,'Google','Pixel 8',2023,6,147,143,null,null,'Tensor G3','6.2" OLED, 120 Hz','4575 mAh','187 g','8 GB'],
 [17,'Apple','iPhone 15',2023,7,145,135,null,null,'A16 Bionic','6.1" OLED, 60 Hz','3349 mAh','171 g','6 GB'],
 [18,'Fairphone','Fairphone 5',2023,10,113,null,null,null,'QCM6490','6.46" OLED, 90 Hz','4200 mAh','212 g','8 GB'],
 [19,'Samsung','Galaxy A56',2025,null,null,null,null,null,'Exynos 1580','6.7" Super AMOLED, 120 Hz','5000 mAh','198 g','8 GB'],
 [20,'Xiaomi','Redmi Note 14 Pro',2024,null,null,null,null,null,'Helio G100 Ultra','6.67" AMOLED, 120 Hz','5500 mAh','190 g','8 GB'],
 [21,'OnePlus','12',2024,null,null,152,null,null,'Snapdragon 8 Gen 3','6.82" LTPO AMOLED, 120 Hz','5400 mAh','220 g','12 GB'],
 [22,'Google','Pixel 9 Pro XL',2024,6,152,150,null,null,'Tensor G4','6.8" LTPO OLED, 120 Hz','5060 mAh','221 g','16 GB'],
 [23,'Nothing','Phone (2a)',2024,null,null,null,null,null,'Dimensity 7200 Pro','6.7" AMOLED, 120 Hz','5000 mAh','190 g','8 GB'],
 [24,'Motorola','Razr 60 Ultra',2025,null,null,null,null,null,'Snapdragon 8 Elite','7.0" foldable LTPO, 165 Hz','4700 mAh','199 g','16 GB'],
].map(r=>({id:r[0],brand:r[1],name:r[2],year:r[3],repair:r[4],cam:r[5],disp:r[6],selfie:r[7],mine:r[8],chip:r[9],screen:r[10],bat:r[11],wt:r[12],ram:r[13]}));
const byId=id=>P.find(p=>p.id==id);
const BRANDS=[...new Set(P.map(p=>p.brand))].sort();
let REVIEWS={1:[{u:'mila_k',c:'#e0457b',s:[5,4,5,5,4],t:'Camera is the best I have used and the battery gets me through two days of normal use. Wish the case was cheaper.',likes:12,replies:[{u:'dev_ivan',t:'Agree on the camera. Battery drops fast on 5G for me.'}],imgs:2},{u:'tanya',c:'#2556ff',s:[4,3,5,5,3],t:'Great screen, solid performance. Repairability is poor for the price, but that is the whole brand.',likes:4,replies:[],imgs:0}]};
const POSTS=[{tag:'Update',h:'We now track 400+ phones from 2019 on',p:'Specs, repairability and camera scores are merged and refreshed every day. Browse the full list in the catalog.',f:1},{tag:'Guide',h:'How we read repairability scores',p:'What the iFixit 1 to 10 scale means and why some phones have no score.'},{tag:'Site',h:'Donations are open',p:'Spectrum has no ads. If it saves you time, you can support it with a Revolut QR.'}];
let USERS=[{id:1,n:'mila_k',e:'mila@example.com',r:2,st:'ok',w:0,sw:0,lk:0,rp:0,rr:{}},{id:2,n:'dev_ivan',e:'ivan@example.com',r:1,st:'ok',w:1,sw:1,lk:1,rp:1,rr:{Link:1}},{id:3,n:'spam_bot_77',e:'x77@example.net',r:9,st:'fl',w:2,sw:0,lk:3,rp:3,rr:{Spam:2,Link:1},note:'auto: 3 x reports'},{id:4,n:'tanya',e:'tanya@example.com',r:1,st:'ok',w:0,sw:0,lk:0,rp:0,rr:{}},{id:5,n:'you_example',e:'you@example.com',r:1,st:'ok',w:0,sw:0,lk:0,rp:0,rr:{}},{id:6,n:'noisy_nick',e:'nick@example.org',r:3,st:'ok',w:0,sw:2,lk:0,rp:0,rr:{}},{id:7,n:'old_banned',e:'gone@example.org',r:4,st:'bn',w:3,sw:3,lk:2,rp:5,rr:{Spam:5}}];
const LIM={sw:3,lk:2,rp:3},LBL={sw:'swearing',lk:'links',rp:'reports'};
function strike(u,k){u[k]++;if(u[k]>=LIM[k]&&u.st==='ok'){u.st='fl';u.note='auto: '+u[k]+' x '+LBL[k];LOG.unshift('System flagged '+u.n+' ('+u.note+')')}}
let LOG=['Admin banned nobody yet. Actions you take here appear in this log.'];

/* ---------- i18n ---------- */
const I={en:{home:'Home',catalog:'Phones',compare:'Compare',sources:'Sources',donate:'Donate',admin:'Admin',signin:'Sign in',signup:'Create account',out:'Sign out',
 h:'Every phone. One place.',hp:'Specs, repairability and camera and display scores from public sources, merged and updated every day. No ads.',browse:'Browse phones',latest:'Latest phones',news:'From the team',all:'See all',
 search:'Search phones',sph:'Search phones, pages and people',sall:'See all results in the catalog',pg:'Pages',ph:'Phones',sug:'Suggestions',allb:'All brands',newest:'Newest',repair:'Repairability',camera:'Camera',name:'Name',loading:'Loading more',cmp:'Compare',clear:'Clear',
 specs:'Specs',reviews:'Reviews',srcs:'Sources',write:'Write a review',fav:'Save',faved:'Saved',v360:'View 360°',rep:'Repairability',cam:'Camera',dsp:'Display',self:'Selfie',mine:'Our score'},
 bg:{home:'Начало',catalog:'Телефони',compare:'Сравнение',sources:'Източници',donate:'Дарения',admin:'Админ',signin:'Вход',signup:'Регистрация',out:'Изход',
 h:'Всеки телефон. На едно място.',hp:'Спецификации, ремонтопригодност и оценки за камера и дисплей от публични източници, обновявани всеки ден. Без реклами.',browse:'Разгледай телефоните',latest:'Най-нови телефони',news:'От екипа',all:'Виж всички',
 search:'Търси телефон',sph:'Търси телефони, страници и хора',sall:'Виж всички резултати в каталога',pg:'Страници',ph:'Телефони',sug:'Предложения',allb:'Всички марки',newest:'Най-нови',repair:'Ремонтопригодност',camera:'Камера',name:'Име',loading:'Зареждане',cmp:'Сравни',clear:'Изчисти',
 specs:'Спецификации',reviews:'Ревюта',srcs:'Източници',write:'Напиши ревю',fav:'Запази',faved:'Запазен',v360:'360° изглед',rep:'Ремонтопригодност',cam:'Камера',dsp:'Дисплей',self:'Селфи камера',mine:'Нашата оценка'}};
const S={route:'home',lang:'en',role:'visitor',favs:new Set([1]),cmp:[],q:'',brand:'',sort:'newest',shown:8,tab:'specs',admTab:'users',af:'attention',aq:'',liked:new Set()};
const t=k=>I[S.lang][k]||k;
const $=s=>document.querySelector(s);
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

/* ---------- pieces ---------- */
function phoneSvg(p,w=100){const [a,b]=COL[p.brand]||['#ccc','#333'];
 return `<svg viewBox="0 0 100 200" aria-hidden="true"><defs><linearGradient id="g${p.id}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient></defs>
 <rect x="8" y="4" width="84" height="192" rx="16" fill="url(#g${p.id})"/><rect x="12" y="8" width="76" height="184" rx="13" fill="none" stroke="rgba(0,0,0,.18)"/>
 <rect x="18" y="14" width="30" height="30" rx="9" fill="rgba(0,0,0,.28)"/><circle cx="27" cy="23" r="5" fill="#0b0d12"/><circle cx="39" cy="23" r="5" fill="#0b0d12"/><circle cx="33" cy="35" r="5" fill="#0b0d12"/></svg>`}
function pills(p){let o='';if(p.repair!=null)o+=`<span class="pill" title="Repairability, iFixit">Repair ${p.repair}/10</span>`;if(p.cam)o+=`<span class="pill" title="DXOMARK camera">Camera ${p.cam}</span>`;return o?`<div class="pills">${o}</div>`:''}
function card(p,i=0){const on=S.cmp.includes(p.id);
 return `<a class="card pc" href="#phone-${p.id}" style="animation-delay:${(i%8)*40}ms"><div class="shot">${phoneSvg(p)}</div><div class="meta">${p.brand} · ${p.year}</div><div class="nm">${esc(p.name)}</div>${pills(p)}
 <button class="cmp ${on?'on':''}" data-a="cmp" data-id="${p.id}" aria-label="Compare ${esc(p.name)}" title="${t('cmp')}">${on?'✓':'+'}</button></a>`}
function stars(n){return '★'.repeat(n)+'☆'.repeat(5-n)}
function md(s){return esc(s).replace(/^# (.*)$/gm,'<h1>$1</h1>').replace(/^## (.*)$/gm,'<h2>$1</h2>').replace(/\*\*(.+?)\*\*/g,'<b>$1</b>').replace(/\*(.+?)\*/g,'<i>$1</i>').replace(/\n\n/g,'<br><br>')}
function toast(m,k='ok'){const e=document.createElement('div');e.className='msg '+k;e.style.cssText='position:fixed;top:72px;left:50%;transform:translateX(-50%);z-index:100;box-shadow:var(--shadow);background:var(--surface)';e.textContent=m;document.body.appendChild(e);setTimeout(()=>e.remove(),2400)}

/* ---------- views ---------- */
function vHome(){const latest=[...P].sort((a,b)=>b.year-a.year).slice(0,4),best=P.filter(p=>p.repair).sort((a,b)=>b.repair-a.repair).slice(0,4);
 return `<div class="view"><section class="hero"><div class="eyebrow">Phone data, merged</div><h1 style="margin-top:10px">${t('h')}</h1><p>${t('hp')}</p>
 <div class="row"><a class="btn" href="#catalog" style="text-decoration:none">${t('browse')}</a><a class="btn ghost" href="#sources" style="text-decoration:none">${t('srcs')}</a></div></section>
 <section class="sec"><div class="head"><h2>${t('news')}</h2>${S.role==='admin'?'<button class="link" data-a="goadmin">Write a post</button>':''}</div>
 <div class="posts">${POSTS.map(x=>`<article class="card post ${x.f?'feature':''}"><span class="tag">${x.tag}</span><h3>${esc(x.h)}</h3><p>${esc(x.p)}</p></article>`).join('')}</div></section>
 <section class="sec"><div class="head"><h2>${t('latest')}</h2><a class="link" href="#catalog">${t('all')}</a></div><div class="grid">${latest.map(card).join('')}</div></section>
 <section class="sec"><div class="head"><h2>Most repairable</h2><a class="link" href="#catalog">${t('all')}</a></div><div class="grid">${best.map(card).join('')}</div></section></div>`}

function list(){let r=P.filter(p=>(!S.brand||p.brand===S.brand)&&(p.brand+' '+p.name).toLowerCase().includes(S.q.toLowerCase()));
 const k={newest:(a,b)=>b.year-a.year||b.id-a.id,name:(a,b)=>(a.brand+a.name).localeCompare(b.brand+b.name),repair:(a,b)=>(b.repair??-1)-(a.repair??-1),camera:(a,b)=>(b.cam??-1)-(a.cam??-1)}[S.sort];return r.sort(k)}
function gridHtml(){const r=list(),sh=r.slice(0,S.shown);
 return sh.map(card).join('')+(r.length>sh.length?`<div class="sentinel" id="sent">${t('loading')}…</div><div class="skel"></div><div class="skel hide-m"></div><div class="skel hide-m"></div>`:(r.length?'':'<p class="sentinel">No phones match.</p>'))}
function vCatalog(){return `<div class="view"><h1 style="font-size:34px;margin-bottom:18px">${t('catalog')}</h1>
 <div class="bar"><input class="field grow" id="q" placeholder="${t('search')}…" value="${esc(S.q)}" autocomplete="off">
 <select class="field" id="sort">${[['newest','newest'],['repair','repair'],['camera','camera'],['name','name']].map(([v,l])=>`<option value="${v}" ${S.sort===v?'selected':''}>${t(l)}</option>`).join('')}</select></div>
 <div class="chips"><button class="chip ${!S.brand?'on':''}" data-a="brand" data-v="">${t('allb')}</button>${BRANDS.map(b=>`<button class="chip ${S.brand===b?'on':''}" data-a="brand" data-v="${b}">${b}</button>`).join('')}</div>
 <div class="grid" id="grid">${gridHtml()}</div></div>`}
function watch(){const s=$('#sent');if(!s)return;const o=new IntersectionObserver(e=>{if(e[0].isIntersecting){o.disconnect();setTimeout(()=>{S.shown+=8;$('#grid').innerHTML=gridHtml();watch()},450)}},{rootMargin:'200px'});o.observe(s)}

function vPhone(id){const p=byId(id);if(!p)return '<p>Not found.</p>';
 const tiles=[[t('rep'),p.repair!=null?`${p.repair}<small>/10</small>`:null],[t('cam'),p.cam],[t('dsp'),p.disp],[t('self'),p.selfie],[t('mine'),p.mine!=null?p.mine.toFixed(1):null]].filter(x=>x[1]!=null);
 const fav=S.favs.has(p.id),rv=REVIEWS[p.id]||[];
 const specs={Platform:{Chipset:p.chip,Memory:p.ram+' RAM'},Display:{Panel:p.screen},Battery:{Capacity:p.bat,Charging:'USB-C, fast charging'},Body:{Weight:p.wt,Build:'Glass front and back, aluminium frame'},Launch:{Released:p.year+''},Network:{Technology:'GSM / HSPA / LTE / 5G'},'Main camera':{Setup:'Triple camera, OIS'}};
 return `<div class="view"><button class="back" data-a="back">← ${t('catalog')}</button><div class="detail">
 <div class="card stage"><div class="shot">${phoneSvg(p)}</div><div class="row" style="margin-top:14px"><button class="btn sm ghost" data-a="v360" data-id="${p.id}" style="flex:1">${t('v360')}</button><button class="btn sm ${fav?'':'ghost'}" data-a="fav" data-id="${p.id}" style="flex:1">${fav?'♥ '+t('faved'):'♡ '+t('fav')}</button></div></div>
 <div style="min-width:0"><div class="eyebrow">${p.brand} · ${p.year}</div><h1 style="font-size:36px;margin-top:4px">${esc(p.name)}</h1>
 ${tiles.length?`<div class="tiles">${tiles.map(([k,v])=>`<div class="card tile"><div class="k">${k}</div><div class="v">${v}</div></div>`).join('')}</div>`:''}
 <div class="tabs">${[['specs',t('specs')],['reviews',t('reviews')+' ('+rv.length+')'],['src',t('srcs')]].map(([k,l])=>`<button class="${S.tab===k?'on':''}" data-a="tab" data-v="${k}">${l}</button>`).join('')}</div>
 ${S.tab==='specs'?Object.entries(specs).map(([g,f])=>`<dl class="card spec"><h3>${g}</h3>${Object.entries(f).map(([k,v])=>`<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`).join('')}</dl>`).join(''):''}
 ${S.tab==='reviews'?`<div class="row" style="justify-content:space-between;margin-bottom:14px"><span class="pill">${rv.length} reviews</span><button class="btn sm" data-a="write" data-id="${p.id}">${t('write')}</button></div>
  ${rv.length?rv.map((r,i)=>`<article class="card rev"><header><span class="av" style="background:${r.c||'#2556ff'}">${r.u[0].toUpperCase()}</span><div><b>${esc(r.u)}</b><div class="stars">${stars(Math.round(r.s.reduce((a,b)=>a+b,0)/r.s.length))}</div></div></header>
  <div class="cats">${['Camera','Battery','Display','Performance','Value'].map((c,j)=>`<span class="pill">${c} ${r.s[j]}</span>`).join('')}</div><p style="margin:0">${esc(r.t)}</p>
  ${r.imgs?`<div class="imgs">${'<span>photo</span>'.repeat(r.imgs)}</div>`:''}${r.replies.map(x=>`<div class="reply"><b>${esc(x.u)}</b> ${esc(x.t)}</div>`).join('')}
  <div class="acts"><button class="${S.liked.has(p.id+'-'+i)?'on':''}" data-a="like" data-k="${p.id}-${i}">▲ ${r.likes+(S.liked.has(p.id+'-'+i)?1:0)}</button><button data-a="reply">Reply</button><button data-a="report" data-k="${p.id}-${i}">Report</button></div></article>`).join(''):'<p style="color:var(--muted)">No reviews yet. Be the first.</p>'}`:''}
 ${S.tab==='src'?`<div class="card" style="padding:18px;font-size:14px;display:grid;gap:10px"><div>Specifications: <a class="link" href="https://www.gsmarena.com" target="_blank" rel="noopener">GSMArena ↗</a></div><div>Camera and display scores: <a class="link" href="https://www.dxomark.com" target="_blank" rel="noopener">DXOMARK ↗</a></div><div>Repairability: <a class="link" href="https://www.ifixit.com" target="_blank" rel="noopener">iFixit ↗</a></div><div>360° view: <a class="link" href="https://www.phonearena.com" target="_blank" rel="noopener">PhoneArena ↗</a></div></div>`:''}
 </div></div></div>`}

function vCompare(){const ps=S.cmp.map(byId);if(ps.length<2)return `<div class="view"><h1 style="font-size:34px;margin-bottom:14px">${t('compare')}</h1><div class="card" style="padding:26px;color:var(--muted)">Pick 2 or 3 phones with the + button in the catalog.<div style="margin-top:14px"><a class="btn" href="#catalog" style="text-decoration:none;display:inline-block">${t('catalog')}</a></div></div></div>`;
 const rows=[['Released',p=>p.year],['Chipset',p=>p.chip],['Memory',p=>p.ram],['Display',p=>p.screen],['Battery',p=>p.bat],['Weight',p=>p.wt],['Repairability',p=>p.repair!=null?p.repair+'/10':null],['Camera score',p=>p.cam],['Display score',p=>p.disp]];
 return `<div class="view"><h1 style="font-size:34px;margin-bottom:14px">${t('compare')}</h1><div class="card tblwrap"><table class="tbl"><tr><th></th>${ps.map(p=>`<th style="text-transform:none;font-size:15px;color:var(--fg)">${p.brand} ${esc(p.name)}</th>`).join('')}</tr>
 ${rows.map(([k,f])=>`<tr><td style="color:var(--muted)">${k}</td>${ps.map(p=>`<td>${f(p)??'<span style="color:var(--muted)">-</span>'}</td>`).join('')}</tr>`).join('')}</table></div></div>`}

function vProfile(){const favs=[...S.favs].map(byId);
 return `<div class="view"><div class="row" style="gap:16px;margin-bottom:22px"><span class="av" style="width:64px;height:64px;font-size:24px;background:#2556ff">Y</span><div><h1 style="font-size:28px">you_example</h1><div style="color:var(--muted)">Member since Nov 2026 · email verified</div></div></div>
 <div class="ban"><b>Warning from the admin:</b> Please keep reviews on topic and free of links. <button class="link" data-a="dismiss" style="margin-left:8px">Got it</button></div>
 <section class="sec" style="margin-top:0"><div class="head"><h2>Favorite phones</h2></div>${favs.length?`<div class="grid">${favs.map(card).join('')}</div>`:'<p style="color:var(--muted)">Nothing saved yet.</p>'}</section>
 <section class="sec"><div class="head"><h2>My reviews</h2></div><div class="card rev"><b>Pixel 8</b><div class="stars">★★★★☆</div><p style="margin:6px 0 0">Great camera for the price, battery is average.</p><div class="acts"><button data-a="editrev">Edit</button><button data-a="delrev">Delete</button></div></div></section></div>`}

function admList(){const q=S.aq.trim().replace(/^@/,'').toLowerCase();
 const fl={attention:u=>u.st!=='bn'&&(u.st==='fl'||u.rp>0||u.w>0),flagged:u=>u.st==='fl',reported:u=>u.rp>0&&u.st!=='bn',warned:u=>u.w>0&&u.st!=='bn',banned:u=>u.st==='bn'};
 const F={};Object.keys(fl).forEach(k=>F[k]={n:USERS.filter(fl[k]).length});
 const rows=q.length>=2?USERS.filter(u=>u.n.toLowerCase().startsWith(q)):USERS.filter(fl[S.af]);return {rows,F}}
function admRows(){const {rows}=admList();if(!rows.length)return '<tr><td colspan="4" style="color:var(--muted);padding:22px">'+(S.aq.trim().length>=2?'No user with that name.':'Nobody here. Nice and quiet.')+'</td></tr>';
 return rows.map(u=>{const why=[];if(u.st==='bn')why.push('<span class="st bn">Banned</span>');if(u.st==='fl')why.push('<span class="st fl">Flagged</span>');
  if(u.rp)why.push('<span class="st fl">Reported x'+u.rp+'</span>');if(u.w)why.push('<span class="st" style="background:var(--chip)">Warned x'+u.w+'</span>');if(!why.length)why.push('<span class="st ok">Clean</span>');
  const bd=Object.entries(u.rr||{}).map(([k,v])=>k.toLowerCase()+' '+v).join(' · ');
  const acts=u.st==='bn'?'<button class="btn sm ghost" data-a="unban" data-id="'+u.id+'">Unban</button>':'<button class="btn sm ghost" data-a="warn" data-id="'+u.id+'">Warn</button><button class="btn sm ghost" data-a="flag" data-id="'+u.id+'">'+(u.st==='fl'?'Unflag':'Flag')+'</button>'+(u.rp?'<button class="btn sm ghost" data-a="dismissrep" data-id="'+u.id+'">Dismiss reports</button>':'')+'<button class="btn sm danger" data-a="ban" data-id="'+u.id+'">Ban</button>';
  return '<tr><td><b>'+esc(u.n)+'</b><div style="color:var(--muted);font-size:12px">'+esc(u.e)+'</div></td><td><div class="row" style="gap:6px">'+why.join('')+'</div>'+(bd?'<div style="color:var(--muted);font-size:12px;margin-top:4px">reports: '+esc(bd)+'</div>':'')+(u.note?'<div style="color:var(--muted);font-size:12px;margin-top:2px">note: '+esc(u.note)+'</div>':'')+'</td><td title="swearing / links / reports">'+u.sw+' / '+u.lk+' / '+u.rp+'</td><td><div class="row" style="gap:6px">'+acts+'</div></td></tr>'}).join('')}
function vAdmin(){if(S.role!=='admin')return `<div class="view card" style="padding:26px"><h2>Admin only</h2><p style="color:var(--muted)">Switch "Mockup preview as" to Admin to see this page. In the real site it lives at a separate address.</p></div>`;
 const tabs=[['users','Users ('+admList().F.attention.n+')'],['posts','Front page'],['log','Log']];
 let body='';
 if(S.admTab==='posts')body=`<div class="two"><div class="card" style="padding:18px"><h3 style="margin-bottom:10px">New post</h3><label class="l" for="pt" style="margin-top:0">Title</label><input class="field" id="pt" value="Pixel 10a is in the catalog"><label class="l" for="pb">Text (Markdown)</label><textarea class="field" id="pb" rows="7">## What's new\nWe added **Pixel 10a** with full specs and iFixit score.\n\nSee it in the catalog.</textarea><div class="row" style="margin-top:12px"><button class="btn" data-a="publish">Publish to front page</button><span style="color:var(--muted);font-size:13px">Image optional · no drafts</span></div></div>
  <div><div class="eyebrow" style="margin-bottom:8px">Live preview</div><div class="card prev" id="prev"></div></div></div>`;
 if(S.admTab==='users'){const {F}=admList();body='<input class="field" id="aq" placeholder="Find any user by name..." value="'+esc(S.aq)+'" autocomplete="off" style="margin-bottom:12px">'
  +'<div class="chips" id="achips">'+[['attention','Needs attention'],['flagged','Flagged'],['reported','Reported'],['warned','Warned'],['banned','Banned']].map(([k,l])=>'<button class="chip '+(S.af===k&&S.aq.trim().length<2?'on':'')+'" data-a="afilter" data-v="'+k+'">'+l+' ('+F[k].n+')</button>').join('')+'</div>'
  +'<div class="card tblwrap"><table class="tbl"><thead><tr><th>User</th><th>Why they are here</th><th title="swearing / links / reports">Strikes</th><th>Actions</th></tr></thead><tbody id="ubody">'+admRows()+'</tbody></table></div>'
  +'<p style="color:var(--muted);font-size:13px;margin-top:10px">Only people who are flagged, reported or warned are listed. Search finds anyone. You never see review text here. Flags happen automatically at 3 swearing attempts, 2 link attempts or 3 reports, and never ban by themselves. Bans are permanent; IPs are stored only as a salted hash. Warnings are shown to the user.</p>'}
 if(S.admTab==='log')body=`<div class="card" style="padding:6px 18px">${LOG.map(l=>`<div style="padding:10px 0;border-bottom:1px solid var(--line);font-size:14px">${esc(l)}</div>`).join('')}</div>`;
 return `<div class="view"><h1 style="font-size:34px;margin-bottom:14px">Admin</h1><div class="tabs">${tabs.map(([k,l])=>`<button class="${S.admTab===k?'on':''}" data-a="atab" data-v="${k}">${l}</button>`).join('')}</div>${body}</div>`}

function qr(){let s='';const n=25;for(let y=0;y<n;y++)for(let x=0;x<n;x++){const eye=(x<7&&y<7)||(x>n-8&&y<7)||(x<7&&y>n-8);let on;if(eye){const ex=x<7?x:x-(n-7),ey=y<7?y:y-(n-7);on=ex==0||ex==6||ey==0||ey==6||(ex>1&&ex<5&&ey>1&&ey<5)}else on=((x*7+y*13+x*y)%5)<2;s+=`<rect x="${x}" y="${y}" width="1" height="1" fill="${on?'#0e1320':'#fff'}"/>`}return `<svg viewBox="0 0 ${n} ${n}" class="qr" role="img" aria-label="Revolut QR placeholder" shape-rendering="crispEdges">${s}</svg>`}
function vDonate(){return `<div class="view" style="max-width:640px"><div class="eyebrow">No ads, ever</div><h1 style="font-size:40px;margin:6px 0 12px">Support Spectrum</h1><p style="color:var(--muted);font-size:17px">Spectrum is free and has no ads. Donations pay for hosting and keep the data updated every day.</p>
 <div class="card" style="padding:26px;margin-top:22px;display:flex;gap:26px;align-items:center;flex-wrap:wrap">${qr()}<div style="min-width:200px;flex:1"><h3 style="margin-bottom:6px">Scan with Revolut</h3><p style="color:var(--muted);margin:0 0 12px;font-size:14px">Any amount helps. This QR is a placeholder in the mockup.</p><button class="btn ghost sm" data-a="copy">Copy Revolut tag</button></div></div></div>`}
function vSources(){const rows=[['GSMArena','Full specifications','gsmarena.com'],['DXOMARK','Camera, display and selfie scores','dxomark.com'],['iFixit','Repairability score (1 to 10)','ifixit.com'],['Wikidata','Extra basics such as size and weight','wikidata.org'],['PhoneArena','360° views (link only)','phonearena.com']];
 return `<div class="view" style="max-width:720px"><h1 style="font-size:34px;margin-bottom:8px">${t('sources')}</h1><p style="color:var(--muted)">Spectrum merges public information and always links back. Data refreshes daily. If a phone has no score from a source, we show nothing for it.</p>
 <div class="card" style="margin-top:18px">${rows.map(r=>`<div class="row" style="justify-content:space-between;padding:14px 18px;border-top:1px solid var(--line)"><div><b>${r[0]}</b><div style="color:var(--muted);font-size:14px">${r[1]}</div></div><a class="link" href="https://${r[2]}" target="_blank" rel="noopener">${r[2]} ↗</a></div>`).join('').replace('border-top:1px solid var(--line)','')}</div></div>`}

/* ---------- modals ---------- */
function modal(h){$('#modal').innerHTML=`<div class="scrim" data-a="closem"><div class="card modal" role="dialog" aria-modal="true">${h}</div></div>`}
function closeM(){$('#modal').innerHTML=''}
function authModal(mode='in',step=1){modal(step===2?`<h2>Check your email</h2><div class="sub">We sent a 6-digit code to you@example.com.</div><label class="l" for="code" style="margin-top:0">Code</label><input class="field" id="code" value="482915" inputmode="numeric"><div class="row" style="margin-top:16px"><button class="btn" data-a="verify" style="flex:1">Confirm</button></div>`:
 `<h2>${mode==='in'?t('signin'):t('signup')}</h2><div class="sub">${mode==='in'?'Welcome back.':'Reviews, favorites and photos need an account.'}</div>
 <button class="btn ghost" data-a="google" style="width:100%">Continue with Google</button><div style="text-align:center;color:var(--muted);font-size:12px;margin:12px 0">or with email</div>
 ${mode==='up'?'<label class="l" for="un" style="margin-top:0">Username</label><input class="field" id="un" value="you_example">':''}
 <label class="l" for="em" ${mode==='in'?'style="margin-top:0"':''}>Email</label><input class="field" id="em" value="you@example.com"><label class="l" for="pw">Password</label><input class="field" id="pw" type="password" value="password123">
 <label class="row" style="margin-top:14px;font-size:13px;color:var(--muted);gap:8px;padding:10px 12px;border:1px solid var(--line);border-radius:10px"><input type="checkbox" checked> I'm not a robot <span style="margin-left:auto;font-size:11px">CAPTCHA</span></label>
 <div class="row" style="margin-top:16px"><button class="btn" data-a="${mode==='in'?'login':'signup'}" style="flex:1">${mode==='in'?t('signin'):t('signup')}</button></div>
 <p style="text-align:center;font-size:13px;color:var(--muted);margin:14px 0 0">${mode==='in'?'No account? <button class="link" data-a="auth" data-v="up">Create one</button> · <button class="link" data-a="forgot">Forgot password</button>':'Have an account? <button class="link" data-a="auth" data-v="in">Sign in</button>'}</p>`)}
let draft={s:{},files:[]};
function reviewModal(id){const p=byId(id);draft={s:{},files:[]};
 modal(`<h2>Review ${esc(p.brand+' '+p.name)}</h2><div class="sub">One review per phone. You can edit it later.</div>
 ${['Camera','Battery','Display','Performance','Value'].map(c=>`<div class="starpick"><span>${c}</span><span class="s" data-c="${c}">${[1,2,3,4,5].map(n=>`<button data-a="star" data-c="${c}" data-n="${n}" aria-label="${n} stars">★</button>`).join('')}</span></div>`).join('')}
 <label class="l" for="rt">Your review</label><textarea class="field" id="rt" rows="4" placeholder="What did you like or dislike?"></textarea>
 <label class="l">Photos (up to 3, 2 MB each)</label><div class="drop"><input type="file" id="rf" accept="image/*" multiple><div style="margin-top:6px">Photos are checked automatically before they are uploaded.</div></div><div class="thumbs" id="th"></div>
 <div id="rmsg"></div><div class="row" style="margin-top:16px"><button class="btn" data-a="submitrev" data-id="${id}" style="flex:1">Post review</button><button class="btn ghost" data-a="closemx">Cancel</button></div>`)}
let rot=-25;
function v360(id){const p=byId(id),[a,b]=COL[p.brand]||['#ccc','#333'];
 modal(`<h2>${esc(p.brand+' '+p.name)}</h2><div class="sub">Drag to rotate. Real 360° views open on PhoneArena.</div><div class="scene" id="scene"><div class="dev" id="dev" style="transform:rotateY(${rot}deg) rotateX(-8deg)"><div class="f"></div><div class="b" style="background:linear-gradient(135deg,${a},${b})"><span class="cam"></span></div><div class="e l" style="background:${b}"></div><div class="e r" style="background:${b}"></div></div></div>
 <div class="row" style="margin-top:12px"><a class="btn ghost" style="text-decoration:none;flex:1;text-align:center" href="https://www.phonearena.com" target="_blank" rel="noopener">Open on PhoneArena ↗</a><button class="btn" data-a="closemx">Close</button></div>`);
 const sc=$('#scene'),dv=$('#dev');let d=null;sc.onpointerdown=e=>{d=e.clientX;sc.setPointerCapture(e.pointerId);sc.style.cursor='grabbing'};sc.onpointermove=e=>{if(d==null)return;rot+=(e.clientX-d)*.8;d=e.clientX;dv.style.transform=`rotateY(${rot}deg) rotateX(-8deg)`};sc.onpointerup=()=>{d=null;sc.style.cursor='grab'}}

/* ---------- shell ---------- */
function shell(){const items=[['home','home'],['catalog','catalog'],['compare','compare'],['sources','sources'],['donate','donate']];if(S.role==='admin')items.push(['admin','admin']);
 const cur=S.route.split('-')[0];
 $('#nav').innerHTML=items.map(([r,k])=>`<a href="#${r}" class="${cur===r?'on':''}">${t(k)}</a>`).join('');
 $('#mnav').innerHTML=items.slice(0,5).map(([r,k])=>`<a href="#${r}" class="${cur===r?'on':''}">${t(k)}${r==='compare'&&S.cmp.length?' ('+S.cmp.length+')':''}</a>`).join('');
 $('#acct').innerHTML=S.role==='visitor'?`<button class="btn sm" data-a="auth" data-v="in">${t('signin')}</button>`:`<a class="ibtn" href="#profile" style="text-decoration:none;display:inline-block">${S.role==='admin'?'admin':'you_example'}</a>`;
 $('#langbtn').textContent=S.lang.toUpperCase();$('#stxt').textContent=S.lang==='bg'?'Търсене':'Search';$('#kbd').textContent=/Mac|iPhone|iPad/i.test(navigator.platform)?'⌘K':'Ctrl K';
 ['visitor','user','admin'].forEach(r=>$('#r-'+r).classList.toggle('on',S.role===r));
 const tr=$('#tray');tr.classList.toggle('show',S.cmp.length>0&&cur!=='compare');tr.innerHTML=`<span><b>${S.cmp.length}</b> to compare</span><button class="btn sm" data-a="gocmp">${t('compare')}</button><button class="btn sm ghost" data-a="clrcmp">${t('clear')}</button>`}
function render(){const [r,id]=S.route.split('-');shell();const v={home:vHome,catalog:vCatalog,phone:()=>vPhone(id),compare:vCompare,profile:()=>S.role==='visitor'?vHome():vProfile(),admin:vAdmin,donate:vDonate,sources:vSources,user:()=>vUser(id)}[r]||vHome;
 $('#app').innerHTML=v()+`<footer style="margin-top:60px">Spectrum · Mockup with sample data · no ads · data from GSMArena, DXOMARK, iFixit, Wikidata</footer>`;
 if(r==='catalog'){watch()} if(r==='admin'&&S.admTab==='posts')prev()}
function prev(){const b=$('#pb'),p=$('#prev');if(!b)return;const u=()=>p.innerHTML='<h1>'+esc($('#pt').value)+'</h1>'+md(b.value);u();b.oninput=u;$('#pt').oninput=u}
function go(){S.route=location.hash.slice(1)||'home';if(S.route.startsWith('phone-'))S.tab='specs';render();window.scrollTo(0,0)}
window.addEventListener('hashchange',go);

/* ---------- events ---------- */
document.addEventListener('input',e=>{if(e.target.id==='aq'){S.aq=e.target.value;$('#ubody').innerHTML=admRows();document.querySelectorAll('#achips .chip').forEach(c=>c.classList.toggle('on',c.dataset.v===S.af&&S.aq.trim().length<2));return}
 if(e.target.id==='q'){S.q=e.target.value;S.shown=8;$('#grid').innerHTML=gridHtml();watch()}});
document.addEventListener('change',e=>{if(e.target.id==='sort'){S.sort=e.target.value;S.shown=8;render()}
 if(e.target.id==='rf'){const msg=$('#rmsg');msg.innerHTML='';[...e.target.files].forEach(f=>{if(draft.files.length>=3){msg.innerHTML='<div class="msg err">You can attach at most 3 images.</div>';return}
  if(f.size>2*1024*1024){msg.innerHTML=`<div class="msg err">${esc(f.name)} is larger than 2 MB.</div>`;return}
  if(/nsfw/i.test(f.name)){msg.innerHTML=`<div class="msg err">${esc(f.name)} was rejected by the safety check and was not uploaded.</div>`;return}
  draft.files.push(f);const r=new FileReader();r.onload=()=>{$('#th').insertAdjacentHTML('beforeend',`<img src="${r.result}" alt="">`)};r.readAsDataURL(f)})}});
document.addEventListener('click',e=>{const el=e.target.closest('[data-a]');if(!el)return;const a=el.dataset.a,v=el.dataset.v,id=+el.dataset.id;
 if(a==='closem'){if(e.target===el)closeM();return}
 if(a==='search')return openSearch();
 if(a==='pick')return pickRes(+el.dataset.i);
 if(a==='cmp'){e.preventDefault();e.stopPropagation();const i=S.cmp.indexOf(id);if(i>=0)S.cmp.splice(i,1);else if(S.cmp.length<3)S.cmp.push(id);else toast('Compare up to 3 phones','err');return render()}
 if(a==='theme'){const r=document.documentElement,dk=matchMedia('(prefers-color-scheme: dark)').matches,cur=r.dataset.theme||(dk?'dark':'light');r.dataset.theme=cur==='dark'?'light':'dark';return}
 if(a==='lang'){S.lang=S.lang==='en'?'bg':'en';return render()}
 if(a==='role'){S.role=v;if(v==='visitor'&&['profile','admin'].includes(S.route))location.hash='home';return render()}
 if(a==='brand'){S.brand=v;S.shown=8;return render()}
 if(a==='back'){history.length>1?history.back():location.hash='catalog';return}
 if(a==='tab'){S.tab=v;return render()}
 if(a==='fav'){if(S.role==='visitor')return authModal('in');S.favs.has(id)?S.favs.delete(id):S.favs.add(id);return render()}
 if(a==='write'){if(S.role==='visitor')return authModal('in');return reviewModal(id)}
 if(a==='like'){if(S.role==='visitor')return authModal('in');const k=el.dataset.k;S.liked.has(k)?S.liked.delete(k):S.liked.add(k);return render()}
 if(a==='reply'){if(S.role==='visitor')return authModal('in');return toast('Reply box would open here')}
 if(a==='report'){if(S.role==='visitor')return authModal('in');return reportModal(el.dataset.k)}
 if(a==='sendreport'){const r=document.querySelector('input[name=why]:checked');if(!r)return $('#repmsg').innerHTML='<div class="msg err">Pick a reason.</div>';const [pid,ix]=el.dataset.k.split('-'),rv=(REVIEWS[pid]||[])[ix],u=rv&&USERS.find(x=>x.n===rv.u);if(u&&u.n!=='you_example'){strike(u,'rp');u.rr=u.rr||{};u.rr[r.value]=(u.rr[r.value]||0)+1}closeM();return toast('Report sent to the admin')}
 if(a==='v360')return v360(id);
 if(a==='auth')return authModal(v);
 if(a==='login'||a==='signup'||a==='google'){if(a==='signup')return authModal('up',2);S.role='user';closeM();return render()}
 if(a==='verify'){S.role='user';closeM();toast('Email confirmed. Welcome!');return render()}
 if(a==='forgot'){closeM();return toast('Reset link sent to your email')}
 if(a==='closemx')return closeM();
 if(a==='star'){const c=el.dataset.c,n=+el.dataset.n;draft.s[c]=n;el.parentNode.querySelectorAll('button').forEach((b,i)=>b.classList.toggle('on',i<n));return}
 if(a==='submitrev'){const m=$('#rmsg'),txt=$('#rt').value.trim();
  if(!Object.keys(draft.s).length)return m.innerHTML='<div class="msg err">Rate at least one category.</div>';
  if(txt.length<10)return m.innerHTML='<div class="msg err">Review is too short (minimum 10 characters).</div>';
  const me=USERS.find(x=>x.n==='you_example');if(/(https?:\/\/|www\.|\b[a-z0-9-]+\.(com|net|org|io|bg|ru|info|xyz|shop)\b)/i.test(txt)){strike(me,'lk');return m.innerHTML='<div class="msg err">Links are not allowed in reviews.</div>'}
  if(/shit|fuck/i.test(txt)){strike(me,'sw');return m.innerHTML='<div class="msg err">Please remove offensive language.</div>'}
  const sc=['Camera','Battery','Display','Performance','Value'].map(c=>draft.s[c]||3);(REVIEWS[id]=REVIEWS[id]||[]).unshift({u:'you_example',c:'#17895a',s:sc,t:txt,likes:0,replies:[],imgs:draft.files.length});closeM();S.tab='reviews';toast('Review posted');return render()}
 if(a==='goadmin'){location.hash='admin';return}
 if(a==='gocmp'){location.hash='compare';return}
 if(a==='clrcmp'){S.cmp=[];return render()}
 if(a==='dismiss'){el.closest('.ban').remove();return}
 if(a==='copy'){navigator.clipboard?.writeText('@spectrum').then(()=>toast('Copied'),()=>toast('Copy: @spectrum'));return}
 if(a==='editrev'||a==='delrev')return toast(a==='delrev'?'Review deleted':'Edit form would open');
 if(a==='atab'){S.admTab=v;return render()}
 if(a==='afilter'){S.af=v;S.aq='';return render()}
 if(a==='publish'){POSTS.unshift({tag:'New',h:$('#pt').value,p:$('#pb').value.replace(/[#*]/g,'').slice(0,110),f:1});POSTS.forEach((x,i)=>{if(i)delete x.f});POSTS.length=3;LOG.unshift('Admin published a front-page post: '+$('#pt').value);toast('Published. It is now on the home page.');return}
 const u=USERS.find(x=>x.id===id);
 if(a==='warn'){u.w++;LOG.unshift(`Admin warned ${u.n}`);toast(`Warning sent to ${u.n}`);return render()}
 if(a==='flag'){u.st=u.st==='fl'?'ok':'fl';LOG.unshift(`Admin ${u.st==='fl'?'flagged':'unflagged'} ${u.n}`);return render()}
 if(a==='ban'){u.st='bn';LOG.unshift(`Admin banned ${u.n} (account and IP hash)`);toast(`${u.n} banned`,'err');return render()}
 if(a==='unban'){u.st='ok';LOG.unshift(`Admin unbanned ${u.n}`);return render()}
 if(a==='dismissrep'){u.rp=0;u.rr={};LOG.unshift('Admin dismissed reports on '+u.n);return render()}
});
function reportModal(k){modal('<h2>Report this review</h2><div class="sub">Tell the admin what is wrong. Disagreeing or a harsh opinion is not a reason to report.</div>'+[['Spam','Spam or advertising'],['Swearing','Swearing or offensive words'],['Link','Contains a link'],['Other','Something else']].map(([v,l])=>'<label class="row" style="padding:10px 12px;border:1px solid var(--line);border-radius:10px;margin-bottom:8px;gap:10px"><input type="radio" name="why" value="'+v+'"> '+l+'</label>').join('')+'<div id="repmsg"></div><div class="row" style="margin-top:12px"><button class="btn" data-a="sendreport" data-k="'+k+'" style="flex:1">Send report</button><button class="btn ghost" data-a="closemx">Cancel</button></div>')}
function vUser(id){const u=USERS.find(x=>x.id==id);if(!u||u.st==='bn')return '<div class="view card" style="padding:26px"><h2>User not found</h2></div>';
 const mine=[];Object.entries(REVIEWS).forEach(([pid,list])=>list.forEach(r=>{if(r.u===u.n)mine.push([byId(pid),r])}));
 return '<div class="view" style="max-width:720px"><div class="row" style="gap:16px;margin-bottom:22px"><span class="av" style="width:64px;height:64px;font-size:24px;background:#2556ff">'+esc(u.n[0].toUpperCase())+'</span><div><h1 style="font-size:28px">'+esc(u.n)+'</h1><div style="color:var(--muted)">Member since 2026 · '+mine.length+' review'+(mine.length===1?'':'s')+'</div></div></div>'
 +'<div class="sec" style="margin-top:0"><div class="head"><h2>Reviews</h2></div>'+(mine.length?mine.map(([p,r])=>'<article class="card rev"><a class="link" href="#phone-'+p.id+'">'+esc(p.brand+' '+p.name)+'</a><div class="stars">'+stars(Math.round(r.s.reduce((a,b)=>a+b,0)/r.s.length))+'</div><p style="margin:6px 0 0">'+esc(r.t)+'</p></article>').join(''):'<p style="color:var(--muted)">No reviews yet.</p>')+'</div>'
 +'<p style="color:var(--muted);font-size:13px;margin-top:22px">Profiles are not listed anywhere on Spectrum. They can only be found with search.</p></div>'}
/* ---------- search palette ---------- */
let sRes=[],sIdx=0,sQ='';
function hi(s,q){if(!q)return esc(s);const i=s.toLowerCase().indexOf(q.toLowerCase());return i<0?esc(s):esc(s.slice(0,i))+'<mark>'+esc(s.slice(i,i+q.length))+'</mark>'+esc(s.slice(i+q.length))}
function sItems(q){q=q.trim();const toks=q.toLowerCase().split(/\s+/).filter(Boolean);
 const pages=[['home','Home'],['catalog','Phones'],['compare','Compare'],['sources','Sources'],['donate','Donate']].concat(S.role==='admin'?[['admin','Admin']]:[]).concat(S.role!=='visitor'?[['profile','My profile']]:[]);
 const pg=pages.filter(([r,l])=>!toks.length||toks.every(k=>l.toLowerCase().includes(k))).map(([r,l])=>({g:t('pg'),label:l,sub:'#'+r,href:r}));
 let ph=P.filter(p=>toks.every(k=>(p.brand+' '+p.name+' '+p.chip+' '+p.year).toLowerCase().includes(k)));
 ph=(toks.length?ph:[...P].sort((a,b)=>b.year-a.year||b.id-a.id)).slice(0,toks.length?6:4).map(p=>({g:toks.length?t('ph'):t('sug'),label:p.brand+' '+p.name,sub:p.year+' · '+p.chip+(p.repair!=null?' · repair '+p.repair+'/10':''),href:'phone-'+p.id,p}));
 const nq=q.replace(/^@/,'').toLowerCase(),people=nq.length>=2?USERS.filter(u=>u.st!=='bn'&&u.n.toLowerCase().startsWith(nq)).slice(0,5).map(u=>({g:'People',label:u.n,sub:u.r+(u.r===1?' review':' reviews'),href:'user-'+u.id,u})):[];
 const out=[...ph,...people,...pg.slice(0,toks.length?3:5)];
 if(toks.length)out.push({g:'',label:t('sall'),sub:'"'+q+'"',all:q});return out}
function drawSearch(){const box=$('#sres');if(!box)return;let g=null,h='';
 sRes.forEach((r,i)=>{if(r.g!==g&&r.g){h+='<div class="pgrp">'+r.g+'</div>'}g=r.g;
  const th=r.u?'<span class="th" style="border-radius:50%;font-weight:700">'+esc(r.u.n[0].toUpperCase())+'</span>':r.p?'<span class="th">'+phoneSvg(r.p)+'</span>':'<span class="th" style="font-size:15px">'+(r.all!==undefined?'↳':'→')+'</span>';
  h+='<button class="pit '+(i===sIdx?'on':'')+'" data-a="pick" data-i="'+i+'" data-ix="'+i+'" role="option">'+th+'<span class="tx"><b>'+hi(r.label,r.all!==undefined?'':sQ.trim().split(/\s+/)[0]||'')+'</b><small>'+esc(r.sub)+'</small></span><span class="go">↵</span></button>'});
 box.innerHTML=h||'<div class="pgrp">No results</div>';const on=box.querySelector('.pit.on');if(on)on.scrollIntoView({block:'nearest'})}
function openSearch(){if($('#sq')){return closeM()}
 $('#modal').innerHTML='<div class="scrim top" data-a="closem"><div class="card pal" role="dialog" aria-modal="true" aria-label="Search"><div class="palin"><span aria-hidden="true">⌕</span><input id="sq" placeholder="'+t('sph')+'…" autocomplete="off" role="combobox" aria-expanded="true" aria-controls="sres"><kbd>Esc</kbd></div><div class="pres" id="sres" role="listbox"></div><div class="palft"><span><kbd>↑</kbd> <kbd>↓</kbd> navigate</span><span><kbd>↵</kbd> open</span><span><kbd>Esc</kbd> close</span></div></div></div>';
 sQ='';sIdx=0;sRes=sItems('');drawSearch();const inp=$('#sq');inp.focus();
 inp.oninput=()=>{sQ=inp.value;sIdx=0;sRes=sItems(sQ);drawSearch()};
 inp.onkeydown=e=>{if(e.key==='ArrowDown'){e.preventDefault();sIdx=(sIdx+1)%sRes.length;drawSearch()}else if(e.key==='ArrowUp'){e.preventDefault();sIdx=(sIdx-1+sRes.length)%sRes.length;drawSearch()}else if(e.key==='Enter'){e.preventDefault();pickRes(sIdx)}};
 $('#sres').onmousemove=e=>{const b=e.target.closest('.pit');if(b&&+b.dataset.ix!==sIdx){sIdx=+b.dataset.ix;$('#sres').querySelectorAll('.pit').forEach(x=>x.classList.toggle('on',+x.dataset.ix===sIdx))}}}
function pickRes(i){const r=sRes[i];if(!r)return;closeM();
 if(r.all!==undefined){S.q=r.all;S.shown=8;S.brand='';if(location.hash==='#catalog')render();else location.hash='catalog';return}
 if(location.hash==='#'+r.href){render()}else location.hash=r.href}
document.addEventListener('keydown',e=>{
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();return openSearch()}
 if(e.key==='/'&&!/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)&&!$('#modal').innerHTML){e.preventDefault();return openSearch()}
 if(e.key==='Escape')closeM()});
go();
