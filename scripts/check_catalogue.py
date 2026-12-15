"""Check editorial evidence, exact variant references and generated profile coverage."""
import json,re
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
root=Path(__file__).resolve().parents[1]
g=json.loads((root/'data/maker-graph.json').read_text()); sources={s['id'] for s in g['sources']}
nodes={n['id'] for r in g['regions'] for n in r['nodes']}
profiles=json.loads((root/'data/maker-profiles.json').read_text())
catalogue=json.loads((root/'data/knife-catalogue.json').read_text())['entries']
assert len({k['id'] for k in catalogue})==len(catalogue)
for k in catalogue:
 assert re.fullmatch('[a-z0-9-]+',k['id']) and k['maker_id'] in nodes
 assert 1<=k['nominal_length']<=1000
 assert k['source']['checked'] and urlsplit(k['source']['url']).scheme=='https'
 assert not any(key in k for key in ['year','length','height','taper_heel','taper_mid','taper_tip']), 'Owner measurements must not be catalogue defaults'
 assert k['id'] in (root/'makers'/k['maker_id']/'index.html').read_text()
for id,p in profiles.items():
 assert id in nodes and p['gaps'] and p['checked']
 for item in [p,*p['timeline'],*p['notes'],*p.get('lines',[])]:assert item['sourceIds'] and set(item['sourceIds'])<=sources
 for line in p.get('lines',[]):assert all(line.get(k) for k in ['name','summary','lookFor'])
marks=json.loads((root/'data/maker-marks.json').read_text())
assert marks and set(marks)<=nodes
for id,m in marks.items():
 assert m['kind'] in {'name','brand','inscription'}
 assert re.fullmatch(r'[ぁ-ゖァ-ヺー一-龯々﨑・ ]{1,20}',m['text']),id
 assert urlsplit(m['source']).scheme=='https' and urlsplit(m['source']).hostname,id
 assert m['kind']!='inscription' or m.get('scope'),id
for id in nodes:
 page=(root/'makers'/id/'index.html').read_text()
 for fragment in ['maker-entry-identity','Why they matter','Lines to explore']: assert fragment in page,(id,fragment)
 art=marks.get(id,{}).get('artwork')
 assert ('data-mark-kind="artwork"' in page)==bool(art),id
 if art:
  assert art.get('tone','wordmark') in {'wordmark','reverse','ink'},id
  assert re.fullmatch(id+r'\.(svg|png|jpg|webp)',art['file']) and art['alt'] and art['credit'],id
  assert urlsplit(art['source']).scheme=='https' and escape(art['source']) in page,id
  asset=root/'assets/img/maker-marks'/art['file']
  assert asset.is_file() and asset.stat().st_size<140000,id
  if asset.suffix=='.svg':
   from xml.etree import ElementTree as ET
   svg=ET.parse(asset); assert all(x.tag.rsplit('}',1)[-1] in {'svg','g','path','style'} for x in svg.iter()),id
   assert not re.search(r'(?i)(?:on[a-z]+\s*=|xlink:href\s*=|url\s*\(|<script|<foreignObject)',asset.read_text()),id
 if id in marks: assert marks[id]['text'] in page and marks[id]['source'] in page,id
 assert (root/'makers'/id/'index.html').exists()
 assert f'/makers/{id}/' in (root/'sitemap.xml').read_text()
print(f'PASS: {len(catalogue)} unique sourced variants, {len(profiles)} researched profiles, {len(nodes)} linked maker entries, owner measurements separated.')
print(f'PASS: {len(marks)} source-linked Japanese spellings; {sum(bool(x.get("artwork")) for x in marks.values())} genuine marks; no simulated logos; shared profile sections on all {len(nodes)} pages.')

for path in ('index.html','maker-map/index.html','assets/js/maker-graph.js'):
 page=(root/path).read_text()
 assert '/assets/img/maker-marks/' not in page and 'data-mark-kind="artwork"' not in page and 'maker-identity.css' not in page,path
print('PASS: original maker artwork appears on standalone profile pages only.')
