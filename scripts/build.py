#!/usr/bin/env python3
"""Build the free Adrichops maker and knife reference."""
from pathlib import Path
import json, html, datetime, hashlib, sys, shutil
import shape_library
import collection_page
ROOT = Path(__file__).resolve().parents[1]
BASE_URL = 'https://adrichops.pages.dev'
NAV = [('/', 'Maker map'), ('/knife-shapes/', 'Knife shapes'), ('/knife-anatomy/', 'Knife anatomy'), ('/collection/', 'My collection'), ('/about/', 'About')]


def load_maker_graph():
    path = ROOT / 'data' / 'maker-graph.json'
    if not path.exists():
        return {'regions': [], 'sources': []}
    return json.loads(path.read_text(encoding='utf-8'))


def esc(s):
    return html.escape(str(s or ''), quote=True)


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


def head(title, desc, route='/', image='/assets/img/hero-gyuto.svg', schema=None):
    canonical = BASE_URL.rstrip('/') + route
    refinement = asset_url('assets/css/refinement.css')
    viewer_css = '<link rel="stylesheet" href="' + asset_url('assets/css/mobile-viewer.css') + '">' if route in ['/', '/maker-map/', '/knife-anatomy/'] else ''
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
<link rel="icon" href="{asset_url('assets/brand/mark.svg')}" type="image/svg+xml">

<link rel="stylesheet" href="{asset_url('assets/css/site.css')}">
<link rel="stylesheet" href="{refinement}">
{viewer_css}
{anatomy_css}
<link rel="preload" href="/assets/fonts/barlow-condensed-bold.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{asset_url('assets/css/evangelion.css')}">
<link rel="stylesheet" href="{asset_url('assets/css/reference.css')}">
<link rel="stylesheet" href="{asset_url('assets/css/eva-components.css')}">
<link rel="stylesheet" href="{asset_url('assets/css/maker-field.css')}">
<link rel="stylesheet" href="{asset_url('assets/css/reference-ui.css')}">
{schema_tag}
</head>
<body><a class="skip-link" href="#main-content">Skip to content</a>'''


def header(current=''):
    nav = ''.join(f'<a href="{href}" {"aria-current=" + chr(34) + "page" + chr(34) if current==label else ""}>{esc(label)}</a>' for href,label in NAV)
    return f'''<header class="site-header">
  <div class="header-inner">
    <a class="brand" href="/" aria-label="Adrichops home"><img class="brand-logo" src="{asset_url('assets/brand/wordmark-dark.svg')}" alt="Adrichops" width="404" height="113" data-brand-logo data-logo-dark="{asset_url('assets/brand/wordmark-dark.svg')}" data-logo-light="{asset_url('assets/brand/wordmark-light.svg')}"></a>
    <nav class="nav-tabs" id="primary-navigation" data-nav-menu aria-label="Primary navigation">{nav}</nav>
    <div class="header-actions">
      <button class="icon-button menu-button" type="button" data-nav-toggle aria-label="Open navigation menu" aria-expanded="false" aria-controls="primary-navigation"><span aria-hidden="true"></span></button>
      <button class="icon-button" type="button" data-search-open aria-label="Search"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><circle cx="11" cy="11" r="7" stroke="currentColor" stroke-width="2"/><path d="m20 20-3.5-3.5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button>
      <button class="icon-button" type="button" data-theme-toggle aria-label="Toggle light or dark theme"></button>
    </div>
  </div>
