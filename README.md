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
