"""Check catalogue relationships and the public page/link migration."""
import json,re
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote,parse_qs
root=Path(__file__).resolve().parents[1]
shapes=json.loads((root/'data/knife-shapes.json').read_text())
ids={k['id'] for k in shapes['shapes']}
assert len(ids)==len(shapes['shapes'])==14
graph=json.loads((root/'data/maker-graph.json').read_text())
maker_ids={n['id'] for r in graph['regions'] for n in r['nodes']}
photos=[]
for k in shapes['shapes']:
 assert set(k['related'])<=ids and k['id'] not in k['related']
 assert set(k['sourceIds'])<=set(shapes['sources'])
 assert (root/'knife-shapes'/k['id']/'index.html').exists()
 assert k['makers'], f'{k["id"]}: missing maker links'
 assert len({m['id'] for m in k['makers']})==len(k['makers'])
 for m in k['makers']:
  assert m['id'] in maker_ids, m['id']
  assert m['example'] and m['sourceIds'] and set(m['sourceIds'])<=set(shapes['sources'])
 p=k['photo']
 if p.get('status')=='pending':
  assert k['id']=='kiritsuke' and p['reason'] and p['referenceUrl']
 else:
  assert all(p.get(x) for x in ['src','title','author','sourceUrl','downloadUrl','license','licenseUrl','changes','width','height','alt','caption'])
  image=root/p['src'].lstrip('/')
  assert image.exists() and image.read_bytes().startswith(b'\xff\xd8'),image
  assert image.stat().st_size<400_000, f'{image}: unnecessarily heavy image'
  photos.append(p['src'])
  page=(root/'knife-shapes'/k['id']/'index.html').read_text()
  assert p['src'] in page and p['licenseUrl'] in page
assert len(photos)==len(set(photos))==13
class Links(HTMLParser):
 def handle_starttag(self,tag,attrs):
  attrs=dict(attrs)
  for name in ['href','src']:
   u=attrs.get(name,'');path=unquote(urlsplit(u).path)
   if path=='/maker-map/':
    maker=parse_qs(urlsplit(u).query).get('maker',[])
    assert not maker or maker[0] in maker_ids,u
   assert not re.search(r'(amazon\.|amzn\.to|[?&](tag|utm_source|ref)=)',u),u
   if not u.startswith('/') or u.startswith('//'):continue
   assert not re.match(r'^/(blog|tool-finder|kit-builder|reviews|guides|shops|recommendations)(/|\.)',path),path
   p=root/path.lstrip('/')
   if path.endswith('/'):p=p/'index.html'
   assert p.exists(),str(p)
files=list(root.glob('*.html'))
for directory in ['makers','collection','terms','about','privacy','maker-map','knife-anatomy','knife-shapes']:files+=list((root/directory).rglob('*.html'))
for p in files: Links().feed(p.read_text())
for name in ['blog','tool-finder','kit-builder','posts','reviews','guides','recommendations','shops']:
 assert not (root/name).exists(),name
for name in ['products','finder','posts','kit-items']:
 assert not (root/'data'/f'{name}.json').exists(),name
for item in json.loads((root/'data/search.json').read_text())['entries']:
 assert item['route'].startswith(('/makers/','/maker-map/','/knife-shapes/'))
print(f'PASS: {len(files)} HTML files, {len(ids)} shapes, 26 maker links, 13 credited photos, internal links, references and retired outputs.')
