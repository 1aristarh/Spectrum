import re

p = 'docs/mockups/spectrum-mockup.html'
t = open(p, encoding='utf8').read()


def rep(old, new, count=1):
    global t
    assert t.count(old) == count, (t.count(old), old[:70])
    t = t.replace(old, new)


# 1 reports: no "Rude"; sample data with counters
rep("{id:2,u:'dev_ivan',ph:'iPhone 15',t:'Honestly the worst battery. Do not buy.',why:'Rude'}",
    "{id:2,u:'dev_ivan',ph:'iPhone 15',t:'Best price here: cheap-phones.example/iphone',why:'Link'}")
rep("let USERS=[{id:1,n:'mila_k',e:'mila@example.com',r:2,st:'ok',w:0},{id:2,n:'dev_ivan',e:'ivan@example.com',r:1,st:'ok',w:1},{id:3,n:'spam_bot_77',e:'x77@example.net',r:9,st:'fl',w:2,note:'link spam in 5 reviews'},{id:4,n:'tanya',e:'tanya@example.com',r:1,st:'ok',w:0}];",
    "let USERS=[{id:1,n:'mila_k',e:'mila@example.com',r:2,st:'ok',w:0,sw:0,lk:0,rp:0},{id:2,n:'dev_ivan',e:'ivan@example.com',r:1,st:'ok',w:1,sw:1,lk:1,rp:1},{id:3,n:'spam_bot_77',e:'x77@example.net',r:9,st:'fl',w:2,sw:0,lk:3,rp:3,note:'auto: 3 x reports'},{id:4,n:'tanya',e:'tanya@example.com',r:1,st:'ok',w:0,sw:0,lk:0,rp:0},{id:5,n:'you_example',e:'you@example.com',r:1,st:'ok',w:0,sw:0,lk:0,rp:0}];\n"
    "const LIM={sw:3,lk:2,rp:3},LBL={sw:'swearing',lk:'links',rp:'reports'};\n"
    "function strike(u,k){u[k]++;if(u[k]>=LIM[k]&&u.st==='ok'){u.st='fl';u.note='auto: '+u[k]+' x '+LBL[k];LOG.unshift('System flagged '+u.n+' ('+u.note+')')}}")

# 2 admin table: strikes column + rules note
rep("<th>Warnings</th><th>Reviews</th>", '<th>Warnings</th><th title="swearing / links / reports">Strikes</th><th>Reviews</th>')
rep("<td>${u.w}</td><td>${u.r}</td>", '<td>${u.w}</td><td title="swearing / links / reports">${u.sw} / ${u.lk} / ${u.rp}</td><td>${u.r}</td>')
rep("Bans are permanent. IPs are stored only as a salted hash. Flags are private notes. Warnings are shown to the user.",
    "Strikes = swearing / links / reports. A user is flagged automatically at 3 swearing attempts, 2 link attempts or 3 reports. Rudeness alone is not tracked. Flags are private notes and never ban anyone by themselves. Bans are permanent; IPs are stored only as a salted hash. Warnings are shown to the user.")

# 3 report button with reasons (no rude)
rep('<button data-a="report">Report</button>', '<button data-a="report" data-k="${p.id}-${i}">Report</button>')
rep("if(a==='report'){if(S.role==='visitor')return authModal('in');return toast('Report sent to the admin')}",
    "if(a==='report'){if(S.role==='visitor')return authModal('in');return reportModal(el.dataset.k)}\n"
    " if(a==='sendreport'){const r=document.querySelector('input[name=why]:checked');if(!r)return $('#repmsg').innerHTML='<div class=\"msg err\">Pick a reason.</div>';"
    "const [pid,ix]=el.dataset.k.split('-'),rv=(REVIEWS[pid]||[])[ix],u=rv&&USERS.find(x=>x.n===rv.u);"
    "if(u&&u.n!=='you_example'){strike(u,'rp');REPORTS.unshift({id:Date.now(),u:u.n,ph:byId(pid).name,t:rv.t,why:r.value})}closeM();return toast('Report sent to the admin')}")

