#!/usr/bin/env python3
from pathlib import Path
import json, re, html, shutil, datetime, hashlib
from urllib.parse import quote, urlsplit, urlunsplit, parse_qsl, urlencode
import yaml

ROOT = Path(__file__).resolve().parents[1]
IMAGE_MANIFEST = ROOT / 'data/responsive-images.json'
RESPONSIVE_IMAGES = json.loads(IMAGE_MANIFEST.read_text()) if IMAGE_MANIFEST.exists() else {}
BASE_URL = 'https://adrichops.pages.dev'
NAV = [
    ('/about/', 'About'),
    ('/maker-map/', 'Maker map'),
    ('/knife-anatomy/', 'Knife anatomy'),
    ('/blog/', 'Blog'),
    ('/disclosure/', 'Disclosure'),
    ('/tool-finder/', 'Tool Finder'),
]

def slugify(value):
    value = str(value).lower().strip()
    value = re.sub(r'[“”"\']', '', value)
    value = re.sub(r'[^a-z0-9]+', '-', value)
    return value.strip('-') or 'note'

def retailer_url(url, affiliate=False, campaign='tool-finder', content=''):
    """Tag independent referrals without changing affiliate links or sending answers."""
    parts = urlsplit(url)
    host = (parts.hostname or '').lower()
    if affiliate or host.startswith('amazon.') or '.amazon.' in host or parts.scheme not in ['http', 'https']:
        return url
    tags = {'utm_source': 'adrichops', 'utm_medium': 'referral', 'utm_campaign': campaign}
    if content:
        tags['utm_content'] = content
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k not in tags]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query + list(tags.items())), parts.fragment))

def parse_md(path):
    text = path.read_text(encoding='utf-8')
    if not text.startswith('---'):
        raise ValueError(f'{path} missing YAML frontmatter')
    _, fm, body = text.split('---', 2)
    data = yaml.safe_load(fm) or {}
    data['bodyMarkdown'] = body.strip()
    if 'id' not in data:
        data['id'] = slugify(data.get('title', path.stem))
    data['slug'] = data.get('slug') or data['id']
    data['legacyRoute'] = data.get('route') or legacy_route_for(data)
    data['route'] = route_for(data)
    data['body'] = markdown_to_sections(data['bodyMarkdown'])
    return data

def markdown_to_sections(md):
    sections = []
    current = None
    buffer = []
    def flush():
        nonlocal buffer, current
        if current is not None:
            paragraphs = []
            para = []
            for line in buffer:
                if line.strip() == '':
                    if para:
                        paragraphs.append(' '.join(para).strip())
                        para = []
                else:
                    para.append(line.strip())
            if para:
                paragraphs.append(' '.join(para).strip())
            current['paragraphs'] = paragraphs
            sections.append(current)
        buffer = []
    for line in md.splitlines():
        if line.startswith('## '):
            flush()
            current = {'heading': line[3:].strip(), 'paragraphs': []}
        else:
            buffer.append(line)
    flush()
    if not sections and md.strip():
        sections.append({'heading':'Note', 'paragraphs':[p.strip() for p in md.split('\n\n') if p.strip()]})
    return sections

def route_for(post):
    return f"/blog/{post['id']}/"

def legacy_route_for(post):
    if post.get('type') == 'Maker spotlight':
        return f"/maker-spotlight/{post['id']}/"
    if post.get('type') == 'Review brief':
        return f"/reviews/{post['id']}/"
    return f"/guides/{post['id']}/"

def load_posts():
    posts = []
    image_db_path = ROOT / 'data' / 'post-images.json'
    image_db = {}
    if image_db_path.exists():
        image_db = (json.loads(image_db_path.read_text(encoding='utf-8')).get('posts') or {})
    for folder in ['content/reviews','content/makers','content/guides','content/recommendations']:
        for path in sorted((ROOT / folder).glob('*.md')):
            post = parse_md(path)
            if post.get('id') in image_db:
                image_meta = image_db[post['id']]
                post.update({k: v for k, v in image_meta.items() if v is not None})
                if 'gallery' not in image_meta and all(str((item or {}).get('src') or (item or {}).get('image') or '').startswith('assets/img/') for item in (post.get('gallery') or [])):
                    post['gallery'] = []
            posts.append(post)
    posts.sort(key=lambda p: (p.get('date',''), p.get('title','')), reverse=True)
    return posts

def load_maker_graph():
    path = ROOT / 'data' / 'maker-graph.json'
    if not path.exists():
        return {'regions': [], 'sources': []}
    return json.loads(path.read_text(encoding='utf-8'))

def load_shops():
    path = ROOT / 'data' / 'recommended-shops.json'
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding='utf-8')).get('shops', [])

def esc(s):
    return html.escape(str(s or ''), quote=True)

def text_only(md):
    return re.sub(r'[#*`>\-]+',' ', str(md or '')).strip()

def site_path(path):
    path = str(path or '')
    if path.startswith(('http://', 'https://')):
        return path
    return '/' + path.lstrip('/')

def absolute_image(path):
    path = str(path or '/assets/img/hero-gyuto.svg')
    if path.startswith(('http://', 'https://')):
        return path
    return BASE_URL.rstrip('/') + '/' + path.lstrip('/')

def asset_url(path):
    digest = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()[:12]
    return site_path(path) + '?v=' + digest

def image_tag(path, alt='', lazy=False, sizes='(max-width: 760px) calc(100vw - 32px), 850px'):
    src = site_path(path)
    image = RESPONSIVE_IMAGES.get(src)
    attrs = f' alt="{esc(alt)}" decoding="async"' + (' loading="lazy"' if lazy else '')
    if image:
        variants = image['variants']
        src = next((v['src'] for v in variants if v['width'] >= 720), variants[-1]['src'])
        srcset = ', '.join(f"{v['src']} {v['width']}w" for v in variants)
        attrs += f' width="{image["width"]}" height="{image["height"]}" srcset="{esc(srcset)}" sizes="{esc(sizes)}"'
    return f'<img src="{esc(src)}"{attrs}>'

def image_credit_html(item):
    caption = item.get('caption') or item.get('imageCaption') or ''
    credit = item.get('credit') or item.get('imageCredit') or ''
    credit_url = item.get('creditUrl') or item.get('imageCreditUrl') or ''
    parts = []
    if caption:
        parts.append(esc(caption))
    if credit:
        credit_text = f'Image: {credit}'
        if credit_url:
            parts.append(f'<a href="{esc(credit_url)}" target="_blank" rel="noopener">{esc(credit_text)}</a>')
        else:
            parts.append(esc(credit_text))
    return f'<figcaption>{" · ".join(parts)}</figcaption>' if parts else ''

def head(title, desc, route='/', image='/assets/img/hero-gyuto.svg', schema=None):
    canonical = BASE_URL.rstrip('/') + route
    refinement = asset_url('assets/css/refinement.css')
    viewer_css = '<link rel="stylesheet" href="' + asset_url('assets/css/mobile-viewer.css') + '">' if route in ['/maker-map/', '/knife-anatomy/'] else ''
    anatomy_css = '<link rel="stylesheet" href="' + asset_url('assets/css/knife-anatomy.css') + '">' if route == '/knife-anatomy/' else ''
    schema_tag = f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>' if schema else ''
    return f'''<!doctype html>
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{esc(absolute_image(image))}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/assets/brand/favicon-dark-32.png" type="image/png" sizes="32x32" data-theme-favicon>
<link rel="apple-touch-icon" href="/assets/brand/apple-touch-icon.png">
<link rel="stylesheet" href="{asset_url('assets/css/site.css')}">
<link rel="stylesheet" href="{refinement}">
{viewer_css}
{anatomy_css}
<link rel="preload" href="/assets/fonts/barlow-condensed-bold.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{asset_url('assets/css/evangelion.css')}">
{schema_tag}
</head>
<body><a class="skip-link" href="#main-content">Skip to content</a>'''

def header(current=''):
    nav = ''.join(f'<a href="{href}" {"aria-current=" + chr(34) + "page" + chr(34) if current==label else ""}>{esc(label)}</a>' for href,label in NAV)
    return f'''<header class="site-header">
  <div class="header-inner">
    <a class="brand" href="/" aria-label="Adrichops home"><img class="brand-logo" src="/assets/brand/logo-dark.webp" alt="Adrichops" width="960" height="97" data-brand-logo data-logo-dark="/assets/brand/logo-dark.webp" data-logo-light="/assets/brand/logo-light.webp"></a>
    <nav class="nav-tabs" id="primary-navigation" data-nav-menu aria-label="Primary navigation">{nav}</nav>
    <div class="header-actions">
      <button class="icon-button menu-button" type="button" data-nav-toggle aria-label="Open navigation menu" aria-expanded="false" aria-controls="primary-navigation"><span aria-hidden="true"></span></button>
      <button class="icon-button" type="button" data-search-open aria-label="Search"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><circle cx="11" cy="11" r="7" stroke="currentColor" stroke-width="2"/><path d="m20 20-3.5-3.5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button>
      <button class="icon-button" type="button" data-theme-toggle aria-label="Toggle light or dark theme"></button>
    </div>
  </div>
</header>'''

