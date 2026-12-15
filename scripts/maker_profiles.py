"""Source-led maker entries: existing reference notes plus selectively researched additions."""
import json
from urllib.parse import quote
from html import escape as e
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

MARKS=json.loads((ROOT/'data/maker-marks.json').read_text())
MARK_LABELS={'name':'Published Japanese name','brand':'Published Japanese brand name','inscription':'Documented blade inscription'}

def maker_identity(node):
    mark=MARKS.get(node['id'])
    if not mark:
        return ''
    artwork=mark.get('artwork')
    if not artwork:
        return ''
    tone='emblem' if node['id']=='mitsuaki-takada' else 'seal' if node['id']=='sakai-kikumori' else artwork.get('tone','wordmark')
    return f'<figure class="maker-identity-figure" data-artwork-tone="{e(tone)}"><div class="maker-identity-badge" data-mark-kind="artwork"><img src="/assets/img/maker-marks/{e(artwork["file"])}" alt="{e(artwork["alt"])}" decoding="async"></div><figcaption><a href="{e(artwork["source"])}" target="_blank" rel="noopener" aria-label="{e(artwork["credit"])}" title="{e(artwork["credit"])}">Mark source <span aria-hidden="true">↗</span></a></figcaption></figure>'

def maker_japanese(node):
    mark=MARKS.get(node['id'])
    if not mark:
        return ''
    label=MARK_LABELS[mark['kind']]+(' · '+mark['scope'] if mark.get('scope') else '')
    return f'<p class="maker-japanese"><a href="{e(mark["source"])}" title="{e(label)}" target="_blank" rel="noopener"><span lang="ja">{e(mark["text"])}</span></a></p>'