</header>'''


def write(path, content):
    for english,japanese in [('Knife shapes','包丁の形'),('Knife anatomy','包丁の構造'),('My collection','包丁の記録')]:
        content=content.replace('<h1>'+english+'</h1>','<h1>'+english+' <span class="heading-jp" lang="ja">// '+japanese+'</span></h1>')
    path = ROOT / path.lstrip('/')
    if path.suffix == '':
        path = path / 'index.html'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


def redirect_page(target, title='Redirecting'):
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="refresh" content="0;url={target}"><title>{esc(title)}</title><link rel="canonical" href="{target}"></head><body><p><a href="{target}">Continue to {esc(target)}</a></p></body></html>'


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
          <option value="add_node">Add a maker, workshop or line</option>
          <option value="edit_node">Correct a maker</option>
          <option value="add_relationship">Add a connection</option>
          <option value="edit_relationship">Correct a connection</option>
          <option value="source_correction">Source or attribution correction</option>
        </select></label>
        <label class="field-label">Region (if known)<input type="text" name="region_id" maxlength="120" placeholder="sakai, sanjo, echizen..."></label>
      </div>
      <fieldset class="form-fieldset"><legend>Maker details</legend>
        <div class="form-grid two">
          <label class="field-label">Maker identifier (optional)<input type="text" name="node_id" maxlength="160" placeholder="sakai-nakagawa-satoshi"></label>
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
      <fieldset class="form-fieldset"><legend>Connections (if relevant)</legend>
        <div class="form-grid two">
          <label class="field-label">First maker’s identifier (optional)<input type="text" name="relationship_from" maxlength="160" placeholder="teacher, smith, workshop..."></label>
          <label class="field-label">Second maker’s identifier (optional)<input type="text" name="relationship_to" maxlength="160" placeholder="student, sharpener, line..."></label>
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
          <label class="field-label">Connection label<input type="text" name="relationship_label" maxlength="180" placeholder="student, works at, forged for..."></label>
        </div>
        <label class="field-label">Relationship detail<textarea name="relationship_detail" rows="3" maxlength="900" placeholder="How are these people connected?"></textarea></label>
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


def maker_map_page(graph, route="/maker-map/"):
    count = sum(len(r.get('nodes', [])) for r in graph.get('regions', []))
    return head('Maker map - Adrichops', 'A knife lover’s map of Japanese makers, their teachers, workshops and collaborations.', route) + header('Maker map') + f'''<main id="main-content" class="page maker-map-page"><section class="map-intro"><div><span class="kicker">BY A KNIFE LOVER, FOR KNIFE LOVERS</span><h1>Maker map <span class="heading-jp" lang="ja">// 職人関係図</span></h1><p>I’m Adrian, a knife lover fascinated by who studied with whom and how makers and workshops connect. This map brings together information scattered across interviews, shop pages and community discussions. I hope it helps other knife lovers explore those relationships and spot connections we haven’t documented yet. Sources are linked, uncertain relationships are marked, and contributions are welcome.</p></div><button class="button" type="button" data-maker-suggestion-open>Suggest changes</button></section>
<section class="maker-explorer" data-maker-explorer aria-label="Maker explorer">
<div class="eva-panel-title">MAKER NETWORK <span lang="ja">// 職人のつながり</span><span class="eu-badge" data-variant="mint">{count} makers</span></div>
<div class="map-controls"><label>Search makers<input class="search-input" type="search" data-maker-search placeholder="Name, alias or knife line"></label><label>Region<select data-maker-region><option value="">All regions</option></select></label><label>Role<select data-maker-role><option value="">All roles</option><option value="blacksmith">Blacksmith</option><option value="sharpener">Sharpener</option><option value="polisher">Polisher</option><option value="handle maker">Handle maker</option><option value="workshop">Workshop</option><option value="brand">Brand</option></select></label><div class="map-view-switch" role="group" aria-label="View"><button class="eu-btn" type="button" data-map-view="map" aria-pressed="true">Japan map</button><button class="eu-btn" type="button" data-map-view="directory" aria-pressed="false">Directory</button></div></div>
<div class="map-role-key" aria-label="Maker role shape and colour legend"><span class="map-key-heading">ROLES <span lang="ja">// 役割</span></span><div class="map-legend"><span class="eu-badge" data-variant="amber"><i class="role-symbol" data-role="blacksmith" aria-hidden="true"></i>Blacksmith</span><span class="eu-badge" data-variant="blue"><i class="role-symbol" data-role="sharpener" aria-hidden="true"></i>Sharpener</span><span class="eu-badge" data-variant="mint"><i class="role-symbol" data-role="polisher" aria-hidden="true"></i>Polisher / sharpener</span><span class="eu-badge" data-variant="monolith"><i class="role-symbol" data-role="handle" aria-hidden="true"></i>Handle maker</span><span class="eu-badge" data-variant="emergency"><i class="role-symbol" data-role="workshop" aria-hidden="true"></i>Workshop</span><span class="eu-badge" data-variant="emergency"><i class="role-symbol" data-role="brand" aria-hidden="true"></i>Brand</span></div></div>\n<div class="map-workspace"><div class="map-main"><div class="map-toolbar"><button class="button small" type="button" data-map-back disabled>All regions</button><span data-map-caption role="status">{count} makers and workshops</span><div class="map-zoom"><button type="button" data-map-zoom="out" aria-label="Zoom out" title="Zoom out"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><line x1="21" x2="16.65" y1="21" y2="16.65"/><line x1="8" x2="14" y1="11" y2="11"/></svg></button><button type="button" data-map-zoom="fit" aria-label="Fit graph" title="Fit graph"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 3H5a2 2 0 0 0-2 2v3"/><path d="M21 8V5a2 2 0 0 0-2-2h-3"/><path d="M3 16v3a2 2 0 0 0 2 2h3"/><path d="M16 21h3a2 2 0 0 0 2-2v-3"/></svg></button><button type="button" data-map-zoom="in" aria-label="Zoom in" title="Zoom in"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><line x1="21" x2="16.65" y1="21" y2="16.65"/><line x1="11" x2="11" y1="8" y2="14"/><line x1="8" x2="14" y1="11" y2="11"/></svg></button></div></div><div data-region-grid class="region-picker"></div><div data-maker-canvas class="maker-canvas" role="group" aria-label="Maker relationships. The Directory view lists every maker and their connections."></div><div data-maker-directory class="maker-directory" hidden></div><p class="map-load-status" data-map-status role="status">Loading makers...</p><details class="map-key" open><summary>CONNECTIONS <span lang="ja">// 関係</span></summary><div class="map-legend"><span class="eu-badge" data-variant="mint">Training / family</span><span class="eu-badge" data-variant="blue">Workshop</span><span class="eu-badge" data-variant="amber">Smith / sharpener</span><span class="eu-badge" data-variant="emergency">Collaboration</span><span class="eu-badge" data-variant="monolith">Alias</span><span class="eu-badge" data-variant="neutral">Regional connection</span></div><p>Arrows follow the named relationship. Dashed edges are community reports or relationships still needing a direct source. Dashed node borders identify makers connected from another region.</p></details></div>
<aside class="maker-profile eu-episode-card" data-maker-profile tabindex="-1"><h2>Meet the makers</h2><p>Explore a region or search for someone you know.</p><p>A blacksmith forges and heat-treats the blade. A sharpener shapes its geometry and edge. A workshop or brand can bring several people’s work together.</p></aside></div>
<p class="map-location-note">Choose a region on the Japan map to explore its makers and relationships. Pins show regional centres, not individual workshop addresses. Artisan shapes and colours are explained in the legend.</p>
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