def footer():
    year = datetime.date.today().year
    links = ''.join(f'<a href="{href}">{esc(label)}</a>' for href,label in NAV)
    return f'''<dialog class="search-dialog" data-search-dialog aria-hidden="true" aria-label="Search Adrichops"><div class="search-panel"><header><input data-search-input type="search" aria-label="Search articles" placeholder="Search maker, nakiri, cleaver, cai dao, VG10…"><button class="icon-button" type="button" data-search-close aria-label="Close search">×</button></header><div class="search-results" data-search-results aria-live="polite"></div></div></dialog>
<section class="site-engagement" aria-label="Feedback and newsletter">
  <div class="engagement-inner">
    <form class="engagement-card feedback-form" data-feedback-form action="/api/feedback" method="post">
      <div><span class="kicker">Feedback</span><h2>Was this useful?</h2></div>
      <fieldset class="csat-scale" aria-label="How satisfied were you with this content?">
        <legend>How satisfied were you with this content?</legend>
        <label><input type="radio" name="score" value="1" required><span>1</span></label>
        <label><input type="radio" name="score" value="2"><span>2</span></label>
        <label><input type="radio" name="score" value="3"><span>3</span></label>
        <label><input type="radio" name="score" value="4"><span>4</span></label>
        <label><input type="radio" name="score" value="5"><span>5</span></label>
      </fieldset>
      <label class="field-label">Your note<textarea name="comment" rows="4" maxlength="1200" placeholder="What should I keep, fix or explain better?"></textarea></label>
      <input type="hidden" name="page_url" data-current-url>
      <input type="hidden" name="pathname" data-current-path>
      <label class="bot-field" aria-hidden="true">Website<input type="text" name="website" tabindex="-1" autocomplete="off"></label>
      <div class="form-row"><button class="button primary" type="submit">Send feedback</button><p class="form-status" data-form-status aria-live="polite"></p></div>
    </form>
    <form class="engagement-card newsletter-form" data-newsletter-form action="/api/newsletter" method="post">
      <div><span class="kicker">Newsletter</span><h2>Get new notes.</h2><p>Occasional reviews, maker updates and practical knife notes.</p></div>
      <label class="field-label">Email address<input type="email" name="email" autocomplete="email" required placeholder="you@example.com"></label>
      <input type="hidden" name="page_url" data-current-url>
      <input type="hidden" name="pathname" data-current-path>
      <label class="bot-field" aria-hidden="true">Website<input type="text" name="website" tabindex="-1" autocomplete="off"></label>
      <div class="form-row"><button class="button primary" type="submit">Sign up</button><p class="form-status" data-form-status aria-live="polite"></p></div>
    </form>
  </div>
</section>
<footer class="footer"><div class="footer-inner"><p>© {year} Adrichops. Personal knife notes, source trails and disclosed affiliate links.</p><nav class="footer-links">{links}</nav></div></footer>
<script src="{asset_url('assets/js/main.js')}" defer></script>
</body></html>'''

def write(path, content):
    path = ROOT / path.lstrip('/')
    if path.suffix == '':
        path = path / 'index.html'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')

def remove_public_path(path):
    path = ROOT / path.lstrip('/')
    if path.suffix == '':
        path = path / 'index.html'
    if path.exists():
        path.unlink()
    try:
        path.parent.rmdir()
    except OSError:
        pass

def article_summary_list(posts, n=None):
    rows = []
    for p in (posts[:n] if n else posts):
        status_class = 'owned' if str(p.get('status','')).startswith('Owned') else ''
        rows.append(f'''<a class="note-row" href="{p['route']}" data-filter-item data-filter-text="{esc(' '.join([p.get('title',''), p.get('summary',''), p.get('type',''), p.get('category',''), p.get('maker',''), p.get('steel','')]))}">
  <div><span class="eyebrow">{esc(p.get('type','Note'))}</span><div class="note-title">{esc(p.get('title'))}</div><div class="note-summary">{esc(p.get('summary') or p.get('deck'))}</div></div>
  <span class="note-meta">{esc(p.get('readTime',''))}</span>
  <span class="status-pill {status_class}">{esc(p.get('status',''))}</span>
  <span class="note-meta">{esc(p.get('category',''))}</span>
</a>''')
    return '<div class="notebook">' + ''.join(rows) + '</div>'

def cards(posts):
    out = []
    for p in posts:
        credit = p.get('imageCredit') or ''
        credit_url = p.get('imageCreditUrl') or ''
        credit_html = f'<div class="card-credit">Image: <a href="{esc(credit_url)}" target="_blank" rel="noopener">{esc(credit)}</a></div>' if credit and credit_url else ''
        out.append(f'''<article class="article-card"><a href="{p['route']}">{image_tag(p.get('heroImage','assets/img/hero-gyuto.svg'), p.get('heroAlt','Article image'), lazy=True, sizes='(max-width: 760px) calc(100vw - 32px), (max-width: 1060px) 45vw, 400px')}</a>{credit_html}<a class="article-card-body" href="{p['route']}"><span class="eyebrow">{esc(p.get('type','Note'))} · {esc(p.get('readTime',''))}</span><h3>{esc(p.get('title'))}</h3><p>{esc(p.get('summary') or p.get('deck'))}</p><span class="status-pill">{esc(p.get('status',''))}</span></a></article>''')
    return '<div class="article-card-grid">' + ''.join(out) + '</div>'

def shop_cards(shops):
    rows = []
    for shop in shops:
        tags = ''.join(f'<span>{esc(tag)}</span>' for tag in shop.get('tags') or [])
        rows.append(f'''<a class="shop-card" href="{esc(retailer_url(shop.get('url','#'), campaign='shops', content=slugify(shop.get('name','shop'))))}" target="_blank" rel="noopener">
  {image_tag(shop.get('image','assets/img/shop-default.svg'), shop.get('imageAlt') or shop.get('name') or 'Recommended shop', lazy=True)}
  <div class="shop-card-body"><span class="eyebrow">{esc(shop.get('location','Shop'))}</span><h3>{esc(shop.get('name'))}</h3><p>{esc(shop.get('blurb'))}</p><div class="tag-row">{tags}</div></div>
</a>''')
    return '<div class="shop-grid">' + ''.join(rows) + '</div>'

def finder_markup():
    data = json.loads((ROOT / 'data/finder.json').read_text(encoding='utf-8'))
    products = json.loads((ROOT / 'data/products.json').read_text(encoding='utf-8'))
    image_data = {key: value for key, value in RESPONSIVE_IMAGES.items() if key in ['/assets/uploads/post-images/victorinox-fibrox-pro-8-inch-shortlist-review.png', '/assets/uploads/post-images/tojiro-dp-210mm-gyuto-shortlist-review.jpg']}
    products['products'] = [p for p in products['products'] if p.get('retailers')]
    for product in products['products']:
        for retailer in product['retailers']:
            retailer['url'] = retailer_url(retailer['url'], retailer.get('affiliate', False), content=product['id'])
    data['tasks'] = {key: value for key, value in data['tasks'].items() if key in ['all-purpose', 'vegetable', 'small-prep', 'bread', 'protein', 'sharpening']}
    # Inline this small catalogue so the wizard and its data deploy atomically.
    payload = json.dumps({'finder': data, 'products': products['products'], 'images': image_data}).replace('<', '\\u003c')
    version = hashlib.sha256((ROOT / 'assets/js/finder.js').read_bytes()).hexdigest()[:10]
    return f'''<section class="finder finder-wizard" data-finder aria-label="Knife and stone finder">
<script type="application/json" data-finder-data>{payload}</script>
<div data-finder-fallback><p>Choose a knife or sharpening stone with the guided finder. Enable JavaScript to answer the questions, or explore <a href="/blog/first-kitchen-kit/">the first kitchen kit guide</a> and <a href="{esc(retailer_url('https://cleancut.eu/products/takamura-vg10-special-gyuto-210mm', content='takamura-vg10-special-gyuto-210mm'))}" target="_blank" rel="noopener">the Takamura VG10 at Cleancut (no commission)</a>.</p></div>
<form class="finder-form" data-finder-form hidden novalidate>
<div class="finder-progress"><span data-finder-progress></span><progress data-finder-meter aria-label="Question progress" max="1" value="0"></progress></div>
<div class="finder-selection" data-finder-selection hidden></div><div data-finder-step></div><p class="finder-error" data-finder-error role="alert" hidden>Choose an option to continue.</p>
<div class="finder-actions"><button class="button" type="button" data-finder-back>Back</button><button class="button primary" type="submit" data-finder-next>Continue →</button></div>
<p class="finder-reassurance">Named knives in compact and full sizes, with shop links. No account needed.</p>
</form><div class="finder-result" data-finder-result hidden></div>
</section><script src="/assets/js/finder.js?v={version}" defer></script>'''

