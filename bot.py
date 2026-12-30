import os, json, time, sqlite3, re, logging, urllib.request, urllib.error, hashlib
from urllib.parse import urlparse
TOKEN=os.environ.get('BOT_TOKEN','').strip()
OWNER=int(os.environ.get('OWNER_ID','8350956429'))
DB=os.environ.get('DB_PATH','bot.db')
logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
if not TOKEN: raise SystemExit('Set BOT_TOKEN environment variable first.')
conn=sqlite3.connect(DB); conn.row_factory=sqlite3.Row
conn.executescript('''PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, tg TEXT DEFAULT '', website TEXT, status TEXT DEFAULT 'new', ref INTEGER, banned INTEGER DEFAULT 0);
CREATE UNIQUE INDEX IF NOT EXISTS unique_website ON users(website COLLATE NOCASE) WHERE website IS NOT NULL;
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY, action TEXT, data TEXT);
CREATE TABLE IF NOT EXISTS support(admin_msg INTEGER PRIMARY KEY, user_id INTEGER);
CREATE TABLE IF NOT EXISTS support_sessions(user_id INTEGER PRIMARY KEY, sent INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS setting_entities(key TEXT PRIMARY KEY, entities TEXT NOT NULL);
'''); conn.commit()
def sql(q,args=()):
 c=conn.execute(q,args); conn.commit(); return c
def one(q,args=()): return sql(q,args).fetchone()
def get(k,default=''): 
 r=one('SELECT value FROM settings WHERE key=?',(k,)); return r['value'] if r else default
def put(k,v): sql('INSERT OR REPLACE INTO settings VALUES(?,?)',(k,str(v)))
def state(uid,action='',data=''): sql('INSERT OR REPLACE INTO state VALUES(?,?,?)',(uid,action,str(data)))
def st(uid): return one('SELECT * FROM state WHERE id=?',(uid,))
def api(method,**kw):
 req=urllib.request.Request('https://api.telegram.org/bot'+TOKEN+'/'+method,json.dumps(kw).encode(),{'Content-Type':'application/json'})
 try:
  with urllib.request.urlopen(req,timeout=65) as r: out=json.load(r)
 except urllib.error.HTTPError as e:
  try: msg=json.load(e).get('description','API error')
  except Exception: msg='API error'
  raise RuntimeError(msg) from None
 if not out.get('ok'): raise RuntimeError(out.get('description','API error'))
 return out['result']
def send(uid,text,markup=None,entities=None):
 kw={'chat_id':uid,'text':text}
 if markup: kw['reply_markup']=markup
 if entities: kw['entities']=entities
 return api('sendMessage',**kw)
def send_setting(uid,key,markup=None):
 r=one('SELECT entities FROM setting_entities WHERE key=?',(key,))
 return send(uid,setting(key),markup,json.loads(r['entities']) if r else None)
def support_session(uid): return one('SELECT * FROM support_sessions WHERE user_id=?',(uid,))
def support_keyboard():
 return {'keyboard':[[styled({'text':get('name_endsupport','🔚 END Live')},'endsupport')]],'resize_keyboard':True,'is_persistent':True}
def end_support(uid):
 sql('DELETE FROM support_sessions WHERE user_id=?',(uid,)); state(uid)
 send(uid,'✅ Live Support শেষ হয়েছে।',menu())

def safe(uid,text,markup=None):
 try: return send(uid,text,markup)
 except Exception as e: logging.warning('send failed: %s',e)
def inline(rows): return {'inline_keyboard':rows}
def btn(t,cb): return {'text':t,'callback_data':cb}
def styled(button,key):
 icon=get('emoji_'+key,'')
 if icon: button['icon_custom_emoji_id']=icon
 style=get('color_'+key,'default')
 if style!='default': button['style']=style
 return button
def menu():
 rows=[]
 for k in ('support','channel','redeem'):
  b={'text':get('name_'+k,{'support':'🛠 Live Support','channel':'📢 Official Channel','redeem':'🎁 Redeem Code'}[k])}
  style=get('color_'+k,'default')
  if style!='default': b['style']=style
  icon=get('emoji_'+k,'')
  if icon: b['icon_custom_emoji_id']=icon
  rows.append([b])
 return {'keyboard':rows,'resize_keyboard':True,'is_persistent':True}