# 4 review form: links blocked + strikes
rep("if(/shit|fuck/i.test(txt))return m.innerHTML='<div class=\"msg err\">Please remove offensive language.</div>';",
    "const me=USERS.find(x=>x.n==='you_example');"
    "if(/(https?:\\/\\/|www\\.|\\b[a-z0-9-]+\\.(com|net|org|io|bg|ru|info|xyz|shop)\\b)/i.test(txt)){strike(me,'lk');return m.innerHTML='<div class=\"msg err\">Links are not allowed in reviews.</div>'}\n"
    "  if(/shit|fuck/i.test(txt)){strike(me,'sw');return m.innerHTML='<div class=\"msg err\">Please remove offensive language.</div>'}")

# 5 search finds people (never listed)
rep("sph:'Search phones and pages'", "sph:'Search phones, pages and people'")
rep("sph:'Търси телефони и страници'", "sph:'Търси телефони, страници и хора'")
rep("const out=[...ph,...pg.slice(0,toks.length?3:5)];",
    "const nq=q.replace(/^@/,'').toLowerCase(),people=nq.length>=2?USERS.filter(u=>u.st!=='bn'&&u.n.toLowerCase().startsWith(nq)).slice(0,5).map(u=>({g:'People',label:u.n,sub:u.r+(u.r===1?' review':' reviews'),href:'user-'+u.id,u})):[];\n"
    " const out=[...ph,...people,...pg.slice(0,toks.length?3:5)];")
rep("const th=r.p?'<span class=\"th\">'+phoneSvg(r.p)+'</span>':",
    "const th=r.u?'<span class=\"th\" style=\"border-radius:50%;font-weight:700\">'+esc(r.u.n[0].toUpperCase())+'</span>':r.p?'<span class=\"th\">'+phoneSvg(r.p)+'</span>':")
rep("donate:vDonate,sources:vSources}[r]", "donate:vDonate,sources:vSources,user:()=>vUser(id)}[r]")

# 6 report modal + public profile
rep("/* ---------- search palette ---------- */", r"""function reportModal(k){modal('<h2>Report this review</h2><div class="sub">Tell the admin what is wrong. Disagreeing or a harsh opinion is not a reason to report.</div>'+[['Spam','Spam or advertising'],['Swearing','Swearing or offensive words'],['Link','Contains a link'],['Other','Something else']].map(([v,l])=>'<label class="row" style="padding:10px 12px;border:1px solid var(--line);border-radius:10px;margin-bottom:8px;gap:10px"><input type="radio" name="why" value="'+v+'"> '+l+'</label>').join('')+'<div id="repmsg"></div><div class="row" style="margin-top:12px"><button class="btn" data-a="sendreport" data-k="'+k+'" style="flex:1">Send report</button><button class="btn ghost" data-a="closemx">Cancel</button></div>')}
function vUser(id){const u=USERS.find(x=>x.id==id);if(!u||u.st==='bn')return '<div class="view card" style="padding:26px"><h2>User not found</h2></div>';
 const mine=[];Object.entries(REVIEWS).forEach(([pid,list])=>list.forEach(r=>{if(r.u===u.n)mine.push([byId(pid),r])}));
 return '<div class="view" style="max-width:720px"><div class="row" style="gap:16px;margin-bottom:22px"><span class="av" style="width:64px;height:64px;font-size:24px;background:#2556ff">'+esc(u.n[0].toUpperCase())+'</span><div><h1 style="font-size:28px">'+esc(u.n)+'</h1><div style="color:var(--muted)">Member since 2026 · '+mine.length+' review'+(mine.length===1?'':'s')+'</div></div></div>'
 +'<div class="sec" style="margin-top:0"><div class="head"><h2>Reviews</h2></div>'+(mine.length?mine.map(([p,r])=>'<article class="card rev"><a class="link" href="#phone-'+p.id+'">'+esc(p.brand+' '+p.name)+'</a><div class="stars">'+stars(Math.round(r.s.reduce((a,b)=>a+b,0)/r.s.length))+'</div><p style="margin:6px 0 0">'+esc(r.t)+'</p></article>').join(''):'<p style="color:var(--muted)">No reviews yet.</p>')+'</div>'
 +'<p style="color:var(--muted);font-size:13px;margin-top:22px">Profiles are not listed anywhere on Spectrum. They can only be found with search.</p></div>'}
/* ---------- search palette ---------- */""")

open(p, 'w', encoding='utf8').write(t)
s = re.search(r'<script>(.*)</script>', t, re.S).group(1)
open('spike/mock.js', 'w', encoding='utf8').write(s)
print('patched')