def home(posts, shops):
    by_id = {p['id']: p for p in posts}
    first = [by_id[key] for key in ['victorinox-tojiro-takamura-comparison', 'first-kitchen-kit', 'king-vs-shapton-starter-stones-guide'] if key in by_id]
    return head('Adrichops - Kitchen knives, makers and learning to sharpen', 'Practical tools for your kitchen, the people who make them, and notes for getting started.', '/') + header('') + f'''<main id="main-content" class="page home-simple">
<div class="eva-index"><span>ADR / KITCHEN FIELD GUIDE</span><span>TOOLS · PEOPLE · PRACTICE</span></div>
<section class="eva-hero">
  <div class="eva-hero-copy"><span class="kicker"><span lang="ja">刃物</span> / My kitchen notebook</span><h1>Knives.<br>Craft.<br><span>Curiosity.</span></h1><p>Good tools. The people behind them. What I learn along the way.</p><div class="eva-hero-actions"><a class="button primary" href="/tool-finder/">Find your knife →</a><a class="button" href="/maker-map/">Meet the makers ↗</a></div></div>
  <div class="eva-specimen"><div class="eva-panel-heading"><span>01 / BLADE ANATOMY</span><span lang="ja">牛刀</span></div><div class="eva-diagram">
  <svg viewBox="0 0 520 300" role="img" aria-label="Gyuto diagram showing the spine, tip, heel and cutting edge">
    <defs><pattern id="bevel-lines" width="7" height="7" patternUnits="userSpaceOnUse"><path d="M0 7L7 0" stroke="currentColor" opacity=".18"/></pattern></defs>
    <g fill="none" stroke="currentColor"><path d="M18 130L28 120L140 120L155 130L155 160L140 170L28 170L18 160Z" fill="currentColor" fill-opacity=".06"/><path d="M30 128H130M30 162H130" opacity=".4"/><path d="M140 120V170M153 128V162"/>
    <path d="M155 132L180 132L190 118C299 117 424 125 500 162C411 208 300 218 195 211L188 153L155 154Z" fill="currentColor" fill-opacity=".05" stroke-width="1.8"/>
    <path d="M191 171C283 179 404 181 500 162C411 208 300 218 195 211Z" fill="url(#bevel-lines)" stroke-opacity=".4"/>
    <path d="M292 120V75H353M481 163L494 107H456M197 208L171 249H103M342 207V254H413" stroke-width=".8"/>
    <g fill="var(--bg)"><circle cx="292" cy="120" r="3"/><circle cx="481" cy="163" r="3"/><circle cx="197" cy="208" r="3"/><circle cx="342" cy="207" r="3"/></g>
    <path d="M20 30H45M20 30V55M500 30H475M500 30V55M20 280H45M20 280V255M500 280H475M500 280V255" stroke-opacity=".45"/>
    </g><text x="300" y="66">SPINE / MUNE</text><text x="421" y="98">TIP</text><text x="72" y="265">HEEL / AGO</text><text x="349" y="272">EDGE / HA</text>
  </svg></div><div class="eva-specimen-info"><div><span>PROFILE</span><strong>Gyuto</strong></div><div><span>USE</span><strong>Everyday prep</strong></div></div><a href="/knife-anatomy/">Explore the 3D knife <span aria-hidden="true">↗</span></a></div>
</section>
<div class="eva-stats" aria-label="Inside the notebook"><div><strong>{len(posts):02d}</strong><span>Articles &amp;<br>field notes</span></div><div><strong>{len(load_maker_graph()['regions']):02d}</strong><span>Regions in<br>the maker map</span></div><div><strong>01</strong><span>Kitchen.<br>Always learning.</span></div></div>
<section class="home-paths" aria-label="Explore Adrichops"><a href="/tool-finder/"><span class="path-code">01 / CHOOSE YOUR TOOLS</span><h2>A small first kit.</h2><p>Compare a short list of knives and stones, with care requirements and optional accessories.</p><span class="text-link">Open Tool Finder →</span></a><a href="/maker-map/"><span class="path-code">02 / FOLLOW THE CRAFT</span><h2>Who made your knife?</h2><p>Explore the blacksmiths, sharpeners and workshops behind Japanese kitchen knives.</p><span class="text-link">Explore the maker map →</span></a><a href="/knife-anatomy/"><span class="path-code">03 / LEARN THE DETAILS</span><h2>Know your blade.</h2><p>Turn a 3D gyuto and explore its geometry, steel layers and Japanese terminology.</p><span class="text-link">Open knife anatomy →</span></a></section>
<section class="section"><div class="section-head"><h2>New to kitchen knives?</h2><a class="text-link" href="/blog/">All articles</a></div>{cards(first)}</section>
<section class="home-about"><div><span class="kicker">The person behind the notes</span><h2>I'm Adrian.</h2></div><div><p>I spent a couple of years as a line cook. My Tojiro DP stayed with me, and learning about sharpening and makers became a lasting interest. This is where I share that learning, with personal experience and research clearly labelled.</p><a class="text-link" href="/about/">About me →</a></div></section>
</main>''' + footer()
def collection_page(title, desc, current, posts, route, intro='', grid=False):
    content = cards(posts) if grid else f'<div class="database-toolbar"><input class="search-input" type="search" placeholder="Filter this page…" data-filter-input="collection"></div><div data-filter-group="collection">{article_summary_list(posts)}</div>'
    return head(f'{title} — Adrichops', desc, route) + header(current) + f'''<main id="main-content" class="page"><section class="collection-hero"><span class="kicker">Adrichops</span><h1>{esc(title)}</h1><p>{esc(intro or desc)}</p></section>{content}</main>''' + footer()