def main(uid): send_setting(uid,'main',menu()) if get('main') else send(uid,'🏠 Main Menu — একটি অপশন বেছে নিন।',menu())
def welcome(uid):
 url=get('url',''); rows=[]
 if url: rows=[[styled({'text':get('name_create','🌐 Create Account'),'url':url},'create')]]
 send(uid,get('welcome','👋 স্বাগতম!\nপ্রথমে ওয়েবসাইটে অ্যাকাউন্ট তৈরি করুন। তারপর ওয়েবসাইটের ইউজারনেম এখানে পাঠান। অ্যাডমিন অনুমোদন দিলে বট ব্যবহার করতে পারবেন।'),inline(rows) if rows else None, json.loads(one('SELECT entities FROM setting_entities WHERE key=?',('welcome',))['entities']) if one('SELECT entities FROM setting_entities WHERE key=?',('welcome',)) else None)
def user(uid): return one('SELECT * FROM users WHERE id=?',(uid,))
def count(uid): return one("SELECT COUNT(*) n FROM users WHERE ref=? AND status='approved' AND banned=0",(uid,))['n']
def admin(): return inline([[btn('📝 Welcome / Messages','a:messages'),btn('🔘 Button Management','a:buttons')],[btn('🎁 Redeem Management','a:redeem'),btn('📢 Broadcast','a:broadcast')],[btn('🛠 Support Message','a:edit:supportmsg'),btn('📢 Official Channel','a:channel')],[btn('📋 Pending Verification','a:pending'),btn('📊 Statistics','a:stats')],[btn('🚫 Ban / Unban','a:ban')]])
labels={'welcome':'Welcome message','url':'Website URL','pending':'Processing message','approved':'Approved message','rejected':'Rejected message','main':'Main menu message','supportmsg':'Live support message','channelmsg':'Official channel message','channelurl':'Channel URL','redeemmsg':'Redeem message','code':'Redeem code','target':'Referral target'}
def setting(k): return get(k,{'pending':'Please wait। আপনার ইউজারনেমটি জমা দেওয়া হয়েছে, অনুমোদনের জন্য অপেক্ষা করুন।','approved':'✅ আপনার অ্যাকাউন্ট অনুমোদিত হয়েছে।','rejected':'❌ ইউজারনেম অনুমোদিত হয়নি। আবার সঠিক ইউজারনেম পাঠান।','supportmsg':'🛠 Live Support\nআপনার কী সমস্যা হচ্ছে? মেসেজে জানান। আমরা আপনাকে সহায়তা করব।','channelmsg':'📢 আমাদের অফিসিয়াল চ্যানেলে জয়েন করুন।','redeemmsg':'🎁 Redeem Code','target':'10'}.get(k,''))
def editmenu(keys): return inline([[btn(labels[k], 'a:edit:'+k)] for k in keys]+[[btn('⬅ Admin','a:home')]])
def showadmin(uid): send(uid,'⚙️ Admin Panel',admin())
def isurl(s):
 p=urlparse(s); return p.scheme in ('https','http') and bool(p.netloc)
def fingerprint(name): return hashlib.sha256(name.encode()).hexdigest()[:12]
def submit(uid,name):
 if not re.fullmatch(r'[A-Za-z0-9_.@-]{2,100}',name): return send(uid,'সঠিক ওয়েবসাইট ইউজারনেম পাঠান।')
 name=name.lstrip('@').lower()
 if not name: return send(uid,'সঠিক ইউজারনেম পাঠান।')
 r=one('SELECT id FROM users WHERE website=? COLLATE NOCASE',(name,))
 if r: return send(uid,'❌ This username is already in use.')
 sql("UPDATE users SET website=?,status='pending' WHERE id=?",(name,uid)); send_setting(uid,'pending')
 safe(OWNER,f'📋 Verification request\nTelegram ID: {uid}\nTelegram: @{user(uid)["tg"] or "—"}\nWebsite: {name}\nReferrer: {user(uid)["ref"] or "—"}',inline([[btn('🟢 Approve',f'v:yes:{uid}:{fingerprint(name)}'),btn('🔴 Reject',f'v:no:{uid}:{fingerprint(name)}')]]))
def verify(uid,yes):
 u=user(uid)
 if not u or u['status']!='pending': return 'Already processed'
 if yes:
  sql("UPDATE users SET status='approved' WHERE id=?",(uid,)); send_setting(uid,'approved'); main(uid)
 else:
  sql("UPDATE users SET status='rejected',website=NULL WHERE id=?",(uid,)); send_setting(uid,'rejected')
 return 'Approved' if yes else 'Rejected'
