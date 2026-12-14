"""Integration checks against a LOCAL Wrangler instance with a disposable database."""
import json, secrets, urllib.request, urllib.error
BASE='http://127.0.0.1:8065'
def call(body=None,cookie='',origin=BASE,expected=200,path=""):
 req=urllib.request.Request(BASE+'/api/collection'+path,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json','Origin':origin,'Cookie':cookie})
 try:r=urllib.request.urlopen(req)
 except urllib.error.HTTPError as e:r=e
 data=json.loads(r.read());assert r.status==expected,(r.status,data,expected)
 assert 'no-store' in r.headers['cache-control']
 return data,r.headers.get('Set-Cookie','').split(';')[0]
policy={'accept_terms':True,'terms_version':'2026-12-11','consent_version':'2026-12-11'}
uid=secrets.token_hex(4);password='Local-test-only!'+secrets.token_hex(8)
a='qa_a_'+uid;b='qa_b_'+uid
assert call()[0]['user'] is None
call({'action':'signup','username':a,'password':password},origin='https://elsewhere.example',expected=403)
call({'action':'signup','username':a,'password':password},expected=400)
call({'action':'signup','username':a,'password':password,**policy,'accept_terms':'true'},expected=400)
call({'action':'signup','username':a,'password':password,**policy,'terms_version':'old'},expected=400)
call({'action':'signup','username':a,'password':password,**policy,'email_opt_in':True},expected=400)
u,ca=call({'action':'signup','username':a,'password':password,**policy,'email':'qa@example.invalid','email_opt_in':True});recovery=u['recovery']
_,cb=call({'action':'signup','username':b,'password':password,**policy})
assert call(cookie=cb)[0]['preferences']['email_opt_in'] is False
assert call(cookie=ca)[0]['preferences']['email_opt_in'] is True
assert call(cookie=ca)[0]['preferences']['terms_version']==policy['terms_version']
knife={'name':'Test gyuto','year':2026,'maker':'Nakagawa','sharpener':'Morihiro','steel':'Ginsan','length':210,'height':49,'taper_heel':3.1,'taper_mid':2,'taper_tip':0.6,'bevel':'Double','handle_type':'Octagonal wa','handle_material':'Ho wood','shape':'Gyuto'}
call({'action':'save','knife':knife},expected=401)
created,_=call({'action':'save','knife':knife},ca,expected=201);kid=created['id']
assert len(call(cookie=ca)[0]['knives'])==1
assert call(cookie=ca)[0]['knives'][0]['status']=='owned'
wish={**knife,'catalogue_id':'takamura-vg10-gyuto-210','name':'Private wish','status':'wishlist','year':'','product_url':'https://example.com/knife'}
w,_=call({'action':'save','knife':wish},ca,expected=201);wid=w['id']
assert len(call(cookie=ca)[0]['knives'])==2
linked=next(k for k in call(cookie=ca)[0]['knives'] if k['id']==wid)
assert linked['catalogue_id']=='takamura-vg10-gyuto-210' and linked['length']==210
call({'action':'save','knife':{**wish,'catalogue_id':'invented-id'}},ca,expected=400)
call({'action':'save','knife':{**wish,'catalogue_id':[]}},ca,expected=400)
call({'action':'save','knife':{**wish,'status':'anything'}},ca,expected=400)
call({'action':'save','knife':{**wish,'product_url':'javascript:alert(1)'}},ca,expected=400)
call({'action':'save','id':wid,'knife':wish},cb,expected=404)
call({'action':'delete','id':wid},cb,expected=404)
assert call(cookie=cb)[0]['knives']==[]
call(path='?user='+a,expected=404)
call({'action':'visibility','is_public':True},ca)
public=call(path='?user='+a)[0]
assert public['public_view'] and public['user']['is_public']
assert len(public['knives'])==1 and public['knives'][0]['name']==knife['name']
assert 'Private wish' not in json.dumps(public) and 'qa@example.invalid' not in json.dumps(public) and 'preferences' not in public
call({'action':'save','id':wid,'knife':{**wish,'status':'owned','year':2026}},ca)
assert len(call(path='?user='+a)[0]['knives'])==2
assert next(k for k in call(path='?user='+a)[0]['knives'] if k['id']==wid)['catalogue_id']==wish['catalogue_id']
call({'action':'save','id':wid,'knife':wish},ca)
assert len(call(path='?user='+a)[0]['knives'])==1
assert set(public['user'])=={'username','is_public'}
assert not any(key in json.dumps(public) for key in ['password_hash','recovery_hash','token_hash'])
call({'action':'preferences','email':'new@example.invalid','email_opt_in':True,'consent_version':'old'},ca,expected=400)
call({'action':'preferences','email':'bad email','email_opt_in':False},ca,expected=400)
call({'action':'preferences','email':'','email_opt_in':True,'consent_version':policy['consent_version']},ca,expected=400)
call({'action':'preferences','email':'qa@example.invalid','email_opt_in':False},ca)
assert call(cookie=ca)[0]['preferences']['email_opt_in'] is False
assert call(cookie=ca)[0]['preferences']['consent_at'] is None
call({'action':'preferences','email':'new@example.invalid','email_opt_in':True,'consent_version':policy['consent_version']},ca)
assert call(cookie=ca)[0]['preferences']['email']=='new@example.invalid'
assert call(cookie=cb)[0]['preferences']['email']==''
call({'action':'preferences','email':'','email_opt_in':False},ca)
assert call(cookie=ca)[0]['preferences']['email']==''
call({'action':'visibility','is_public':False},ca)
call(path='?user='+a,expected=404)
call({'action':'save','id':kid,'knife':knife},cb,expected=404)
call({'action':'delete','id':kid},cb,expected=404)
call({'action':'save','knife':{**knife,'length':-1}},ca,expected=400)
call({'action':'save','knife':{**knife,'year':2026.5}},ca,expected=400)
call({'action':'save','id':kid,'knife':{**knife,'length':215}},ca)
assert next(k for k in call(cookie=ca)[0]['knives'] if k['id']==kid)['length']==215
call({'action':'login','username':a,'password':'WrongPassword123!'},expected=401)
newpass=password+'new';recovered,ca2=call({'action':'recover','username':a,'password':newpass,'recovery':recovery})
assert call(cookie=ca)[0]['user'] is None
call({'action':'recover','username':a,'password':newpass,'recovery':recovery},expected=401)
call({'action':'logout'},ca2)
assert call(cookie=ca2)[0]['user'] is None
_,ca3=call({'action':'login','username':a,'password':newpass})
assert next(k for k in call(cookie=ca3)[0]['knives'] if k['id']==kid)['height']==49
call({'action':'delete','id':kid},ca3)
call({'action':'delete','id':wid},ca3)
assert not call(cookie=ca3)[0]['knives']
call({'action':'delete-account','password':newpass},ca3)
call({'action':'delete-account','password':password},cb)
assert call(cookie=ca3)[0]['user'] is None
print('PASS: validated catalogue links and independent measurements, versioned terms, optional email consent and withdrawal, private wishlists, wishlist-to-owned moves, safe links, signup, sign-in, persistence, validation, account isolation, CSRF, recovery rotation, session revocation, public sharing and revocation, edit, removal and account deletion.')