def maker_spotlight_page(posts, graph):
    regions = graph.get('regions') or []
    sources = {source.get('id'): source for source in graph.get('sources') or []}
    nodes = [(region, node) for region in regions for node in region.get('nodes') or []]
    edges = [(region, edge) for region in regions for edge in region.get('edges') or [] if edge.get('kind') not in ['region-member', 'regional-hub']]
    role_counts = {
        'Blacksmiths': sum(1 for _, node in nodes if 'blacksmith' in str(node.get('role','')).lower()),
        'Sharpeners / polishers': sum(1 for _, node in nodes if any(token in str(node.get('role','')).lower() for token in ['sharpener', 'polisher'])),
        'Brands / retailers': sum(1 for _, node in nodes if any(token in str(node.get('role','')).lower() for token in ['brand', 'retailer', 'supplier'])),
        'Workshops': sum(1 for _, node in nodes if any(token in str(node.get('role','')).lower() for token in ['workshop', 'cooperative']))
    }
    stat_html = ''.join(f'<div class="entry-card"><span class="eyebrow">Database</span><strong>{count}</strong><p>{esc(label)}</p></div>' for label, count in [
        ('regions mapped', len(regions)),
        ('maker, workshop and brand nodes', len(nodes)),
        ('relationship edges', len(edges)),
        ('source links', len(sources))
    ])
    role_html = ''.join(f'<div class="entry-card"><span class="eyebrow">Role</span><strong>{count}</strong><p>{esc(label)}</p></div>' for label, count in role_counts.items())
    focus_ids = ['sakai','sanjo','echizen','tosa-kochi','tokyo','nagano','mie','seki-gifu','okayama','shimane','nagasaki','kumamoto']
    region_by_id = {region.get('id'): region for region in regions}
    region_cards = []
    for region in [region_by_id[key] for key in focus_ids if key in region_by_id]:
        sample = ', '.join(node.get('name','') for node in (region.get('nodes') or [])[:5])
        source_labels = ', '.join(sources.get(source_id, {}).get('label', source_id) for source_id in (region.get('sourceIds') or [])[:2])
        region_cards.append(f'''<a class="entry-card" href="/maker-map/"><span class="eyebrow">{esc(region.get('location',''))}</span><strong>{esc(region.get('name',''))}</strong><p>{esc(region.get('summary',''))}</p><p><b>Includes:</b> {esc(sample or 'Source trail pending')}</p>{f'<p><b>Sources:</b> {esc(source_labels)}</p>' if source_labels else ''}</a>''')
    relationship_cards = []
    for region, edge in edges[:14]:
        source_labels = ', '.join(sources.get(source_id, {}).get('label', source_id) for source_id in (edge.get('sourceIds') or [])[:2])
        relationship_cards.append(f'''<a class="entry-card" href="/maker-map/"><span class="eyebrow">{esc(region.get('name',''))} · {esc(edge.get('kind','relationship'))}</span><strong>{esc(edge.get('label') or 'Relationship trail')}</strong><p>{esc(edge.get('detail') or 'Relationship context pending.')}</p>{f'<p><b>Sources:</b> {esc(source_labels)}</p>' if source_labels else ''}</a>''')
    hitohira_nodes = [(region, node) for region, node in nodes if any(str(source_id).startswith('hitohira') for source_id in node.get('sourceIds') or [])][:12]
    hitohira_html = ''.join(f'''<a class="entry-card" href="/maker-map/"><span class="eyebrow">{esc(region.get('name',''))} · {esc(node.get('role',''))}</span><strong>{esc(node.get('name',''))}</strong><p>{esc(node.get('specialty',''))}</p><p><b>Known lines:</b> {esc(', '.join((node.get('famousLines') or [])[:3]) or 'Line trail pending')}</p></a>''' for region, node in hitohira_nodes)
    source_ids = ['hitohira-brands', 'hitohira-about', 'hitohira-morihei', 'hitohira-jiro', 'hitohira-jiro-bbq', 'hitohira-moki', 'knifejapan-brand-list', 'kkf-community']
    source_html = ''.join(f'<a class="entry-card" href="{esc(sources[source_id]["url"])}" target="_blank" rel="noopener"><span class="eyebrow">Source</span><strong>{esc(sources[source_id]["label"])}</strong><p>{esc(sources[source_id]["url"])}</p></a>' for source_id in source_ids if source_id in sources)
    return head('Maker spotlight — Adrichops', 'Source-led maker, workshop, sharpener and brand context generated from the Adrichops maker graph database.', '/maker-spotlight/') + header('Maker spotlight') + f'''<main id="main-content" class="page"><section class="collection-hero"><span class="kicker">Maker spotlight</span><h1>Makers, regions and source trails.</h1><p>The maker spotlight is now driven by the maker graph database: regions first, named people second, relationships third. It separates blacksmiths, sharpeners, polishers, handle makers, workshops, brands and retailers so the story does not flatten into one romantic stamp on a blade.</p></section><section class="section"><div class="section-head"><div><span class="kicker">Database shape</span><h2>What is mapped so far.</h2></div><p>These counts come from <code>data/maker-graph.json</code>, so this page grows as the graph grows.</p></div><div class="entry-grid">{stat_html}</div><div class="entry-grid">{role_html}</div></section><section class="section"><div class="section-head"><div><span class="kicker">Regions</span><h2>Read the map by place first.</h2></div><a class="button" href="/maker-map/">Open maker map</a></div><div class="entry-grid">{''.join(region_cards)}</div></section><section class="section"><div class="section-head"><div><span class="kicker">Relationships</span><h2>Useful trails to investigate.</h2></div><p>Edges are buying clues and research leads, not blanket guarantees for every listing under a name.</p></div><div class="entry-grid">{''.join(relationship_cards)}</div></section><section class="section"><div class="section-head"><div><span class="kicker">Hitohira trail</span><h2>New source-led additions.</h2></div><p>Hitohira adds brand, retailer and story context: Jiro, Morihei, Moki, Daitoku, Tadokoro, Takada, Tetsujin and related source trails.</p></div><div class="entry-grid">{hitohira_html}</div></section><section class="section"><div class="section-head"><div><span class="kicker">Long-form profiles</span><h2>Written spotlights.</h2></div><p>These are the deeper essays. The map database is broader and more current; the essays are where selected makers get full context.</p></div>{cards(posts)}</section><section class="section"><div class="section-head"><div><span class="kicker">Sources</span><h2>Reference trail.</h2></div></div><div class="entry-grid">{source_html}</div></section></main>''' + footer()

def about_page():
    return head('About — Adrichops', 'My line-cook origin story behind Adrichops: sharpening a chipped Shun, buying a Tojiro DP, visiting Japan and starting a personal knife notebook.', '/about/', '/assets/img/about-line-cook.svg') + header('About') + '''<main id="main-content" class="page"><section class="collection-hero"><span class="kicker">About</span><h1>Line cook first. Knife nerd after.</h1><p>Adrichops exists because practical cooking turned into my long-running curiosity about edges, steel, makers and the quiet pleasure of a tool that does exactly what it should.</p></section><section class="story-strip about-story-strip"><div class="story-card"><h2>About me</h2><p>I spent a couple of years as a line cook during college. It was not romantic. It was hot, repetitive, fast, occasionally chaotic, and exactly the kind of environment where a knife stops being an object and becomes a daily working tool.</p><p>That time lit the fuse. I remember learning how to sharpen the Damascus Kai Shun my manager had, mostly because the poor thing had chips that needed help. I watched YouTube instructionals, made mistakes, raised burrs badly, removed burrs worse, and slowly learned that sharpness is not magic. It is contact, pressure, patience and a little humility.</p><p>Then I bought my first Japanese knife: a Tojiro DP gyuto in VG10. I used it for the rest of my time as a line cook, then kept cooking with it afterwards while learning more about knife skills, sharpening, steel and why some tools feel alive on a board.</p><p>Last year I visited Japan, met makers and people connected to the craft, including Takada-san and the people at Baba Hamono. That trip made the interest sharper. Japanese knives are not only tools, and they are not only art objects. The best ones sit in the useful middle: functional art that earns its place by cutting food.</p><p>I want the reviews here to come from experience where I have it, and from clear source trails where I am still learning. This site is also a record of that learning: a place to keep sharing what I find as this passion keeps growing.</p><p>Adrichops is the place I built to explain that to friends without turning every dinner into a lecture.</p></div></section><section class="section"><div class="section-head"><div><span class="kicker">How the site works</span><h2>Experience and sources, clearly labelled.</h2></div></div><div class="entry-grid"><div class="entry-card"><span class="eyebrow">Owned</span><strong>Personal experience is labelled.</strong><p>When I own or use a knife long term, the article says so.</p></div><div class="entry-card"><span class="eyebrow">Researched</span><strong>Research briefs describe their evidence.</strong><p>Product notes use published sources unless personal use is explicitly stated.</p></div><div class="entry-card"><span class="eyebrow">Affiliate</span><strong>Links are disclosed.</strong><p>Referral links may earn commission. They do not change the stated caveats.</p></div></div></section></main>''' + footer()

def disclosure_page():
    return head('Disclosure — Adrichops', 'Affiliate disclosure, review integrity, source policy and correction policy for Adrichops.', '/disclosure/') + header('Disclosure') + '''<main id="main-content" class="page"><section class="collection-hero"><span class="kicker">Disclosure</span><h1>Affiliate links, source trails and review integrity.</h1><p>Adrichops may use affiliate links. My goal is to make recommendations useful without pretending every product has been personally tested.</p></section><article class="article-body"><h2>Amazon Associates statement</h2><p>As an Amazon Associate I earn from qualifying purchases.</p><h2>How links work</h2><p>Some product links may be affiliate links to Amazon or other retailers. If you buy through them, Adrichops may earn a commission at no extra cost to you.</p><h2>Independent retailer links</h2><p>Cleancut links are ordinary product links. Adrichops has no partnership with Cleancut and receives no commission from these links. A recommendation does not imply a commercial relationship. Tool Finder labels each retailer link separately; Amazon searches are affiliate links. Independent shop links include referral tags naming Adrichops and the page or product. These can help a retailer identify referred visits in its analytics, but do not create a partnership, commission entitlement or guaranteed attribution. No quiz answers or personal identifiers are included.</p><h2>Status labels</h2><p><strong>Owned</strong> means I have personal long-term experience with the item. <strong>Research brief</strong> means the article is based on published specifications and linked retailer information, without a personal hands-on test. <strong>Maker profile</strong> means the piece is about context, style and buying considerations, not a guarantee about every individual knife.</p><h2>Source policy</h2><p>Article pages include a source trail where useful. Maker pages support product specifications and workshop history; specialist retailers provide listing details; technical references support explanations of materials and care. Forum observations should link to the relevant discussion and are not treated as controlled tests or consensus. Personal observations are identified separately.</p><h2>Corrections</h2><p>If a specification, maker attribution, steel, heat-treatment note or retailer detail changes, the article should be corrected. Knife information moves; the site should not pretend otherwise.</p></article></main>''' + footer()

def privacy_page():
    return head('Privacy — Adrichops', 'Privacy notes for Adrichops local storage, feedback, newsletter signup, saved notes, theme settings and affiliate links.', '/privacy/') + header('') + '''<main id="main-content" class="page"><section class="collection-hero"><span class="kicker">Privacy</span><h1>Small site, small data footprint.</h1><p>Adrichops uses local browser storage for theme choice, saved notes, Tool Finder state and Kit Builder selections. Feedback and newsletter forms are stored server-side so they can be read later.</p></section><article class="article-body"><h2>Local storage</h2><p>The theme toggle, saved articles, Tool Finder choices and Kit Builder deck may be stored in your browser. That data stays on your device.</p><h2>Feedback</h2><p>If you submit the feedback form, the site stores the satisfaction score, optional comment, page URL and browser user-agent. This is used to understand what content is useful and what needs correction.</p><h2>Newsletter</h2><p>If you sign up for the newsletter, the site stores your email address, signup page and signup time. You can ask to be removed when newsletter sending is added.</p><h2>Affiliate links</h2><p>External retailers may collect their own analytics or referral data after you leave Adrichops.</p><h2>Future analytics</h2><p>If analytics are added later, this page should be updated before launch.</p></article></main>''' + footer()