def cb(c):
 uid=c['from']['id']; data=c.get('data',''); mid=c.get('message',{}).get('message_id')
 try: api('answerCallbackQuery',callback_query_id=c['id'])
 except Exception: pass
 if uid!=OWNER: return
 parts=data.split(':');
 if parts[0]=='v':
  target=user(int(parts[2]));
  if not target or not target['website'] or len(parts)<4 or fingerprint(target['website'])!=parts[3]: return send(uid,'Request expired')
  result=verify(int(parts[2]),parts[1]=='yes'); send(uid,result); return
 if parts[0]=='b':
  target=int(parts[2]); u=user(target)
  if u and target!=OWNER:
   sql('UPDATE users SET banned=? WHERE id=?',(1 if parts[1]=='ban' else 0,target)); send(uid,'Updated')
  return
 if parts[0]!='a': return
 a=parts[1]; state(uid)
 if a=='home': return showadmin(uid)
 if a=='messages': return send(uid,'📝 Messages',editmenu(['welcome','url','pending','approved','rejected','main']))
 if a=='channel': return send(uid,'📢 Official Channel',editmenu(['channelmsg','channelurl']))
 if a=='redeem': return send(uid,'🎁 Redeem Management',editmenu(['target','code','redeemmsg']))
 if a=='edit':
  k=parts[2]; state(uid,'edit',k); return send(uid,f'{labels[k]}\nCurrent: {setting(k) or "—"}\nনতুন লেখা পাঠান। /cancel')
 if a=='buttons':
  return send(uid,'🔘 Button Management',inline([[btn(get('name_'+k,{'support':'Live Support','channel':'Official Channel','redeem':'Redeem Code','create':'Create Account','join':'Join Channel','copy':'Copy Redeem Code','endsupport':'END Live'}[k]),'a:button:'+k)] for k in ['support','channel','redeem','create','join','copy','endsupport']]+[[btn('⬅ Admin','a:home')]]))
 if a=='button':
  k=parts[2]; return send(uid,'Button settings',inline([[btn('✨ Set Premium Emoji','a:emoji:'+k),btn('🗑 Remove Emoji','a:noemoji:'+k)],[btn('✏️ Rename','a:rename:'+k)],[btn('🔵 Primary','a:color:'+k+':primary'),btn('🟢 Success','a:color:'+k+':success')],[btn('🔴 Danger','a:color:'+k+':danger'),btn('⚪ Default','a:color:'+k+':default')],[btn('⬅ Buttons','a:buttons')]]))
 if a=='emoji':
  state(uid,'emoji',parts[2]); return send(uid,'একটি Premium Custom Emoji পাঠান অথবা তার numeric custom emoji ID পাঠান। /cancel')
 if a=='noemoji':
  put('emoji_'+parts[2],''); return send(uid,'Emoji removed',admin())
 if a=='rename': state(uid,'rename',parts[2]); return send(uid,'নতুন বাটনের নাম পাঠান। /cancel')
 if a=='color': put('color_'+parts[2],parts[3]); return send(uid,'Color updated',admin())
 if a=='broadcast': state(uid,'broadcast'); return send(uid,'সব ইউজারকে পাঠানোর মেসেজ পাঠান। /cancel')
 if a=='stats':
  n=lambda q: one('SELECT COUNT(*) n FROM users '+q)['n']
  vals=[n(''),n("WHERE status='approved'"),n("WHERE status='pending'"),n('WHERE banned=1'),n("WHERE status='approved' AND ref IS NOT NULL")]
  return send(uid,'📊 Total: %s\nVerified: %s\nPending: %s\nBanned: %s\nApproved referrals: %s'%tuple(vals),admin())
 if a=='pending':
  page=int(parts[2]) if len(parts)>2 else 0
  rows=sql("SELECT * FROM users WHERE status='pending' ORDER BY id LIMIT 50 OFFSET ?",(page*50,)).fetchall()
  if not rows: return send(uid,'No pending users',admin())
  for u in rows: send(uid,f'ID: {u["id"]}\nTelegram: @{u["tg"] or "—"}\nWebsite: {u["website"]}\nReferrer: {u["ref"] or "—"}',inline([[btn('Approve',f'v:yes:{u["id"]}:{fingerprint(u["website"])}'),btn('Reject',f'v:no:{u["id"]}:{fingerprint(u["website"])}')]]))
  return send(uid,'Pending page '+str(page+1),inline([[btn('⬅ Previous',f'a:pending:{max(0,page-1)}'),btn('Next ➡',f'a:pending:{page+1}')],[btn('Admin','a:home')]]))
 if a=='ban':
  return send(uid,'🚫 Ban / Unban',inline([[btn('Find user by ID','a:find')],[btn('Banned users','a:banned')],[btn('⬅ Admin','a:home')]]))
 if a=='find': state(uid,'find'); return send(uid,'Telegram ID পাঠান। /cancel')
 if a=='banned':
  page=int(parts[2]) if len(parts)>2 else 0
  rows=sql('SELECT * FROM users WHERE banned=1 ORDER BY id LIMIT 50 OFFSET ?',(page*50,)).fetchall()
  for u in rows: send(uid,f'ID: {u["id"]}\n@{u["tg"] or "—"}\nWebsite: {u["website"] or "—"}',inline([[btn('Unban',f'b:unban:{u["id"]}')]]))
  if not rows: return send(uid,'No banned users on this page',inline([[btn('Previous',f'a:banned:{max(0,page-1)}'),btn('Admin','a:home')]]))
  return send(uid,'Banned page '+str(page+1),inline([[btn('Previous',f'a:banned:{max(0,page-1)}'),btn('Next',f'a:banned:{page+1}')],[btn('Admin','a:home')]]))
