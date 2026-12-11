"""Static knife catalogue: every entry works without JavaScript."""
import json
from html import escape as esc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / 'data/knife-shapes.json').read_text())
SHAPES = DATA['shapes']

GRAPH = json.loads((ROOT / 'data/maker-graph.json').read_text())
MAKERS = {n['id']: dict(n, region=r['name']) for r in GRAPH['regions'] for n in r['nodes']}

def photo(k, detail=False, linked=False, eager=False):
    p = k['photo']
    if p.get('status') == 'pending':
        return f'<div class="shape-photo-pending"><p>Photograph to follow</p><span>{esc(p["reason"])}</span><a href="{esc(p["referenceUrl"])}" target="_blank" rel="noopener">See a photographed example at Korin ↗</a></div>'
    loading = 'eager' if eager else 'lazy'
    picture = f'<div class="shape-photo-image photo-{p["background"]}"><img src="{esc(p["src"])}" width="{p["width"]}" height="{p["height"]}" alt="{esc(p["alt"])}" loading="{loading}" decoding="async"></div>'
    if linked:
        picture = f'<a href="/knife-shapes/{k["id"]}/" aria-label="Explore {esc(k["name"])}">{picture}</a>'
    picture += '<button type="button" class="photo-reveal" aria-pressed="false">Show original colours</button>'
    caption = f'<span class="photo-subject">{esc(p["caption"])}</span>' if detail else ''
    changes = f'<span class="photo-changes">{esc(p["changes"])}</span>' if detail else ''
    return f'<figure class="shape-photo">{picture}<figcaption>{caption}<span class="photo-credit">Photo: <a href="{esc(p["sourceUrl"])}" target="_blank" rel="noopener" title="{esc(p["title"])}">{esc(p.get("credit", p["author"]))}</a> · <a href="{esc(p["licenseUrl"])}" target="_blank" rel="license noopener">{esc(p["license"])}</a></span>{changes}</figcaption></figure>'

def maker_links(k):
    return '<div class="shape-maker-links"><span>Makers</span>'+''.join(f'<a href="/maker-map/?maker={m["id"]}">{esc(MAKERS[m["id"]]["name"])} <span aria-hidden="true">↗</span></a>' for m in k['makers'])+'</div>'

def maker_section(k):
    cards = []
    for item in k['makers']:
        m = MAKERS[item['id']]
        source = DATA['sources'][item['sourceIds'][0]]
        cards.append(f'<article class="shape-maker"><p class="catalogue-label">{esc(m["role"])} · {esc(m["region"])}</p><h3><a href="/maker-map/?maker={m["id"]}">{esc(m["name"])} <span aria-hidden="true">↗</span></a></h3><p>{esc(item["example"])}</p><a class="maker-evidence" href="{esc(source["url"])}" target="_blank" rel="noopener">Example and source ↗<span class="sr-only">: {esc(source["label"])}</span></a></article>')
    return '<section class="shape-makers"><h2>Makers to explore</h2><p>People, workshops and brands with documented examples of this shape. Open a profile to explore their work and connections.</p><div class="shape-makers-grid">'+''.join(cards)+'</div></section>'

def card(k):
    names = ' '.join(MAKERS[m['id']]['name'] for m in k['makers'])
    keywords=' '.join([k['name'],k['japanese'],k['category'],k['bevel'],k['use'],k['description'],k['note'],names])
    return f'''<article class="shape-card" data-shape-card data-category="{esc(k['category'])}" data-bevel="{esc(k['bevel'])}" data-keywords="{esc(keywords.lower())}"><div class="shape-card-top"><span>No. {k['number']}</span><span lang="{'zh' if k['id']=='chinese-slicer' else 'ja'}">{k['japanese']}</span></div>{photo(k,linked=True)}<a class="shape-entry-link" href="/knife-shapes/{k['id']}/"><div class="shape-card-caption"><div><h2>{k['name']}</h2><p>{k['use']}</p></div><span class="shape-bevel">{'Bevel varies' if k['bevel']=='Varies' else k['bevel']+' bevel'}</span></div></a>{maker_links(k)}</article>'''

def catalogue(b):
    return b.head('Knife shapes — Adrichops','A photographic guide to kitchen knife shapes, their uses and the makers behind them.','/knife-shapes/') + b.header('Knife shapes') + f'''<main id="main-content" class="page library-page"><header class="library-heading"><div><p class="catalogue-label">Shape library / {len(SHAPES)} entries</p><h1>Knife shapes</h1></div><p>Recognise the main kitchen knife profiles.<br>See real examples, then explore the makers behind them.</p></header><form class="shape-filters" data-shape-filters hidden role="search" aria-label="Filter knife shapes"><label>Search shapes<input type="search" name="q" placeholder="Try nakiri, sashimi or a maker" autocomplete="off"></label><label>Use<select name="use"><option value="">All uses</option>{''.join(f'<option>{x}</option>' for x in ['Everyday','Vegetables','Slicing','Butchery','Specialist'])}</select></label><label>Bevel<select name="bevel"><option value="">All bevels</option><option>Double</option><option>Single</option><option>Varies</option></select></label><button type="reset" class="button">Clear filters</button></form><div class="catalogue-meta"><p data-shape-count role="status">{len(SHAPES)} shapes</p><p>Real examples · credits with each photo</p></div><div class="shape-grid">{''.join(card(k) for k in SHAPES)}</div><div class="shape-empty" data-shape-empty hidden><h2>No matching shapes</h2><p>Try another name or clear the filters.</p><button class="button" data-shape-reset>Show all shapes</button></div><section class="library-footnote"><h2>A note on names</h2><p>Names and grinds vary between workshops. Photographs show individual examples; profiles and finishes vary within each type. Blade lengths are approximate common ranges; a maker may work outside them.</p><p>A side view cannot show thickness or handedness. <a href="/knife-anatomy/">Use the anatomy viewer</a> to explore the parts and construction of a knife.</p></section></main><script src="{b.asset_url('assets/js/shape-library.js')}" defer></script>''' + b.footer()