def kit_builder_page():
    return head('Kit Builder — Adrichops', 'Create a custom ten-slot knife kit deck with drag-and-drop cards for knives, stones, strops, boards, storage and utensils.', '/kit-builder/', '/assets/img/knife-roll.svg') + header('Kit Builder') + """<main id="main-content" class="page"><section class="collection-hero"><span class="kicker">Interactive kit builder</span><h1>Build your kit.</h1><p>Drag cards from the database into the ten-slot deck, then drag slotted cards around to rearrange the order. Cards carry practical attributes like edge length, steel or material, handle type and knife profile. The kit saves locally in your browser.</p></section><section class="kit-builder" data-kit-builder><aside class="kit-summary-panel"><div class="section-head"><div><span class="kicker">Your kit</span><h2>10-slot deck.</h2></div><p>Start with fewer knives than the internet wants, then add the support gear that keeps them sharp: stone, strop, board and storage. Drag cards directly between the database and the slots.</p></div><div class="kit-summary" data-kit-summary></div><div class="kit-status" data-kit-status></div><div class="kit-control-row"><button class="button primary" type="button" data-kit-starter>Load starter kit</button><button class="button" type="button" data-kit-clear>Clear kit</button><button class="button" type="button" data-kit-copy>Copy summary</button><button class="button" type="button" data-kit-export>Export JSON</button><button class="button" type="button" data-kit-story-export>Export Story PNG</button></div></aside><div class="kit-builder-board"><section class="kit-library-panel"><div class="section-head"><div><span class="kicker">Available cards</span><h2>Knife and kit database.</h2></div><p>Drag a card into any open slot, or click Add to use the active slot.</p></div><div class="kit-control-row"><input class="search-input" type="search" placeholder="Search knife, gyuto, VG10, Shapton…" data-kit-search><select data-kit-category aria-label="Filter by category"></select><select data-kit-profile aria-label="Filter by profile"></select><select data-kit-steel aria-label="Filter by steel"></select></div><div class="kit-library-grid" data-kit-library></div></section><section class="kit-slots-panel" data-kit-drop-zone><div class="section-head"><div><span class="kicker">Available slots</span><h2>Your deck.</h2></div><p>Drop cards anywhere on this deck. Filled slots can still be dragged onto another slot to reorder the kit.</p></div><p class="kit-drop-note">Desktop: drag and drop. Mobile fallback: select a slot, then tap Add on a card.</p><div class="kit-slots" data-kit-slots></div></section></div></section></main><script src="/assets/js/kit-builder.js" defer></script>""" + footer()

def blog_page(posts):
    by_id = {p['id']: p for p in posts}
    start = [by_id[key] for key in ['victorinox-tojiro-takamura-comparison', 'who-made-your-japanese-knife', 'king-vs-shapton-starter-stones-guide'] if key in by_id]
    return head('Blog - Adrichops', 'Beginner guides, maker stories and practical kitchen knife notes.', '/blog/') + header('Blog') + f'''<main id="main-content" class="page blog-page"><section class="collection-hero"><span class="kicker">The notebook</span><h1>Blog</h1><p>Start with your kitchen. Get curious about the craft.</p></section><section class="section beginner-reads"><div class="section-head"><h2>Start here</h2></div>{cards(start)}</section><section class="section"><div class="section-head"><h2>All articles</h2><span>{len(posts)} notes</span></div><div class="blog-controls"><label>Search articles<input type="search" class="search-input" data-blog-search placeholder="Try sharpening, Tojiro or Sakai"></label><label>Topic<select data-blog-topic><option value="all">All topics</option><option value="buying">Buying your first tools</option><option value="sharpening">Sharpening and care</option><option value="makers">Makers and craft</option></select></label></div><p data-blog-count role="status"></p><div data-blog-articles>{article_summary_list(posts)}</div></section></main><script src="/assets/js/blog.js" defer></script>''' + footer()
def recommendations_page(posts):
    return head('Tool Finder - Adrichops', 'Compare a small knife shortlist by size, spending priorities and care habits. Add a 1000-grit stone or board if needed.', '/tool-finder/') + header('Tool Finder') + f'''<main id="main-content" class="page tool-finder-page"><section class="collection-hero"><span class="kicker">A practical first kit</span><h1>Tool Finder</h1><p>Find a knife for your cooking, blade size and care habits. The shortlist includes recurring TrueChefKnives suggestions, checked against product details. Add care tools only if needed.</p></section>{finder_markup()}<p class="affiliate-note">Independent shop links, including Cleancut, carry no commission. Referral tags identify Adrichops to the retailer; they contain no personal information or quiz answers. As an Amazon Associate I earn from qualifying purchases. Amazon links are labelled affiliate searches for a specific model; check the exact item and seller. Check current prices, delivery and any import charges with the retailer. <a href="/disclosure/">How I choose recommendations</a></p></main>''' + footer()
def shops_page(shops):
    return head('Recommended shops — Adrichops', 'Recommended knife shops and retailer source trails for Japanese kitchen knives, maintenance gear and maker research.', '/shops/', '/assets/img/shop-cleancut.svg') + header('Shops') + f'''<main id="main-content" class="page"><section class="collection-hero"><span class="kicker">Recommended shops</span><h1>Shops worth checking.</h1><p>Retailers for comparing models, dimensions and care information. Check current stock, shipping and return terms before buying.</p></section><section class="section"><div class="section-head"><div><span class="kicker">Retailers</span><h2>Start here.</h2></div><p>Exact stock changes quickly. Treat these as shop/source starting points, then check dimensions, steel, maker notes, return terms and shipping before buying.</p></div>{shop_cards(shops)}</section></main>''' + footer()

def maker_suggestion_dialog():
    return '''<dialog class="suggestion-dialog" data-maker-suggestion-dialog aria-hidden="true" aria-labelledby="maker-suggestion-title">
  <div class="suggestion-panel">
    <header>
      <div><span class="kicker">Maker map</span><h2 id="maker-suggestion-title">Suggest a change.</h2></div>
      <button class="icon-button" type="button" data-maker-suggestion-close aria-label="Close suggestion form">×</button>
    </header>
    <form class="maker-suggestion-form" data-maker-suggestion-form action="/api/maker-suggestions" method="post">
      <div class="form-grid two">
        <label class="field-label">Your email<input type="email" name="submitter_email" autocomplete="email" required placeholder="you@example.com"></label>
        <label class="field-label">Your name<input type="text" name="submitter_name" autocomplete="name" maxlength="120" placeholder="Optional"></label>
      </div>
      <div class="form-grid two">
        <label class="field-label">Change type<select name="request_type" required>
          <option value="add_node">Add maker / shop / line</option>
          <option value="edit_node">Edit existing node</option>
          <option value="add_relationship">Add relationship edge</option>
          <option value="edit_relationship">Edit relationship edge</option>
          <option value="source_correction">Source or attribution correction</option>
        </select></label>
        <label class="field-label">Region id<input type="text" name="region_id" maxlength="120" placeholder="sakai, sanjo, echizen..."></label>
      </div>
      <fieldset class="form-fieldset"><legend>Node fields</legend>
        <div class="form-grid two">
          <label class="field-label">Node id<input type="text" name="node_id" maxlength="160" placeholder="sakai-nakagawa-satoshi"></label>
          <label class="field-label">Display name<input type="text" name="node_name" maxlength="180" placeholder="Satoshi Nakagawa"></label>
          <label class="field-label">Role<select name="role">
            <option value="">Choose if relevant</option>
            <option>Blacksmith</option>
            <option>Sharpener</option>
            <option>Polisher</option>
            <option>Sharpener / polisher</option>
            <option>Handle maker</option>
            <option>Workshop</option>
            <option>Brand</option>
            <option>Line / brand</option>
            <option>Retailer</option>
          </select></label>
          <label class="field-label">Aliases<input type="text" name="aliases" maxlength="300" placeholder="Comma-separated pseudonyms or spellings"></label>
        </div>
        <label class="field-label">Specialty<textarea name="specialty" rows="3" maxlength="800" placeholder="What should the profile say?"></textarea></label>
        <label class="field-label">Known lines<textarea name="famous_lines" rows="2" maxlength="600" placeholder="Comma-separated lines, brands or collaborations"></textarea></label>
      </fieldset>
      <fieldset class="form-fieldset"><legend>Relationship edge fields</legend>
        <div class="form-grid two">
          <label class="field-label">From node id<input type="text" name="relationship_from" maxlength="160" placeholder="teacher, smith, workshop..."></label>
          <label class="field-label">To node id<input type="text" name="relationship_to" maxlength="160" placeholder="student, sharpener, line..."></label>
          <label class="field-label">Relationship type<select name="relationship_kind">
            <option value="">Choose if relevant</option>
            <option value="student">Student / lineage</option>
            <option value="apprenticeship">Apprenticeship</option>
            <option value="works-at">Works at / workshop</option>
            <option value="smith-to-sharpener">Smith to sharpener</option>
            <option value="line-collaboration">Line collaboration</option>
            <option value="brand-to-line">Brand to line</option>
            <option value="alias">Alias / pseudonym</option>
            <option value="regional-peer">Regional peer</option>
          </select></label>
          <label class="field-label">Edge label<input type="text" name="relationship_label" maxlength="180" placeholder="student, works at, forged for..."></label>
        </div>
        <label class="field-label">Relationship detail<textarea name="relationship_detail" rows="3" maxlength="900" placeholder="Short context for the edge."></textarea></label>
      </fieldset>
      <fieldset class="form-fieldset"><legend>Source trail</legend>
        <div class="form-grid two">
          <label class="field-label">Source label<input type="text" name="source_label" maxlength="180" placeholder="Hitohira profile, KKF post, retailer page..."></label>
          <label class="field-label">Source URL<input type="url" name="source_url" maxlength="600" placeholder="https://..."></label>
          <label class="field-label">Confidence<select name="confidence">
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="low">Low / community sourced</option>
          </select></label>
        </div>
      </fieldset>
      <label class="field-label">Notes<textarea name="notes" rows="4" maxlength="1400" placeholder="Anything I should know before approving this?"></textarea></label>
      <input type="hidden" name="page_url" data-current-url>
      <input type="hidden" name="pathname" data-current-path>
      <label class="bot-field" aria-hidden="true">Website<input type="text" name="website" tabindex="-1" autocomplete="off"></label>
      <div class="form-row"><button class="button primary" type="submit">Send suggestion</button><p class="form-status" data-form-status aria-live="polite"></p></div>
    </form>
  </div>
</dialog>'''