def footer():
    return f'''<dialog class="search-dialog" data-search-dialog aria-hidden="true" aria-label="Search Adrichops"><div class="search-panel"><header><input data-search-input type="search" aria-label="Search makers and shapes" placeholder="A maker, shape or region…"><button class="icon-button" type="button" data-search-close aria-label="Close search">×</button></header><div class="search-results" data-search-results aria-live="polite"></div></div></dialog><footer class="footer"><div class="footer-inner"><p>Adrichops · A free knife reference, by Adrian.</p><nav class="footer-links"><a href="/maker-map/">Makers</a><a href="/knife-shapes/">Shapes</a><a href="/knife-anatomy/">Anatomy</a><a href="/collection/">My collection</a><a href="/about/">About</a><a href="/privacy/">Privacy</a></nav></div></footer><script src="{asset_url('assets/js/main.js')}" defer></script><script src="{asset_url('assets/js/photo-reveal.js')}" defer></script></body></html>'''

def about_page():
    return head('About — Adrichops','A personal, free reference for knife makers, shapes and anatomy.','/about/')+header('About')+'''<main id="main-content" class="page prose-page"><p class="catalogue-label">About the project</p><h1>I’m Adrian.</h1><p class="prose-lead">I spent a couple of years working as a line cook during college. That is where my interest in knives started.</p><p>I learned to sharpen on my manager’s chipped Shun, then bought a Tojiro DP gyuto. I used it through the rest of my time in the kitchen and kept it afterwards. It arrived very thin and sharp, but the unfinished spine could get uncomfortable during long sessions.</p><p>A trip to Japan brought me to Takada-san and the people at Baba Hamono. I wanted a place to keep track of the makers, workshops and connections I was learning about. Adrichops grew out of that.</p><h2>What you’ll find here</h2><p>The maker map follows people and their relationships. The shape library explains the silhouettes. The anatomy viewer helps put names to the parts of a knife.</p><p>Everything is free to use. There are no affiliate links, paid placements or product rankings.</p><h2>Interface</h2><p>The badges, buttons and card styles use <a href="https://www.ff.bio/ui/evangelion">Evangelion UI by Soham Waychal</a>, adapted for this reference.</p><h2>Sources and corrections</h2><p>References are attached to maker profiles and shape entries. Community reports are marked where a direct source is still missing. Names, workshop relationships and knife terminology can be complicated; a label here is not the final word.</p><p>If something in the maker map needs correcting, use its “Suggest changes” button. Include a source if you have one.</p><a class="button" href="/maker-map/">Open the maker map</a></main>'''+footer()