def build(b,graph):
    editorial=json.loads((ROOT/'data/maker-profiles.json').read_text())
    catalogue=json.loads((ROOT/'data/knife-catalogue.json').read_text())['entries']
    sources={s['id']:s for s in graph['sources']}
    nodes={}; regions={}
    for r in graph['regions']:
        for n in r['nodes']:
            nodes.setdefault(n['id'],n); regions.setdefault(n['id'],r)
    edges=[edge for r in graph['regions'] for edge in r.get('edges',[])]
    def refs(ids):
        return '<ul class="maker-citations">'+''.join(f'<li><a href="{e(sources[id]["url"])}" target="_blank" rel="noopener">{e(sources[id]["label"])} ↗</a></li>' for id in dict.fromkeys(ids) if id in sources)+'</ul>'
    def heading(en,ja):return f'<h2 class="eva-panel-title">{en} <span lang="ja">// {ja}</span></h2>'
    def relationship(edge):
        source_ids=edge.get('sourceIds',[])
        provisional=not source_ids or edge.get('confidence')=='low' or any(t in edge.get('sourceType','').lower() for t in ['community','reddit','forum'])
        regional=edge.get('kind')=='regional-peer'
        label='Regional context — not a working relationship' if regional else 'Provisional · needs confirmation' if provisional else edge.get('sourceType','Source linked')
        return f'''<article class="maker-relationship"><span class="eu-badge" data-variant="{'monolith' if regional else 'amber' if provisional else 'blue'}">{e(label)}</span><h3>{e(edge.get('label',edge['kind']))}</h3><p class="maker-path"><a href="/makers/{e(edge['from'])}/">{e(nodes[edge['from']]['name'])}</a> <span aria-hidden="true">→</span> <a href="/makers/{e(edge['to'])}/">{e(nodes[edge['to']]['name'])}</a></p><p>{e(edge.get('detail',''))}</p>{refs(source_ids) if source_ids else '<p class="maker-gap">No direct source attached yet.</p>'}</article>'''
    def line_guide(profile, node):
        lines = profile.get('lines', []) if profile else []
        if lines:
            cards = []
            for line in lines:
                cards.append(f'<article class="maker-line"><h3>{e(line["name"])}</h3><p>{e(line["summary"])}</p><p class="maker-line-cue"><strong>Where to start</strong> {e(line["lookFor"])}</p>{refs(line["sourceIds"])}</article>')
            return f'<section id="lines" aria-labelledby="maker-line-title"><h2 id="maker-line-title">Lines to explore</h2><div class="maker-lines">{"".join(cards)}</div></section>'
        if node.get('famousLines'):
            labels = ''.join(f'<li>{e(line)}</li>' for line in node['famousLines'])
            return f'<section id="lines" aria-labelledby="maker-line-title"><h2 id="maker-line-title">Lines to explore</h2><ul class="maker-line-index">{labels}</ul><p>Start with these names when comparing listings. Model-level notes are still being researched.</p>{refs(node.get("sourceIds", []))}</section>'
        return '<section id="lines" aria-labelledby="maker-line-title"><h2 id="maker-line-title">Lines to explore</h2><p>No named knife lines are documented for this entry yet.</p></section>'
    for id,n in nodes.items():
        p=editorial.get(id); r=regions[id]
        intro=p['intro'] if p else n.get('specialty','')
        role=n.get('role','Maker').lower()
        variant='mint' if 'polish' in role else 'blue' if 'sharpen' in role else 'amber' if 'smith' in role else 'monolith' if 'handle' in role else 'emergency'
        body=f'''<main id="main-content" class="page maker-entry"><nav class="maker-breadcrumb" aria-label="Breadcrumb"><a href="/maker-map/">Maker map</a><span aria-hidden="true"> / </span>{e(n['name'])}</nav><header class="maker-entry-head"><div class="maker-entry-identity"><div class="maker-entry-identity-copy"><p class="catalogue-label">{e(r['name'])} · {e(n.get('location',r.get('location','')))}</p><h1>{e(n['name'])}</h1>{maker_japanese(n)}<div class="maker-entry-meta"><span class="eu-badge" data-variant="{variant}">{e(n.get('role','Maker'))}</span><span class="catalogue-label">{'Sources checked '+e(p['checked']) if p else 'Maker profile'}</span></div></div>{maker_identity(n)}</div>{f'<p class="maker-lead">{e(intro)}</p>' if p and p.get('relevance') else ''}<a class="eu-btn button" href="/maker-map/?maker={id}">Find on the map ↗</a></header>'''
        relevance=(p.get('relevance') if p else None) or intro or 'This entry is documented in the maker directory. Its specific contribution is still being researched.'
        body += f'<section class="maker-relevance" aria-labelledby="maker-why"><h2 id="maker-why">Why they matter</h2><p>{e(relevance)}</p>{refs(p["sourceIds"] if p else n.get("sourceIds",[]))}</section>'
        body += line_guide(p, n)
        if n.get('aliases'):
            body+=f'<section>{heading("NAMES","名称")}<p>{e(" · ".join(n["aliases"]))}</p>{refs(n.get("sourceIds",[]))}</section>'
        if p and p.get('timeline'):
            body+=f'<section>{heading("Working history","歩み")}<ol class="maker-timeline">'
            for item in p.get('timeline',[]):body+=f'<li><strong>{e(item["date"])}</strong><div><p>{e(item["text"])}</p>{refs(item["sourceIds"])}</div></li>'
            body+='</ol></section>'
        if p:
            for note in p.get('notes',[]):body+=f'<section class="maker-editorial"><h2>{e(note["title"])}</h2><p>{e(note["text"])}</p>{refs(note["sourceIds"])}</section>'
        records=[k for k in catalogue if k['maker_id']==id]
        if records:
            body+=f'<section>{heading("KNIFE RECORDS","包丁一覧")}<p>Published details for specific versions. These are reference entries, not live stock listings. Your own knife may measure differently or have another handle.</p><div class="maker-knife-records">'
            for k in records:
                specs=[('Shape',k['shape']),('Nominal length',str(k['nominal_length'])+' mm'),('Steel',k['steel'])]
                specs += [(label,k[key]) for key,label in [('model','Model'),('blacksmith','Blacksmith'),('sharpener','Sharpener'),('bevel','Bevel'),('handle_type','Handle type'),('handle_material','Handle material')] if k.get(key)]
                measurements=k.get('reference_measurements',{})
                body+=f'''<article id="{k['id']}" class="maker-knife-record eu-episode-card"><p class="catalogue-label">{e(k['line'])}</p><h3>{e(k['shape'])} · {k['nominal_length']} mm{(' · '+e(k['model'])) if k.get('model') else ''}</h3><dl>{''.join(f'<div><dt>{e(label)}</dt><dd>{e(value)}</dd></div>' for label,value in specs)}</dl>{('<p>Retailer measurements: '+e('; '.join(label+': '+value for label,value in measurements.items()))+'.</p>') if measurements else ''}<p>{e(k['note'])}</p><p class="maker-record-source"><a href="{e(k['source']['url'])}" target="_blank" rel="noopener">{e(k['source']['label'])} ↗</a><br>Source checked {e(k['source']['checked'])}</p><div class="maker-record-actions"><a class="eu-btn button" href="/collection/?catalogue={k['id']}">Record this knife</a><a class="eu-btn button" href="/collection/?catalogue={k['id']}&amp;list=wishlist">Save to wishlist</a></div></article>'''
            body+='</div></section>'
        rels=[edge for edge in edges if id in [edge['from'],edge['to']] and edge['from'] in nodes and edge['to'] in nodes]
        def confirmed(edge):
            return bool(edge.get('sourceIds')) and edge.get('confidence') != 'low' and edge.get('kind') != 'regional-peer' and not any(token in edge.get('sourceType','').lower() for token in ('community','forum','reddit'))
        verified=[edge for edge in rels if confirmed(edge)]
        remaining=[edge for edge in rels if not confirmed(edge)]
        if rels:
            body+=f'<section>{heading("Connections","つながり")}'
            if verified:
                body+='<div class="maker-connections">'+''.join(relationship(edge) for edge in verified)+'</div>'
            if remaining:
                body+=f'<details class="maker-unconfirmed"><summary>Provisional or regional connections ({len(remaining)})</summary><div class="maker-connections">'+''.join(relationship(edge) for edge in remaining)+'</div></details>'
            body+='</section>'
        gaps=p.get('gaps',[]) if p else ['A fuller history and line-by-line attributions have not yet been researched for this entry.']
        if n.get('caveat') and not p:gaps=gaps+[n['caveat']]
        body+=f'<section class="maker-open-notes">{heading("STILL TO CHECK","確認事項")}<ul>'+''.join(f'<li>{e(gap)}</li>' for gap in dict.fromkeys(gaps))+'</ul><p>This reference grows one source at a time. A shop listing can document a particular knife without establishing the history of an entire workshop.</p><a class="text-link" href="mailto:adrichops@gmail.com?subject='+quote('Maker reference: '+n['name'])+'">Send a correction or a useful source ↗</a></section>'
        body+=f'<section>{heading("SOURCE TRAIL","出典")}'+(refs(n.get('sourceIds',[])) if n.get('sourceIds') else '<p>No direct source attached yet.</p>')+'</section></main>'
        b.write('/makers/'+id+'/',b.head(n['name']+' — Adrichops',intro,'/makers/'+id+'/')+b.header('Maker map')+'<link rel="stylesheet" href="'+b.asset_url('assets/css/maker-profiles.css')+'">'+body+b.footer())
    return list(nodes)