def explore_page():
    return head('Explore deck — Adrichops', 'A tactile flickable card-navigation view for Adrichops articles, maker spotlights, reviews and recommendations.', '/explore/') + header('') + '''<main id="main-content" class="page"><section class="collection-hero"><span class="kicker">Card navigation</span><h1>Explore the deck.</h1><p>Browse Adrichops like a stack of knife cards. Choose a section, then flick the active card left or right to move through reviews, maker spotlights and recommendations.</p></section><section class="explore-layout" data-explore-deck><nav class="deck-nav" data-deck-nav aria-label="Deck sections"></nav><div class="card-stage"><div class="card-stage-head"><div><span class="kicker">Active stack</span><h2 data-stage-title>Reviews</h2><p data-stage-dek>Choose a section to load the stack.</p></div><div class="deck-controls" aria-label="Card controls"><button class="deck-control-button" type="button" data-deck-prev aria-label="Previous card">‹</button><span class="deck-counter" data-deck-counter>1 / 1</span><button class="deck-control-button" type="button" data-deck-next aria-label="Next card">›</button></div></div><p class="deck-hint">Flick the top card left or right. Arrow keys and the buttons work too.</p><div class="card-stack" data-card-stack tabindex="0" aria-live="polite"></div></div><aside class="deck-preview" data-deck-preview></aside></section></main><script src="/assets/js/explore-deck.js" defer></script>''' + footer()

def maker_map_page(graph):
    count = sum(len(r.get('nodes', [])) for r in graph.get('regions', []))
    return head('Maker map - Adrichops', 'Explore Japanese knife makers, their roles and the relationships behind your knife.', '/maker-map/') + header('Maker map') + f'''<main id="main-content" class="page maker-map-page"><section class="map-intro"><div><span class="kicker">People behind the edge</span><h1>Maker map</h1><p>The people, places and relationships behind Japanese kitchen knives.</p></div><button class="button" type="button" data-maker-suggestion-open>Suggest changes</button></section>
<section class="maker-explorer" data-maker-explorer aria-label="Maker explorer">
<div class="map-controls"><label>Search makers<input class="search-input" type="search" data-maker-search placeholder="Name, alias or knife line"></label><label>Region<select data-maker-region><option value="">All regions</option></select></label><label>Role<select data-maker-role><option value="">All roles</option><option value="blacksmith">Blacksmith</option><option value="sharpener">Sharpener</option><option value="polisher">Polisher</option><option value="handle maker">Handle maker</option><option value="workshop">Workshop</option><option value="brand">Brand</option></select></label><div class="map-view-switch" role="group" aria-label="View"><button type="button" data-map-view="map" aria-pressed="true">Map</button><button type="button" data-map-view="directory" aria-pressed="false">Directory</button></div></div>
<div class="map-role-key" aria-label="Maker role colour legend"><span class="map-key-heading">Makers</span><div class="map-legend"><span style="--key-color:#ff776b">Blacksmith</span><span style="--key-color:#efbd49">Sharpener</span><span style="--key-color:#61d6cb">Sharpener / polisher</span><span style="--key-color:#cfa3ff">Handle maker</span><span style="--key-color:#6bb7ff">Workshop / brand</span></div></div>\n<div class="map-workspace"><div class="map-main"><div class="map-toolbar"><button class="button small" type="button" data-map-back disabled>All regions</button><span data-map-caption role="status">{count} makers and workshops</span><div class="map-zoom"><button type="button" data-map-zoom="out" aria-label="Zoom out" title="Zoom out"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><line x1="21" x2="16.65" y1="21" y2="16.65"/><line x1="8" x2="14" y1="11" y2="11"/></svg></button><button type="button" data-map-zoom="fit" aria-label="Fit graph" title="Fit graph"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 3H5a2 2 0 0 0-2 2v3"/><path d="M21 8V5a2 2 0 0 0-2-2h-3"/><path d="M3 16v3a2 2 0 0 0 2 2h3"/><path d="M16 21h3a2 2 0 0 0 2-2v-3"/></svg></button><button type="button" data-map-zoom="in" aria-label="Zoom in" title="Zoom in"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><line x1="21" x2="16.65" y1="21" y2="16.65"/><line x1="11" x2="11" y1="8" y2="14"/><line x1="8" x2="14" y1="11" y2="11"/></svg></button></div></div><div data-region-grid class="region-picker"></div><div data-maker-canvas class="maker-canvas" role="group" aria-label="Maker relationships. The Directory view lists every maker and their connections."></div><div data-maker-directory class="maker-directory" hidden></div><p class="map-load-status" data-map-status role="status">Loading makers...</p><details class="map-key" open><summary>Relationship colours</summary><div class="map-legend"><span style="--key-color:#56ce8b">Training / family</span><span style="--key-color:#6bb7ff">Workshop</span><span style="--key-color:#efbd49">Smith / sharpener</span><span style="--key-color:#ff968a">Collaboration</span><span style="--key-color:#61d6cb">Alias</span><span style="--key-color:#aeb8c3">Regional connection</span></div><p>Arrows follow the named relationship. Dashed edges are community reports or relationships still needing a direct source. Dashed node borders identify makers connected from another region.</p></details></div>
<aside class="maker-profile" data-maker-profile tabindex="-1"><h2>Meet the makers</h2><p>Explore a region or search for someone you know.</p><p><a href="/blog/who-made-your-japanese-knife/">New here? How a Japanese knife is made →</a></p></aside></div>
<p class="map-location-note">Region markers show approximate regional locations, not individual workshop addresses.</p>
</section></main>{maker_suggestion_dialog()}<script src="{asset_url('assets/js/maker-geography.js')}" defer></script><script src="/assets/vendor/cytoscape-3.33.1.min.js" defer></script><script src="{asset_url('assets/js/maker-graph.js')}" defer></script><script src="{asset_url('assets/js/mobile-viewer.js')}" defer></script>''' + footer()