def privacy_page():
    return head('Privacy — Adrichops','How the free Adrichops reference handles browser preferences and maker corrections.','/privacy/')+header('')+'''<main id="main-content" class="page prose-page"><p class="catalogue-label">Privacy</p><h1>What the site stores</h1><h2>Browsing</h2><p>No account is needed to browse the reference. Your light or dark theme preference is saved in your browser. Shape filters appear in the page address so you can share a filtered view. Searches and filters are not submitted to an advertising service.</p><h2>Your collection</h2><p>Collection accounts are optional and start private. We store your username, a salted password hash, a hashed recovery code and the knife details you enter in Cloudflare’s database. We do not ask for an email address. A secure sign-in cookie lasts up to 30 days; signing out revokes it. Short-lived, hashed request identifiers help limit repeated sign-in attempts.</p><p>Keep your recovery code safe: it is the way to reset a forgotten password. You can export your knife records or permanently delete your account and its collection from Account settings. If you choose Public, your username and all saved knife details appear on a shareable collection page. Switching back to Private makes that page unavailable to visitors, though copies previously saved by others cannot be recalled. Your password and recovery code are never shown publicly. Collection records are not added to the maker directory or shape library.</p><h2>Maker corrections</h2><p>If you send a suggestion, the site stores the email address, optional name, correction details and source links you supply, along with the page address and submission time. These are used to review the correction.</p><h2>Earlier versions of the site</h2><p>The newsletter and feedback forms have been retired. Previously submitted information has not been deleted as part of the redesign. Old finder and saved-article preferences may remain on your device; clearing this site’s browser data removes them.</p><h2>Hosting and external references</h2><p>Cloudflare hosts this site and processes requests to serve its pages. External references take you to independently operated websites with their own privacy policies. Adrichops does not add affiliate or referral tracking to those links.</p></main>'''+footer()

def main():
    graph = load_maker_graph()
    # Retired public output is removed; source history remains recoverable in Git.
    retired = ['blog','posts','guides','reviews','recommendations','tool-finder','knife-finder','kit-builder','shops','explore','disclosure','maker-spotlight','whats-in-my-roll','build-roll']
    for name in retired:
        path=ROOT/name
        if path.is_dir(): shutil.rmtree(path)
    for path in ROOT.glob('*.html'):
        path.unlink()
    for filename in ['posts.json','products.json','finder.json','finder-research.json','kit-items.json','roll-items.json','recommended-shops.json','post-images.json']:
        (ROOT/'data'/filename).unlink(missing_ok=True)
    for filename in ['blog.js','finder.js','kit-builder.js','explore-deck.js']:
        (ROOT/'assets/js'/filename).unlink(missing_ok=True)
    write('/index.html', maker_map_page(graph, '/'))
    write('/knife-shapes/', shape_library.catalogue(sys.modules[__name__]))
    for shape in shape_library.SHAPES:
        write('/knife-shapes/'+shape['id']+'/',shape_library.entry(sys.modules[__name__],shape))
    write('/maker-map/',maker_map_page(graph))
    write('/knife-anatomy/',knife_anatomy_page())
    write('/about/',about_page())
    write('/privacy/',privacy_page())
    write('/collection/',collection_page.page(sys.modules[__name__]))
    for old,target in [('about.html','/about/'),('privacy.html','/privacy/'),('makers.html','/maker-map/'),('knife-photos.html','/maker-map/')]:
        write('/'+old,redirect_page(target))
    write('/404.html', head('Page not found — Adrichops','This page is no longer available.','/404.html')+header('')+'<main id="main-content" class="page prose-page"><h1>Page not found</h1><p>Try the <a href="/maker-map/">maker map</a> or <a href="/knife-shapes/">shape library</a>.</p></main>'+footer())
    write('/retired.html', head('This section has closed — Adrichops','Adrichops is now a free reference for knife makers, shapes and anatomy.','/retired.html')+header('')+'<main id="main-content" class="page prose-page"><h1>This section has closed.</h1><p>Adrichops is now a free reference for makers, knife shapes and anatomy. The blog, shopping tools and affiliate links have been removed.</p><p><a class="button" href="/knife-shapes/">Browse knife shapes</a> <a class="button" href="/maker-map/">Explore makers</a></p></main>'+footer())
    search=[{'title':k['name'],'summary':k['description']+' '+k['use'],'type':'Knife shape','route':'/knife-shapes/'+k['id']+'/','keywords':k['japanese']+' '+k['note']} for k in shape_library.SHAPES]
    seen=set()
    for region in graph['regions']:
        for n in region['nodes']:
            if n['id'] in seen: continue
            seen.add(n['id'])
            search.append({'title':n['name'],'summary':n.get('specialty',''),'type':n.get('role','Maker'),'route':'/maker-map/?maker='+n['id'],'keywords':' '.join([region['name'],n.get('role',''),' '.join(n.get('aliases',[])),' '.join(n.get('famousLines',[]))])})
    (ROOT/'data/search.json').write_text(json.dumps({'entries':search},ensure_ascii=False,indent=2)+'\n')
    urls=['/','/maker-map/','/knife-shapes/','/knife-anatomy/','/collection/','/about/','/privacy/']+['/knife-shapes/'+k['id']+'/' for k in shape_library.SHAPES]
    (ROOT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'<url><loc>{BASE_URL}{u}</loc></url>\n' for u in urls)+'</urlset>\n')
    (ROOT/'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n')
    print(f'Built {len(urls)} reference pages; {len(search)} searchable makers and shapes.')

if __name__ == '__main__':
    main()