def entry(b,k):
    other={x['id']:x for x in SHAPES}
    refs=''.join(f'<li><a href="{esc(DATA["sources"][s]["url"])}" target="_blank" rel="noopener">{esc(DATA["sources"][s]["label"])}</a></li>' for s in k['sourceIds'])
    previous=SHAPES[(SHAPES.index(k)-1)%len(SHAPES)];following=SHAPES[(SHAPES.index(k)+1)%len(SHAPES)]
    bevelnote='Single-bevel knives are handed. Right- and left-handed versions have different geometry.' if k['bevel']=='Single' else 'Bevel symmetry and thickness vary by maker; the name alone does not describe the grind.'
    return b.head(f'{k["name"]} — Knife shapes — Adrichops', k['description'],f'/knife-shapes/{k["id"]}/')+b.header('Knife shapes')+f'''<main id="main-content" class="page shape-entry"><nav class="breadcrumbs" aria-label="Breadcrumb"><a href="/knife-shapes/">Knife shapes</a><span aria-hidden="true">/</span><span>{k['name']}</span></nav><header class="library-heading"><div><p class="catalogue-label">No. {k['number']} / {k['category']}</p><h1>{k['name']}</h1></div><span class="shape-japanese" lang="{'zh' if k['id']=='chinese-slicer' else 'ja'}">{k['japanese']}</span></header><div class="shape-plate">{photo(k,detail=True,eager=True)}</div><div class="shape-notes"><section><h2>{k['use']}</h2><p>{k['description']}</p><h3>Worth knowing</h3><p>{k['note']}</p></section><dl class="shape-facts"><div><dt>Common blade lengths</dt><dd>{k['length']}</dd></div><div><dt>Usual bevel</dt><dd>{k['bevel']}</dd></div><div><dt>Recognise it by</dt><dd>{k['feature']}</dd></div></dl></div><p class="shape-small-note">{bevelnote} <a href="/knife-anatomy/">Explore knife anatomy</a>.</p>{maker_section(k)}<details class="shape-sources"><summary>Sources and photograph notes</summary><p>Names and dimensions describe the knife type, rather than the exact photographed model. Maker links are documented examples, not a ranking or a claim that every maker made the pictured knife. Photo credits link to the original source and reuse licence. References checked {DATA['updated']}.</p><ul>{refs}</ul></details><section class="related-shapes"><h2>Compare the profiles</h2><div class="shape-grid">{''.join(card(other[x]) for x in k['related'])}</div></section><nav class="entry-pagination" aria-label="Browse shapes"><a href="/knife-shapes/{previous['id']}/">← {previous['name']}</a><a href="/knife-shapes/">All shapes</a><a href="/knife-shapes/{following['id']}/">{following['name']} →</a></nav></main>'''+b.footer()

def home(b,graph):
    featured=SHAPES[0]
    return b.head('Adrichops — Japanese knife makers and shapes','A free reference for Japanese kitchen knife makers, blade shapes and anatomy.','/')+b.header('')+f'''<main id="main-content" class="page reference-home"><section class="reference-intro"><p class="catalogue-label">Adrian’s knife reference</p><h1>A closer look at<br>Japanese knives.</h1><p>I’m collecting what I learn about the people who make them, the shapes they take and how they’re put together.</p><a class="home-main-link" href="/maker-map/">Explore the maker map <span aria-hidden="true">↗</span></a></section><section class="home-library"><div class="home-library-copy"><p class="catalogue-label">The shape library</p><h2>Start with the outline.</h2><p>A nakiri and an usuba can look almost identical. A deba and a gyuto can look closer than they cut. The library gives each shape its own entry, with the differences that matter.</p><a class="text-link" href="/knife-shapes/">Browse all {len(SHAPES)} shapes →</a></div><div class="home-plate"><div class="shape-card-top"><span>No. 01 / Gyuto</span><span lang="ja">牛刀</span></div>{photo(featured,linked=True)}<div class="home-plate-bottom"><span>Everyday prep</span><a href="/knife-shapes/gyuto/">Open entry ↗</a></div></div></section><section class="home-reference-links"><a href="/collection/"><h2>A notebook for your knives.</h2><p>Keep track of what you own: the makers, steels, handles and measurements. Keep it private or share it with other knife people.</p><span class="text-link">Start your collection →</span></a><a href="/knife-anatomy/"><h2>Inside a knife</h2><p>Rotate a wide-bevel gyuto, separate the steel layers and learn the names of its parts.</p><span class="text-link">Open the 3D anatomy viewer →</span></a><div><h2>A work in progress</h2><p>I’m Adrian. I used to work as a line cook, and I still spend more time thinking about knives than most meals require. This is a free reference, with sources attached and room for corrections.</p><a class="text-link" href="/about/">About this project →</a></div></section></main>'''+b.footer()