def knife_anatomy_page():
    return head('Knife anatomy - Adrichops', 'An interactive 3D gyuto glossary in English and Japanese: blade geometry, steel layers and handle parts.', '/knife-anatomy/') + header('Knife anatomy') + f'''
<main id="main-content" class="anatomy-page" data-knife-study>
<header class="anatomy-heading"><div><span class="kicker">Explore the knife</span><h1>Knife anatomy</h1></div><p><span lang="ja">牛刀</span> / Gyuto<br><small>Wide bevel / lacquer-style handle / 刃物</small></p></header>
<div class="anatomy-toolbar"><div class="anatomy-segments" role="group" aria-label="Construction view"><button type="button" data-knife-view="whole" aria-pressed="true">Wide-bevel knife</button><button type="button" data-knife-view="layers" aria-pressed="false">Steel layers</button></div><label><input type="checkbox" data-knife-points checked> Anatomy points</label><label><input type="checkbox" data-knife-tang> Reveal tang</label><div class="anatomy-tools"><button type="button" data-knife-reset aria-label="Reset view" title="Reset view"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 11a9 9 0 1 1 2.7 6.4M3 4v7h7"/></svg></button><button type="button" data-knife-spin aria-label="Rotate knife automatically" title="Rotate knife automatically" aria-pressed="false"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m16 3 4 4-4 4M20 7H9a6 6 0 0 0-6 6m5 8-4-4 4-4M4 17h11a6 6 0 0 0 6-6"/></svg></button></div></div>
<section class="anatomy-workspace" aria-label="Interactive knife study"><div class="knife-scene" data-knife-scene role="group" aria-label="3D gyuto. All parts are also selectable in the terminology list."><p class="knife-loading" data-knife-loading role="status">Loading gyuto...</p><div class="knife-hotspots" data-knife-hotspots></div><div class="knife-tooltip" id="knife-tooltip" data-knife-tooltip role="tooltip" hidden></div></div><aside class="knife-inspector" data-knife-inspector aria-live="polite"></aside></section>
<p class="anatomy-scope">Hover or focus a point for its name; select it for the full explanation. On mobile, tap Interact with model first. This unbranded wide-bevel gyuto uses sample 刃物 (hamono) lettering. The shinogi and the cladding boundary are different features.</p>
<section class="anatomy-glossary" aria-label="Knife terminology"><div class="anatomy-glossary-head"><h2>Japanese knife vocabulary</h2><label>Find a term<input type="search" data-knife-search placeholder="English, Japanese or romaji"></label></div><div class="anatomy-term-groups" data-knife-terms></div><p data-knife-empty hidden>No matching terms.</p></section>
<details class="anatomy-sources"><summary>References and model notes</summary><p>Original procedural illustration with proportions informed by a 240 mm Kagekiyo gyuto. The model carries no maker branding; 刃物 simply means cutting tools. It is an illustration rather than a measured replica. Steel layers are separated only in the construction view. Terminology can vary between workshops.</p><ul><li><a href="https://www.japaneseknifeimports.com/collections/gesshin-kagekiyo/products/gesshin-kagekiyo-240mm-blue-1-wa-gyuto" target="_blank" rel="noopener">Gyuto shape and proportion reference</a></li><li><a href="https://knifewear.com/en-us/blogs/articles/kitchen-knife-anatomy-explained-spine-belly-choil-and-more" target="_blank" rel="noopener">Knifewear: knife anatomy</a></li><li><a href="https://sharpedgeshop.com/blogs/knives-101/parts-of-japanese-kitchen-knife" target="_blank" rel="noopener">SharpEdge: blade and handle parts</a></li><li><a href="https://www.tophamknifeco.com/advanced-chef-knife-grinds/" target="_blank" rel="noopener">Topham Knife Co: wide-bevel geometry</a></li></ul></details>
</main><script type="importmap">{{"imports":{{"three":"/assets/vendor/three-0.180.0/three.module.min.js"}}}}</script><script type="module" src="{asset_url('assets/js/knife-anatomy.js')}"></script><script src="{asset_url('assets/js/mobile-viewer.js')}" defer></script>''' + footer()
def guide_index(posts):
    guides = [p for p in posts if p.get('type') != 'Review brief' and p.get('type') != 'Maker spotlight']
    return collection_page('Guides', 'Sharpening, maintenance, steel, profiles, boards, stones and Japanese knife culture.', '', guides, '/guides/', 'Research-led guides under eight minutes, with practical caveats and source trails.')

def who_for(post):
    typ = post.get('type')
    if post.get('bestFor'):
        return post.get('bestFor')
    if typ == 'Maker spotlight':
        return 'Readers trying to understand a maker before chasing stock or hype.'
    if typ == 'Review brief':
        return 'Readers comparing practical buying options before clicking a retailer link.'
    return 'Readers who want the practical version before going deeper.'

def who_skip(post):
    typ = post.get('type')
    if str(post.get('status','')).startswith('Owned'):
        return 'These are observations about my own knife, not a controlled comparison or a guarantee about current production.'
    if typ == 'Maker spotlight':
        return 'Skip buying by name alone. Read dimensions, grind notes, steel, retailer measurements and owner context first.'
    if typ == 'Review brief':
        return 'This article uses published sources. It does not include my own hands-on test.'
    if post.get('category') == 'sharpening':
        return 'Skip buying more gear until burr formation, pressure and deburring make sense.'
    if post.get('category') == 'maintenance':
        return 'For damaged blades or specialist knives, get advice specific to the knife.'
    return 'Check model-specific details with the maker or retailer before buying.'

def maintenance_pairing(post):
    text = []
    title = (post.get('title','') + ' ' + post.get('category','') + ' ' + post.get('steel','')).lower()
    if post.get('category') == 'maintenance' and 'board' in title:
        text.append('Follow the exact board’s washing, temperature and drying instructions.')
        text.append('Check that the board fits your workspace, sink and storage.')
    elif 'nakiri' in title or 'vegetable' in title:
        text.append('Board: Hasegawa, Asahi or hinoki if you accept the care trade-off.')
        text.append('Stone: Shapton 1000 or King 1000 before polishing higher.')
    elif 'carbon' in title or 'aogami' in title or 'white' in title:
        text.append('Care: wipe during prep, dry fully, accept patina and avoid damp storage.')
        text.append('Board: use a suitable wood or food-grade plastic board. Avoid glass and stone.')
    elif 'sharpen' in title or 'stone' in title or 'grit' in title:
        text.append('Routine: one medium-grit stone, controlled pressure and burr removal. A strop is optional.')
    elif post.get('type') == 'Review brief':
        text.append('Stone: one reliable 1000 grit stone is enough to start.')
        text.append('Use a stable cutting board and protect the edge in storage.')
    else:
        text.append('Maintenance: hand wash, dry, store safely and match the board to the edge.')
    return text

