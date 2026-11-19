import re

p = 'docs/mockups/spectrum-mockup.html'
t = open(p, encoding='utf8').read()


def rep(old, new, count=1):
    global t
    assert t.count(old) == count, (t.count(old), old[:80])
    t = t.replace(old, new)


def rx(pattern, new, flags=re.S):
    global t
    t, n = re.subn(pattern, lambda m: new, t, count=1, flags=flags)
    assert n == 1, pattern[:60]


# data: users carry a per-reason report breakdown; no review text in the admin anywhere
rx(r"let REPORTS=\[.*?\}\];\n", "")
rx(r"let USERS=\[.*?\}\];\n",
   "let USERS=[{id:1,n:'mila_k',e:'mila@example.com',r:2,st:'ok',w:0,sw:0,lk:0,rp:0,rr:{}},"
   "{id:2,n:'dev_ivan',e:'ivan@example.com',r:1,st:'ok',w:1,sw:1,lk:1,rp:1,rr:{Link:1}},"
   "{id:3,n:'spam_bot_77',e:'x77@example.net',r:9,st:'fl',w:2,sw:0,lk:3,rp:3,rr:{Spam:2,Link:1},note:'auto: 3 x reports'},"
   "{id:4,n:'tanya',e:'tanya@example.com',r:1,st:'ok',w:0,sw:0,lk:0,rp:0,rr:{}},"
   "{id:5,n:'you_example',e:'you@example.com',r:1,st:'ok',w:0,sw:0,lk:0,rp:0,rr:{}},"
   "{id:6,n:'noisy_nick',e:'nick@example.org',r:3,st:'ok',w:0,sw:2,lk:0,rp:0,rr:{}},"
   "{id:7,n:'old_banned',e:'gone@example.org',r:4,st:'bn',w:3,sw:3,lk:2,rp:5,rr:{Spam:5}}];\n")
rep("admTab:'posts',liked:new Set()}", "admTab:'users',af:'attention',aq:'',liked:new Set()}")

# report action: count by reason on the user, no review text kept
rep("REPORTS.unshift({id:Date.now(),u:u.n,ph:byId(pid).name,t:rv.t,why:r.value})", "u.rr=u.rr||{};u.rr[r.value]=(u.rr[r.value]||0)+1")

# admin tabs: Users first, no Reports tab
rep("const tabs=[['posts','Front page'],['users','Users'],['reports','Reports ('+REPORTS.length+')'],['log','Log']];",
    "const tabs=[['users','Users ('+admList().F.attention.n+')'],['posts','Front page'],['log','Log']];")

# users body: attention list
users_block = r"""if(S.admTab==='users'){const {F}=admList();body='<input class="field" id="aq" placeholder="Find any user by name..." value="'+esc(S.aq)+'" autocomplete="off" style="margin-bottom:12px">'
  +'<div class="chips" id="achips">'+[['attention','Needs attention'],['flagged','Flagged'],['reported','Reported'],['warned','Warned'],['banned','Banned']].map(([k,l])=>'<button class="chip '+(S.af===k&&S.aq.trim().length<2?'on':'')+'" data-a="afilter" data-v="'+k+'">'+l+' ('+F[k].n+')</button>').join('')+'</div>'
  +'<div class="card tblwrap"><table class="tbl"><thead><tr><th>User</th><th>Why they are here</th><th title="swearing / links / reports">Strikes</th><th>Actions</th></tr></thead><tbody id="ubody">'+admRows()+'</tbody></table></div>'
  +'<p style="color:var(--muted);font-size:13px;margin-top:10px">Only people who are flagged, reported or warned are listed. Search finds anyone. You never see review text here. Flags happen automatically at 3 swearing attempts, 2 link attempts or 3 reports, and never ban by themselves. Bans are permanent; IPs are stored only as a salted hash. Warnings are shown to the user.</p>'}"""
rx(r"if\(S\.admTab==='users'\)body=.*?\n if\(S\.admTab==='reports'\)body=.*?\n if\(S\.admTab==='log'\)", users_block + "\n if(S.admTab==='log')")

