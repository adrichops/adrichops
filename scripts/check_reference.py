"""Check catalogue relationships and the public page/link migration."""
import json,re
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
root=Path(__file__).resolve().parents[1]
shapes=json.loads((root/'data/knife-shapes.json').read_text())
ids={k['id'] for k in shapes['shapes']}
assert len(ids)==len(shapes['shapes'])==14
assert len({k['path'] for k in shapes['shapes']})==len(ids), 'Each shape needs its own drawing'
for k in shapes['shapes']:
 assert set(k['related'])<=ids and k['id'] not in k['related']
 assert set(k['sourceIds'])<=set(shapes['sources'])
 assert (root/'knife-shapes'/k['id']/'index.html').exists()
class Links(HTMLParser):
 def handle_starttag(self,tag,attrs):
  attrs=dict(attrs)
  for name in ['href','src']:
   u=attrs.get(name,'');path=unquote(urlsplit(u).path)
   assert not re.search(r'(amazon\.|amzn\.to|[?&](tag|utm_source|ref)=)',u),u
   if not u.startswith('/') or u.startswith('//'):continue
   assert not re.match(r'^/(blog|tool-finder|kit-builder|reviews|guides|shops|recommendations)(/|\.)',path),path
   p=root/path.lstrip('/')
   if path.endswith('/'):p=p/'index.html'
   assert p.exists(),str(p)
files=list(root.glob('*.html'))
for directory in ['about','privacy','maker-map','knife-anatomy','knife-shapes']:files+=list((root/directory).rglob('*.html'))
for p in files: Links().feed(p.read_text())
for name in ['blog','tool-finder','kit-builder','posts','reviews','guides','recommendations','shops']:
 assert not (root/name).exists(),name
for name in ['products','finder','posts','kit-items']:
 assert not (root/'data'/f'{name}.json').exists(),name
for item in json.loads((root/'data/search.json').read_text())['entries']:
 assert item['route'].startswith(('/maker-map/','/knife-shapes/'))
print(f'PASS: {len(files)} HTML files, {len(ids)} shapes, internal links, references and retired outputs.')
