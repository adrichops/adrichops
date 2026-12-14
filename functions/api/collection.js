import catalogue from '../../data/knife-catalogue.json';
const catalogueIds=new Set(catalogue.entries.map(entry=>entry.id));
import { Buffer } from 'node:buffer';
import { scrypt, randomBytes, timingSafeEqual } from 'node:crypto';
// The Pages database binding can provision this feature without database-admin credentials.
// Idempotent DDL only: existing account and site records are never reset.
export const POLICY_VERSION = '2026-12-11';
let schemaReady=false;
async function ensureSchema(db) {
 // Cache completed setup only: Workers cannot share pending I/O across requests.
 if(schemaReady) return;
  await db.batch([
   db.prepare('CREATE TABLE IF NOT EXISTS collection_users (id TEXT PRIMARY KEY, username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, recovery_hash TEXT NOT NULL, created_at INTEGER NOT NULL, is_public INTEGER NOT NULL DEFAULT 0 CHECK (is_public IN (0,1)))'),
   db.prepare('CREATE TABLE IF NOT EXISTS collection_sessions (token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES collection_users(id) ON DELETE CASCADE, expires_at INTEGER NOT NULL)'),
   db.prepare('CREATE INDEX IF NOT EXISTS collection_sessions_user ON collection_sessions(user_id)'),
   db.prepare('CREATE TABLE IF NOT EXISTS collection_knives (id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES collection_users(id) ON DELETE CASCADE, details TEXT NOT NULL, created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL)'),
   db.prepare('CREATE INDEX IF NOT EXISTS collection_knives_user ON collection_knives(user_id)'),
   db.prepare("CREATE TABLE IF NOT EXISTS collection_preferences (user_id TEXT PRIMARY KEY REFERENCES collection_users(id) ON DELETE CASCADE, email TEXT NOT NULL DEFAULT '', email_opt_in INTEGER NOT NULL DEFAULT 0 CHECK (email_opt_in IN (0,1)), consent_version TEXT, consent_at INTEGER, terms_version TEXT, terms_at INTEGER, updated_at INTEGER NOT NULL)"),
   db.prepare('CREATE TABLE IF NOT EXISTS collection_email_choices (id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES collection_users(id) ON DELETE CASCADE, email TEXT NOT NULL, opted_in INTEGER NOT NULL CHECK (opted_in IN (0,1)), policy_version TEXT NOT NULL, recorded_at INTEGER NOT NULL)'),
   db.prepare('CREATE TABLE IF NOT EXISTS collection_limits (key TEXT PRIMARY KEY, count INTEGER NOT NULL, expires_at INTEGER NOT NULL)')
  ]);
  const columns=await db.prepare('PRAGMA table_info(collection_users)').all();
  if(!columns.results.some(c=>c.name==='is_public')) {
   try {await db.prepare('ALTER TABLE collection_users ADD COLUMN is_public INTEGER NOT NULL DEFAULT 0 CHECK (is_public IN (0,1))').run();}
   catch(error) {if(!String(error).includes('duplicate column')) throw error;}
  }
 schemaReady=true;
}
// OWASP scrypt profile: N=2^14, r=8, p=5; about 16 MiB per derivation.
const scryptOptions = {N:16384,r:8,p:5,maxmem:32*1024*1024};
const token = () => randomBytes(32).toString('hex');
const hash = async text => [...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(text)))].map(x=>x.toString(16).padStart(2,'0')).join('');
const derive = (password,salt) => new Promise((resolve,reject)=>scrypt(password,salt,32,scryptOptions,(err,key)=>err?reject(err):resolve(key)));
async function passwordHash(password) {const salt=randomBytes(16).toString('hex');return 'scrypt$16384$8$5$'+salt+'$'+(await derive(password,salt)).toString('hex');}
async function verify(password,stored) {
 const valid=/^scrypt\$16384\$8\$5\$[a-f0-9]{32}\$[a-f0-9]{64}$/.test(stored||'');
 const parts=valid?stored.split('$'):['scrypt','16384','8','5','0'.repeat(32),'0'.repeat(64)];
 const actual=await derive(password,parts[4]);return timingSafeEqual(actual,Buffer.from(parts[5],'hex')) && valid;
}
function reply(body,status=200,cookie) {return new Response(JSON.stringify(body),{status,headers:{'content-type':'application/json','cache-control':'private, no-store','x-content-type-options':'nosniff',...(cookie?{'set-cookie':cookie}:{})}});}
function cookie(value,age=2592000) {return `adrichops_session=${value}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=${age}`;}
function fail(message,status=400) {throw Object.assign(new Error(message),{status});}
async function limited(db,key,max,now) {
 const row=await db.prepare('INSERT INTO collection_limits (key,count,expires_at) VALUES (?,1,?) ON CONFLICT(key) DO UPDATE SET count=CASE WHEN expires_at<=? THEN 1 ELSE count+1 END, expires_at=CASE WHEN expires_at<=? THEN excluded.expires_at ELSE expires_at END RETURNING count').bind(key,now+900,now,now).first();
 if(row.count>max) fail('Too many attempts. Please try again in 15 minutes.',429);
}
function emailChoice(body) {
 if(typeof body.email!=='string' || typeof body.email_opt_in!=='boolean') fail('Check your email preferences.');
 const email=body.email.trim();
 if(email.length>254 || (email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email))) fail('Enter a valid email address or leave it blank.');
 if(body.email_opt_in && !email) fail('Add an email address to receive updates.');
 if(body.email_opt_in && body.consent_version!==POLICY_VERSION) fail('Please reload and review the email choice.');
 return {email,opted:body.email_opt_in?1:0};
}
export function validateKnife(input) {
 const out={};
 out.catalogue_id=input.catalogue_id??'';
 if(typeof out.catalogue_id!=='string'||(out.catalogue_id&&!catalogueIds.has(out.catalogue_id))) fail('Choose a listed catalogue entry or enter the knife manually.');
 out.status=input.status??'owned';if(!['owned','wishlist'].includes(out.status)) fail('Choose collection or wishlist.');
 out.product_url=(input.product_url??'');if(typeof out.product_url!=='string'||out.product_url.length>2000) fail('Use a link under 2,000 characters.');
 out.product_url=out.product_url.trim();
 if(out.product_url){try{const url=new URL(out.product_url);if(url.protocol!=='https:'||url.username||url.password) throw new Error();out.product_url=url.href;}catch{fail('Use a full https:// product link.');}}
 for(const name of ['name','shape','maker','sharpener','steel','handle_type','handle_material']) {
  if(input[name]!=null && typeof input[name]!=='string') fail('Invalid '+name);
  out[name]=(input[name] || '').trim();if(out[name].length>120) fail('Keep each description under 120 characters.');
 }
 if(!out.name) fail('Give this knife a name.');
 for(const [name,min,max,integer] of [['year',1800,new Date().getUTCFullYear(),true],['length',1,1000],['height',1,300],['taper_heel',0.1,30],['taper_mid',0.1,30],['taper_tip',0.1,30]]) {
  const value=input[name];out[name]=value==='' || value==null?null:Number(value);
  if(out[name]!==null && (typeof value==='boolean'||!Number.isFinite(out[name])||out[name]<min||out[name]>max||(integer&&!Number.isInteger(out[name])))) fail('Check the '+name.replaceAll('_',' ')+' measurement.');
 }
 out.bevel=input.bevel||'';if(!['','Single','Double'].includes(out.bevel)) fail('Choose single or double bevel.');
 return out;
}
export async function onRequest({request,env}) {
 try {
  if(!env.ADRICHOPS_DB) return reply({error:'Collections are temporarily unavailable.'},503);
  const db=env.ADRICHOPS_DB,now=Math.floor(Date.now()/1000),method=request.method,url=new URL(request.url);
  await ensureSchema(db);
  if(!['GET','POST'].includes(method)) return reply({error:'Method not allowed.'},405);
  let body={};
  if(method==='POST') {
   if(request.headers.get('origin')!==url.origin || request.headers.get('sec-fetch-site')==='cross-site') fail('Please use the form on Adrichops.',403);
   if(!(request.headers.get('content-type')||'').startsWith('application/json')) fail('JSON required.',415);
   if(Number(request.headers.get('content-length')||0)>12000) fail('Request too large.',413);
   const text=await request.text();if(text.length>12000) fail('Request too large.',413);
   try{body=JSON.parse(text);}catch{fail('Invalid request.');}
   if(!body || typeof body!=='object' || Array.isArray(body)) fail('Invalid request.');
   await limited(db,'ip:'+await hash(request.headers.get('cf-connecting-ip')||'local'),100,now);
  }
  const raw=request.headers.get('cookie')?.match(/(?:^|;\s*)adrichops_session=([a-f0-9]{64})(?:;|$)/)?.[1];
  const sessionHash=raw?await hash(raw):'';
  const user=sessionHash?await db.prepare('SELECT u.id,u.username,u.is_public FROM collection_users u JOIN collection_sessions s ON s.user_id=u.id WHERE s.token_hash=? AND s.expires_at>?').bind(sessionHash,now).first():null;
  if(method==='GET') {
   const requested=url.searchParams.get('user');
   if(requested!==null) {
    const owner=await db.prepare('SELECT id,username FROM collection_users WHERE username=? AND is_public=1').bind(requested.toLowerCase()).first();
    if(!owner) fail('This collection is private or unavailable.',404);
    const {results}=await db.prepare('SELECT id,details FROM collection_knives WHERE user_id=? ORDER BY created_at DESC,id').bind(owner.id).all();
    return reply({public_view:true,user:{username:owner.username,is_public:true},knives:results.map(k=>({id:k.id,status:'owned',...JSON.parse(k.details)})).filter(k=>k.status==='owned')});
   }
   if(!user) return reply({user:null,knives:[]});
   const {results}=await db.prepare('SELECT id,details,created_at,updated_at FROM collection_knives WHERE user_id=? ORDER BY created_at DESC,id').bind(user.id).all();
   const preferences=await db.prepare('SELECT email,email_opt_in,consent_version,consent_at,terms_version,terms_at FROM collection_preferences WHERE user_id=?').bind(user.id).first();
   return reply({user:{username:user.username,is_public:!!user.is_public},preferences:preferences?{...preferences,email_opt_in:!!preferences.email_opt_in}:{email:'',email_opt_in:false,terms_version:null},knives:results.map(k=>({id:k.id,status:'owned',...JSON.parse(k.details),created_at:k.created_at,updated_at:k.updated_at}))});
  }
  const action=body.action;
  if(['signup','login','recover'].includes(action)) {
   const username=String(body.username||'').trim().toLowerCase(),password=body.password;
   if(!/^[a-z0-9_]{3,30}$/.test(username)) fail('Use 3–30 letters, numbers or underscores for your username.');
   if(typeof password!=='string'||password.length<12||password.length>128) fail('Use a password with 12–128 characters.');
   await limited(db,'account:'+await hash(username),10,now);
   await limited(db,'auth:'+await hash(request.headers.get('cf-connecting-ip')||'local'),20,now);
   let account=await db.prepare('SELECT * FROM collection_users WHERE username=?').bind(username).first(),recovery;
   if(action==='signup') {
    if(body.accept_terms!==true || body.terms_version!==POLICY_VERSION) fail('Read and accept the account terms to create an account.');
    const choice=emailChoice({email:'',email_opt_in:false,...body});
    if(account) fail('That username is unavailable. Try another.');
    recovery=token();const password_hash=await passwordHash(password),recovery_hash=await hash(recovery),id=crypto.randomUUID();
    try{await db.batch([
     db.prepare('INSERT INTO collection_users (id,username,password_hash,recovery_hash,created_at) VALUES (?,?,?,?,?)').bind(id,username,password_hash,recovery_hash,now),
     db.prepare('INSERT INTO collection_preferences (user_id,email,email_opt_in,consent_version,consent_at,terms_version,terms_at,updated_at) VALUES (?,?,?,?,?,?,?,?)').bind(id,choice.email,choice.opted,choice.opted?POLICY_VERSION:null,choice.opted?now:null,POLICY_VERSION,now,now),
     db.prepare('INSERT INTO collection_email_choices (id,user_id,email,opted_in,policy_version,recorded_at) VALUES (?,?,?,?,?,?)').bind(crypto.randomUUID(),id,choice.email,choice.opted,POLICY_VERSION,now)
    ]);}catch(e){if(String(e).includes('UNIQUE')) fail('That username is unavailable. Try another.');throw e;}
    account={id,username};
   } else if(action==='login') {
    const valid=await verify(password,account?.password_hash);if(!account||!valid) fail('Username or password is incorrect.',401);
   } else {
    const recoveryHash=await hash(String(body.recovery||'').trim());
    if(!account||account.recovery_hash!==recoveryHash) fail('Username or recovery code is incorrect.',401);
    recovery=token();const replacement=await passwordHash(password);
    const changed=await db.prepare('UPDATE collection_users SET password_hash=?,recovery_hash=? WHERE id=? AND recovery_hash=?').bind(replacement,await hash(recovery),account.id,recoveryHash).run();
    if(changed.meta.changes!==1) fail('This recovery code has already been used.',401);
    await db.prepare('DELETE FROM collection_sessions WHERE user_id=?').bind(account.id).run();
   }
   const session=token();await db.batch([
    db.prepare('DELETE FROM collection_sessions WHERE expires_at<=?').bind(now),
    db.prepare('DELETE FROM collection_limits WHERE expires_at<=?').bind(now),
    db.prepare('INSERT INTO collection_sessions (token_hash,user_id,expires_at) VALUES (?,?,?)').bind(await hash(session),account.id,now+2592000)
   ]);
   return reply({user:{username:account.username},...(recovery?{recovery}:{} )},200,cookie(session));
  }
  if(!user) fail('Sign in to manage your collection.',401);
  if(action==='preferences') {
   const choice=emailChoice(body);
   const previous=await db.prepare('SELECT email,email_opt_in FROM collection_preferences WHERE user_id=?').bind(user.id).first();
   if(previous?.email===choice.email && previous.email_opt_in===choice.opted) return reply({ok:true});
   await db.batch([
    db.prepare('INSERT INTO collection_preferences (user_id,email,email_opt_in,consent_version,consent_at,updated_at) VALUES (?,?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET email=excluded.email,email_opt_in=excluded.email_opt_in,consent_version=excluded.consent_version,consent_at=excluded.consent_at,updated_at=excluded.updated_at').bind(user.id,choice.email,choice.opted,choice.opted?POLICY_VERSION:null,choice.opted?now:null,now),
    db.prepare('INSERT INTO collection_email_choices (id,user_id,email,opted_in,policy_version,recorded_at) VALUES (?,?,?,?,?,?)').bind(crypto.randomUUID(),user.id,choice.email,choice.opted,POLICY_VERSION,now)
   ]);
   return reply({ok:true});
  }
  if(action==='visibility') {
   if(typeof body.is_public!=='boolean') fail('Choose public or private.');
   await db.prepare('UPDATE collection_users SET is_public=? WHERE id=?').bind(body.is_public?1:0,user.id).run();
   return reply({ok:true,is_public:body.is_public});
  }
  if(action==='logout') {await db.prepare('DELETE FROM collection_sessions WHERE token_hash=?').bind(sessionHash).run();return reply({ok:true},200,cookie('',0));}
  if(action==='save') {
   const details=JSON.stringify(validateKnife(body.knife||{}));
   if(body.id) {
    const result=await db.prepare('UPDATE collection_knives SET details=?,updated_at=? WHERE id=? AND user_id=?').bind(details,now,String(body.id),user.id).run();
    if(!result.meta.changes) fail('Knife not found.',404);
    return reply({ok:true,id:body.id});
   }
   const id=crypto.randomUUID();
   const result=await db.prepare('INSERT INTO collection_knives (id,user_id,details,created_at,updated_at) SELECT ?,?,?,?,? WHERE (SELECT count(*) FROM collection_knives WHERE user_id=?)<500').bind(id,user.id,details,now,now,user.id).run();
   if(!result.meta.changes) fail('Your collection and wishlist have reached the 500-entry limit.');return reply({ok:true,id},201);
  }
  if(action==='delete') {const result=await db.prepare('DELETE FROM collection_knives WHERE id=? AND user_id=?').bind(String(body.id||''),user.id).run();if(!result.meta.changes) fail('Knife not found.',404);return reply({ok:true});}
  if(action==='delete-account') {
   const account=await db.prepare('SELECT password_hash FROM collection_users WHERE id=?').bind(user.id).first();
   if(typeof body.password!=='string'||body.password.length>128||!(await verify(body.password,account.password_hash))) fail('Password is incorrect.',401);
   await db.batch([db.prepare('DELETE FROM collection_email_choices WHERE user_id=?').bind(user.id),db.prepare('DELETE FROM collection_preferences WHERE user_id=?').bind(user.id),db.prepare('DELETE FROM collection_knives WHERE user_id=?').bind(user.id),db.prepare('DELETE FROM collection_sessions WHERE user_id=?').bind(user.id),db.prepare('DELETE FROM collection_users WHERE id=?').bind(user.id)]);
   return reply({ok:true},200,cookie('',0));
  }
  fail('Unknown action.');
 } catch(error) {if(error.status) return reply({error:error.message},error.status);console.error('Collection request failed:',error.name,error.message);return reply({error:'Could not save or load your collection. Please try again.'},503);}
}