# helper functions before vAdmin
helpers = r"""function admList(){const q=S.aq.trim().replace(/^@/,'').toLowerCase();
 const fl={attention:u=>u.st!=='bn'&&(u.st==='fl'||u.rp>0||u.w>0),flagged:u=>u.st==='fl',reported:u=>u.rp>0&&u.st!=='bn',warned:u=>u.w>0&&u.st!=='bn',banned:u=>u.st==='bn'};
 const F={};Object.keys(fl).forEach(k=>F[k]={n:USERS.filter(fl[k]).length});
 const rows=q.length>=2?USERS.filter(u=>u.n.toLowerCase().startsWith(q)):USERS.filter(fl[S.af]);return {rows,F}}
function admRows(){const {rows}=admList();if(!rows.length)return '<tr><td colspan="4" style="color:var(--muted);padding:22px">'+(S.aq.trim().length>=2?'No user with that name.':'Nobody here. Nice and quiet.')+'</td></tr>';
 return rows.map(u=>{const why=[];if(u.st==='bn')why.push('<span class="st bn">Banned</span>');if(u.st==='fl')why.push('<span class="st fl">Flagged</span>');
  if(u.rp)why.push('<span class="st fl">Reported x'+u.rp+'</span>');if(u.w)why.push('<span class="st" style="background:var(--chip)">Warned x'+u.w+'</span>');if(!why.length)why.push('<span class="st ok">Clean</span>');
  const bd=Object.entries(u.rr||{}).map(([k,v])=>k.toLowerCase()+' '+v).join(' · ');
  const acts=u.st==='bn'?'<button class="btn sm ghost" data-a="unban" data-id="'+u.id+'">Unban</button>':'<button class="btn sm ghost" data-a="warn" data-id="'+u.id+'">Warn</button><button class="btn sm ghost" data-a="flag" data-id="'+u.id+'">'+(u.st==='fl'?'Unflag':'Flag')+'</button>'+(u.rp?'<button class="btn sm ghost" data-a="dismissrep" data-id="'+u.id+'">Dismiss reports</button>':'')+'<button class="btn sm danger" data-a="ban" data-id="'+u.id+'">Ban</button>';
  return '<tr><td><b>'+esc(u.n)+'</b><div style="color:var(--muted);font-size:12px">'+esc(u.e)+'</div></td><td><div class="row" style="gap:6px">'+why.join('')+'</div>'+(bd?'<div style="color:var(--muted);font-size:12px;margin-top:4px">reports: '+esc(bd)+'</div>':'')+(u.note?'<div style="color:var(--muted);font-size:12px;margin-top:2px">note: '+esc(u.note)+'</div>':'')+'</td><td title="swearing / links / reports">'+u.sw+' / '+u.lk+' / '+u.rp+'</td><td><div class="row" style="gap:6px">'+acts+'</div></td></tr>'}).join('')}
function vAdmin(){"""
rep("function vAdmin(){", helpers)

# events: filters, search box, dismiss reports; remove the old review-report handler
rep(" if(a==='atab'){S.admTab=v;return render()}",
    " if(a==='atab'){S.admTab=v;return render()}\n if(a==='afilter'){S.af=v;S.aq='';return render()}")
rx(r" if\(a==='dismissr'\|\|a==='delr'\)\{.*?\}\n",
   " if(a==='dismissrep'){u.rp=0;u.rr={};LOG.unshift('Admin dismissed reports on '+u.n);return render()}\n")
rep("document.addEventListener('input',e=>{if(e.target.id==='q'){",
    "document.addEventListener('input',e=>{if(e.target.id==='aq'){S.aq=e.target.value;$('#ubody').innerHTML=admRows();document.querySelectorAll('#achips .chip').forEach(c=>c.classList.toggle('on',c.dataset.v===S.af&&S.aq.trim().length<2));return}\n if(e.target.id==='q'){")

open(p, 'w', encoding='utf8').write(t)
s = re.search(r'<script>(.*)</script>', t, re.S).group(1)
open('spike/mock.js', 'w', encoding='utf8').write(s)
print('patched')