def handle(m):
 if m.get('chat',{}).get('type')!='private': return
 uid=m['from']['id']; tg=m['from'].get('username',''); text=m.get('text',''); mid=m['message_id']
 if not user(uid):
  ref=None
  if text.startswith('/start '):
   try:
    candidate=int(text.split(maxsplit=1)[1]); u=user(candidate)
    if candidate!=uid and u and u['status']=='approved' and not u['banned']: ref=candidate
   except ValueError: pass
  sql('INSERT INTO users(id,tg,ref) VALUES(?,?,?)',(uid,tg,ref))
 else: sql('UPDATE users SET tg=? WHERE id=?',(tg,uid))
 u=user(uid)
 if u['banned']: return send(uid,'🚫 আপনার অ্যাকাউন্ট ব্যান করা হয়েছে।')
 if uid==OWNER:
  if text in ('/admin','/panel'): state(uid); return showadmin(uid)
  if text=='/cancel': state(uid); return showadmin(uid)
  reply=m.get('reply_to_message',{}).get('message_id')
  if reply:
   s=one('SELECT user_id FROM support WHERE admin_msg=?',(reply,))
   if s:
    api('copyMessage',chat_id=s['user_id'],from_chat_id=uid,message_id=mid); sql('UPDATE support_sessions SET sent=0 WHERE user_id=?',(s['user_id'],)); return send(uid,'Reply sent')
  s=st(uid)
  if s and s['action']:
   a,k=s['action'],s['data']
   if a=='broadcast':
    if text=='/cancel': return
    total=0; failed=0
    for r in sql('SELECT id FROM users WHERE banned=0').fetchall():
     try: api('copyMessage',chat_id=r['id'],from_chat_id=uid,message_id=mid); total+=1
     except Exception: failed+=1
     time.sleep(.05)
    state(uid); return send(uid,f'Broadcast: {total} sent, {failed} failed',admin())
   if a=='edit':
    if not text: return send(uid,'Text পাঠান।')
    if k in ('url','channelurl') and not isurl(text): return send(uid,'Valid https:// URL পাঠান।')
    if k=='target' and (not text.isdigit() or not 1<=int(text)<=100000): return send(uid,'১ বা তার বেশি সংখ্যা পাঠান।')
    put(k,text)
    sql('DELETE FROM setting_entities WHERE key=?',(k,))
    if k not in ('url','channelurl','target','code') and m.get('entities'):
     sql('INSERT OR REPLACE INTO setting_entities VALUES(?,?)',(k,json.dumps(m['entities'],ensure_ascii=False)))
    state(uid); return send(uid,'✅ Updated',admin())
   if a=='emoji':
    ids=[e.get('custom_emoji_id','') for e in m.get('entities',[]) if e.get('type')=='custom_emoji']
    eid=ids[0] if len(ids)==1 else text
    if not eid.isdigit(): return send(uid,'একটি Premium Emoji অথবা numeric ID পাঠান।')
    try:
     if not api('getCustomEmojiStickers',custom_emoji_ids=[eid]): return send(uid,'Emoji ID পাওয়া যায়নি।')
    except Exception: return send(uid,'Emoji ID যাচাই করা যায়নি। আবার চেষ্টা করুন।')
    put('emoji_'+k,eid); state(uid); return send(uid,'✅ Premium emoji updated',admin())
   if a=='rename':
    if not text or len(text)>64: return send(uid,'১–৬৪ অক্ষরের নাম পাঠান।')
    put('name_'+k,text); state(uid); return send(uid,'✅ Updated',admin())
   if a=='find':
    if not text.isdigit(): return send(uid,'Telegram ID পাঠান।')
    t=user(int(text)); state(uid)
    if not t: return send(uid,'User not found',admin())
    return send(uid,f'ID: {t["id"]}\nTelegram: @{t["tg"] or "—"}\nWebsite: {t["website"] or "—"}',inline([[btn('Ban',f'b:ban:{t["id"]}'),btn('Unban',f'b:unban:{t["id"]}')]]))
 session=support_session(uid)
 if session:
  if text==get('name_endsupport','🔚 END Live'):
   return end_support(uid)
  if text.startswith('/') or text in (get('name_support','🛠 Live Support'),get('name_channel','📢 Official Channel'),get('name_redeem','🎁 Redeem Code')):
   return send(uid,'আগে 🔚 END Live চাপ দিয়ে সাপোর্ট শেষ করুন।',support_keyboard())
  if session['sent']>=10:
   return send(uid,'⚠️ আপনি সর্বোচ্চ ১০টি মেসেজ পাঠিয়েছেন। সাপোর্টের উত্তরের জন্য অপেক্ষা করুন।',support_keyboard())
  try:
   r=api('copyMessage',chat_id=OWNER,from_chat_id=uid,message_id=mid)
   sql('INSERT OR REPLACE INTO support VALUES(?,?)',(r['message_id'],uid))
   sql('UPDATE support_sessions SET sent=sent+1 WHERE user_id=?',(uid,))
   return send(uid,'✅ আপনার মেসেজ সাপোর্টে পাঠানো হয়েছে।',support_keyboard())
  except Exception as e:
   logging.warning('Support copy failed: %s',e); return send(uid,'মেসেজ পাঠানো যায়নি। আবার চেষ্টা করুন।',support_keyboard())
 if text.startswith('/start'):
  if u['status']=='approved': return main(uid)
  if u['status']=='pending': return send_setting(uid,'pending')
  return welcome(uid)
 if u['status']=='pending': return send_setting(uid,'pending')
 if u['status']!='approved':
  if text and not text.startswith('/'): return submit(uid,text)
  return welcome(uid)
 s=st(uid)
 if text==get('name_support','🛠 Live Support'):
  sql('INSERT OR IGNORE INTO support_sessions(user_id,sent) VALUES(?,0)',(uid,)); state(uid,'support'); return send_setting(uid,'supportmsg',support_keyboard())
 if text==get('name_channel','📢 Official Channel'):
  state(uid); url=get('channelurl'); rows=[[styled({'text':get('name_join','🔗 Join Channel'),'url':url},'join')]] if url else []
  return send_setting(uid,'channelmsg',inline(rows) if rows else None)
 if text==get('name_redeem','🎁 Redeem Code'):
  state(uid); n=count(uid); target=int(setting('target')); me=api('getMe')['username']; link=f'https://t.me/{me}?start={uid}'
  send_setting(uid,'redeemmsg'); msg=f'Approved referrals: {n}/{target}\nReferral link: {link}'
  code=get('code')
  if n>=target and code:
   return send(uid,msg+'\n🎁 আপনার রিডিম কোড:',inline([[{**styled({'text':get('name_copy','📋 Copy Redeem Code'),'copy_text':{'text':code}},'copy')}]]))
  return send(uid,msg+'\n🔒 Code locked' if n<target else msg+'\nকোড এখনো সেট করা হয়নি।')
 if s and s['action']=='support':
  r=api('copyMessage',chat_id=OWNER,from_chat_id=uid,message_id=mid)
  sql('INSERT OR REPLACE INTO support VALUES(?,?)',(r['message_id'],uid)); return send(uid,'✅ আপনার মেসেজ সাপোর্টে পাঠানো হয়েছে।')
 return main(uid)
def run():
 try: api('deleteWebhook',drop_pending_updates=False)
 except Exception as e: logging.warning('Webhook: %s',e)
 me=api('getMe'); logging.info('Bot @%s started',me['username']); offset=0
 while True:
  try:
   updates=api('getUpdates',offset=offset,timeout=50,allowed_updates=['message','callback_query'])
   for upd in updates:
    try:
     if 'message' in upd: handle(upd['message'])
     elif 'callback_query' in upd: cb(upd['callback_query'])
    except Exception: logging.exception('Update failed')
    offset=upd['update_id']+1
  except Exception as e: logging.warning('Polling error: %s',e); time.sleep(3)
if __name__=='__main__': run()