def article_html(post, all_posts):
    related = [p for p in all_posts if p['id'] != post['id'] and (p.get('category') == post.get('category') or p.get('type') == post.get('type'))][:4]
    specs = post.get('specs') or {}
    if not specs:
        specs = {'Type': post.get('type',''), 'Steel': post.get('steel',''), 'Best for': post.get('bestFor',''), 'Length': post.get('length','')}
    spec_html = ''.join(f'<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k,v in specs.items() if v)
    source_html = ''.join(f'<a href="{esc(s.get("url","#"))}" target="_blank" rel="noopener"><strong>{esc(s.get("name","Source"))}</strong><span>{esc(s.get("type","Source"))} — {esc(s.get("note",""))}</span></a>' for s in (post.get('sourceTrail') or [])[:8]) or '<p>No source trail added yet.</p>'
    product_html = ''
    if post.get('products'):
        product_cards = []
        for pr in post['products']:
            affiliate = pr.get('affiliate', 'amazon.' in pr.get('url',''))
            rel = 'sponsored nofollow noopener' if affiliate else 'noopener'
            label = 'Ad · Affiliate link. May earn commission.' if affiliate else 'Independent link · No commission.'
            href = retailer_url(pr.get('url','#'), affiliate, 'article', post['id'])
            product_cards.append(f'<div class="product-card"><strong>{esc(pr.get("name"))}</strong><p>{esc(pr.get("note"))}</p><a class="button" href="{esc(href)}" target="_blank" rel="{rel}">{esc(pr.get("cta","View product"))}</a><p class="link-disclosure">{label}</p></div>')
        product_html = '<h2>Retailer links</h2><p>Check the exact model, seller and delivered price. Marketplace searches can include unrelated items.</p><div class="product-grid">' + ''.join(product_cards) + '</div>'
    comparison_html = ''
    if post.get('comparison'):
        comparison_html = '<section class="knife-comparison" aria-label="Knife comparison"><h2>Compare the trade-offs</h2>'
        for item in post['comparison']:
            details = ''.join(f'<div><dt>{esc(label)}</dt><dd>{esc(value)}</dd></div>' for label,value in item['details'].items())
            comparison_html += f'<article class="comparison-card"><h3>{esc(item["name"])}</h3><dl>{details}</dl></article>'
        comparison_html += '</section>'
    reading_html = '<div class="related-list">' + ''.join(f'<a href="{esc(link["url"])}">{esc(link["title"])}</a>' for link in post.get('readingLinks',[])) + '</div>' if post.get('readingLinks') else ''
    body_sections = []
    for sec in post.get('body') or []:
        if sec.get('heading','').lower() == 'takeaways':
            continue
        body_sections.append(f'<h2>{esc(sec.get("heading"))}</h2>' + ''.join(f'<p>{esc(par)}</p>' for par in sec.get('paragraphs') or []))
    article_body_html = (body_sections[0] + comparison_html + ''.join(body_sections[1:])) if body_sections else comparison_html
    takeaways = ''.join(f'<li>{esc(t)}</li>' for t in post.get('takeaways') or [])
    take_html = f'<h2>Takeaways</h2><ul>{takeaways}</ul>' if takeaways else ''
    rel_html = ''.join(f'<a href="{p["route"]}">{esc(p["title"])}</a>' for p in related)
    maintenance = ''.join(f'<li>{esc(t)}</li>' for t in maintenance_pairing(post))
    maintenance_html = f'<div class="aside-card"><h3>Care</h3><ul>{maintenance}</ul></div>' if post.get('type') == 'Review brief' else ''
    decision_html = f'<section class="decision-box"><div><b>Who this is for</b><p>{esc(who_for(post))}</p></div><div><b>Limits of this article</b><p>{esc(who_skip(post))}</p></div></section>' if post.get('type') == 'Review brief' else ''
    hero_item = {
        'caption': post.get('imageCaption') or post.get('heroCaption'),
        'credit': post.get('imageCredit') or post.get('heroCredit'),
        'creditUrl': post.get('imageCreditUrl') or post.get('heroCreditUrl'),
    }
    hero_figure_class = ' class="fit-contain"' if post.get('imageFit') == 'contain' else ''
    gallery_html = ''
    if post.get('gallery'):
        gallery_items = ''.join(
            f'<figure>{image_tag(g.get("src") or g.get("image") or "", g.get("alt") or g.get("caption") or "Article image", lazy=True)}{image_credit_html(g)}</figure>'
            for g in post.get('gallery') or []
            if g.get('src') or g.get('image')
        )
        if gallery_items:
            gallery_html = f'<div class="article-gallery">{gallery_items}</div>'
    schema = {'@context':'https://schema.org','@type':'Article','headline':post.get('title'),'description':post.get('summary'),'author':{'@type':'Person','name':'Adrian'},'datePublished':post.get('date'),'image':absolute_image(post.get('heroImage','assets/img/hero-gyuto.svg'))}
    status_class = 'owned' if str(post.get('status','')).startswith('Owned') else ''
    return head(f"{post.get('title')} — Adrichops", post.get('summary') or post.get('deck') or '', post.get('route','/'), site_path(post.get('heroImage','assets/img/hero-gyuto.svg')), schema) + header('') + f'''<main id="main-content" class="article-page"><article><div class="breadcrumbs"><a href="/">Home</a><span>/</span><a href="/blog/">Blog</a><span>/</span><span>{esc(post.get('type','Note'))}</span></div><header class="article-hero"><span class="kicker">{esc(post.get('type','Note'))}</span><h1>{esc(post.get('title'))}</h1><p class="summary">{esc(post.get('summary') or post.get('deck'))}</p><div class="article-meta"><span class="status-pill {status_class}">{esc(post.get('status',''))}</span><span class="status-pill">{esc(post.get('readTime',''))}</span><button class="button" type="button" data-save-post="{esc(post.get('id'))}">Save</button><button class="button" type="button" data-copy-link>Copy link</button></div></header><div class="article-layout"><aside class="article-sidebar"><div class="aside-card"><h3>Verdict</h3><p>{esc(post.get('verdict') or 'Useful when matched to the right cook, board and maintenance routine.')}</p></div><div class="aside-card"><h3>Specs / context</h3><dl class="spec-list">{spec_html}</dl></div>{maintenance_html}<div class="aside-card"><h3>Source trail</h3><p>{esc(post.get('sourceMode','Source-led note.'))}</p><div class="source-list">{source_html}</div></div></aside><div class="article-body"><figure{hero_figure_class}>{image_tag(post.get('heroImage','assets/img/hero-gyuto.svg'), post.get('heroAlt','Article illustration'))}{image_credit_html(hero_item)}</figure>{gallery_html}{f'<p class="pullquote">{esc(post.get("pullQuote"))}</p>' if post.get('pullQuote') else ''}{decision_html}{article_body_html}{take_html}{reading_html}{product_html}<h2>Related notes</h2><div class="related-list">{rel_html}</div></div></div></article></main>''' + footer()

def redirect_page(target, title='Redirecting'):
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="refresh" content="0;url={target}"><title>{esc(title)}</title><link rel="canonical" href="{target}"></head><body><p><a href="{target}">Continue to {esc(target)}</a></p></body></html>'

def main():
    posts = load_posts()
    maker_graph = load_maker_graph()
    shops = load_shops()
    # Save regenerated manifest
    for p in posts:
        p['route'] = p.get('route') or route_for(p)
    (ROOT / 'data' / 'posts.json').write_text(json.dumps({'posts': posts}, ensure_ascii=False, indent=2), encoding='utf-8')
    remove_public_path('/editing-guide/')
    remove_public_path('/editing-guide.html')
    remove_public_path('/knife-photos/')
    remove_public_path('/whats-in-my-roll/')
    # Core pages
    write('/index.html', home(posts, shops))
    write('/about/', about_page())
    write('/disclosure/', disclosure_page())
    write('/privacy/', privacy_page())
    write('/kit-builder/', kit_builder_page())
    write('/tool-finder/', recommendations_page(posts))
    write('/knife-finder/', redirect_page('/tool-finder/', 'Tool Finder'))
    write('/shops/', shops_page(shops))
    write('/explore/', explore_page())
    write('/maker-map/', maker_map_page(maker_graph))
    write('/knife-anatomy/', knife_anatomy_page())
    write('/blog/', blog_page(posts))
    # Articles + old /posts redirects
    for p in posts:
        write(p['route'], article_html(p, posts))
        write(f'/posts/{p["id"]}/', redirect_page(p['route'], p['title']))
        if p.get('legacyRoute') and p['legacyRoute'] != p['route']:
            write(p['legacyRoute'], redirect_page(p['route'], p['title']))
    # Old URLs redirects
    write('/about.html', redirect_page('/about/', 'About'))
    write('/reviews/', redirect_page('/blog/', 'Blog'))
    write('/reviews.html', redirect_page('/blog/', 'Blog'))
    write('/guides/', redirect_page('/blog/', 'Blog'))
    write('/guides.html', redirect_page('/blog/', 'Blog'))
    write('/maker-spotlight/', redirect_page('/blog/', 'Blog'))
    write('/maker-spotlight.html', redirect_page('/blog/', 'Blog'))
    write('/makers.html', redirect_page('/blog/', 'Blog'))
    write('/recommendations/', redirect_page('/tool-finder/', 'Tool Finder'))
    write('/recommendations.html', redirect_page('/tool-finder/', 'Tool Finder'))
    write('/knife-finder.html', redirect_page('/tool-finder/', 'Tool Finder'))
    write('/shops.html', redirect_page('/shops/', 'Shops'))
    write('/knife-photos/', redirect_page('/maker-map/', 'Maker map'))
    write('/knife-photos.html', redirect_page('/maker-map/', 'Maker map'))
    write('/roll.html', redirect_page('/kit-builder/', 'Kit Builder'))
    write('/disclosure.html', redirect_page('/disclosure/', 'Disclosure'))
    write('/privacy.html', redirect_page('/privacy/', 'Privacy'))
    write('/kit.html', redirect_page('/kit-builder/', 'Kit Builder'))
    write('/kit-builder.html', redirect_page('/kit-builder/', 'Kit Builder'))
    write('/build-roll/', redirect_page('/kit-builder/', 'Kit Builder'))
    write('/build-roll.html', redirect_page('/kit-builder/', 'Kit Builder'))
    write('/explore.html', redirect_page('/explore/', 'Explore deck'))
    post_redirect = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Redirecting — Adrichops</title></head><body><p>Redirecting…</p><script>fetch('/data/posts.json').then(r=>r.json()).then(d=>{const id=new URLSearchParams(location.search).get('id')||location.hash.slice(1);const p=(d.posts||[]).find(x=>x.id===id||x.slug===id);location.replace(p?p.route:'/');}).catch(()=>location.replace('/'));</script></body></html>'''
    write('/post.html', post_redirect)
    # 404
    write('/404.html', head('Page not found — Adrichops', 'The requested Adrichops page could not be found.', '/404.html') + header('') + '<main id="main-content" class="page"><section class="collection-hero"><span class="kicker">404</span><h1>Lost edge.</h1><p>This page is not in the kit. Try the blog, Tool Finder or search.</p><p><a class="button primary" href="/">Back home</a></p></section></main>' + footer())
    # sitemap
    urls = ['/', '/about/', '/maker-map/', '/knife-anatomy/', '/blog/', '/disclosure/', '/tool-finder/', '/privacy/'] + [p['route'] for p in posts]
    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'  <url><loc>{BASE_URL.rstrip()}{u}</loc></url>\n' for u in urls) + '</urlset>\n'
    (ROOT / 'sitemap.xml').write_text(sitemap, encoding='utf-8')
    (ROOT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n', encoding='utf-8')

if __name__ == '__main__':
    main()
