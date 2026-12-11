# Adrichops

A free reference for Japanese knife makers, blade shapes and anatomy. The blog, buying tools, affiliate links and newsletter have been retired.

## Build

Run `python3 scripts/build.py`, then `python3 scripts/check_reference.py`. The build uses only the Python standard library.

- `data/knife-shapes.json`: shape descriptions, documented maker links, photograph credits and licences.
- `scripts/shape_library.py`: catalogue and detail pages, with direct maker-profile links.
- `assets/img/shapes`: verified photographs, served locally without third-party embeds.
- `data/maker-graph.json`: makers, workshops, relationships and sources.
- `assets/css/reference.css`: current presentation, layered over the existing theme.
- `assets/brand/wordmark-dark.svg` and `wordmark-light.svg`: outlined wordmarks; no font dependency.

## Publishing

Assemble an explicit public release with `python3 scripts/prepare_release.py --output /tmp/adrichops-release-NEW --japan /path/to/current-published-japan-planner`. Supply the current published Japan planner, maintained separately. The script refuses to overwrite an existing release directory. Never deploy the entire working directory: historical content, drafts and local notes are not public assets.

Publish the assembled folder with Cloudflare Pages, project `adrichops`, production branch `main`, using the named `adrichops` authentication profile. Keep the existing D1 binding and maker-suggestion service. The retired routes return HTTP 410; historic source remains in Git. Previously collected submissions have not been erased.

Photographs show individual examples, not a universal profile. Common length ranges and naming distinctions are explained in each entry. External links are reference sources and have no affiliate or referral tags.

## Photograph reuse

Keep the visible photographer credit, original-source link and licence link whenever a photo is used. `data/knife-shapes.json` records each photo’s title, source, download URL, author, licence, dimensions and changes. Commons photos use CC BY-SA; the two Zahocho photographs use **CC BY-NC-ND 2.0**, appropriate to this non-commercial site, and must remain unmodified. Reassess those two before any future commercial use. All photos are displayed uncropped. A traditional single-bevel kiritsuke photo remains pending; that entry links to a photographed example instead of substituting a different shape. The honesuki photo is a Masahiro honesuki, not the curved boning knife incorrectly labelled honesuki in some image catalogues.

## Knife collections

`/collection/` supports username/password accounts, one-time recovery codes, and per-account public/private collections (private by default). Visitors can view only opted-in public collections at `/collection/?user=USERNAME`. All mutations require a session and same-origin JSON requests. Passwords use salted scrypt (N=16,384, r=8, p=5; 16 MiB); session and recovery tokens are stored as SHA-256 hashes. Sign-in cookies are Secure, HttpOnly and SameSite=Lax. Account and IP-derived throttles expire after 15 minutes. No email delivery service is required. Keep the recovery code: there is no email reset fallback.

The collection function idempotently creates its own tables through the existing `ADRICHOPS_DB` binding on first use. It never resets existing records. The SQL files in `migrations/` also document the schema and can be applied in order when database-admin access is available. For local testing, apply them with Wrangler `d1 execute --local`, run `wrangler pages dev . --port 8065`, then `python3 scripts/check_collections.py`. The integration test uses disposable local accounts and deletes them. Never point it at a live site. Users can edit/remove knives, export JSON and delete their account; public visibility can be revoked immediately, but previously saved third-party copies cannot be recalled.

The wordmark uses condensed outlines derived from Bodoni Moda (OFL in `assets/fonts/`), matching the supplied tall serif reference. Knife photos retain their original files and credits; a reversible CSS overlay fades on hover or can be toggled with the adjacent button on touch screens.

## Maker map homepage and EVA-UI components

The homepage now opens the maker map, with a region hex field and a searchable maker directory. `/maker-map/` and existing maker deep links continue to work. Hex tiles represent regions, not geographic coordinates. Role and connection colours follow the EVA-UI badge palette; source confidence remains explicit.

The actual `EvaHexField` React component and theme source are retained in `components/evangelion/`, along with upstream styles and source URLs. Badge/button/card CSS is extracted from that source. Build with `pnpm install --frozen-lockfile`, `pnpm run build:components`, then `python3 -B scripts/build.py`. The generated component bundle is local, with no runtime CDN dependency. Animation is opt-in, capped at 20 fps, hidden when reduced motion is requested, and skips drawing offscreen. Mobile initially shows six regions and can expand to all 26; the interactive relationship graph keeps its scroll-protection gate.
