#!/usr/bin/env python3
"""Assemble only public reference files; preserve the separately maintained planner."""
from pathlib import Path
import argparse,shutil
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--japan',required=True,help='Directory containing the currently published Japan planner');a=p.parse_args()
out=Path(a.output).resolve();japan=Path(a.japan).resolve()
if out.exists():raise SystemExit('Use a new output directory to avoid overwriting an existing release.')
if not (japan/'index.html').exists():raise SystemExit('The existing Japan planner is required.')
out.mkdir(parents=True)
for directory in ['makers','collection','terms','about','privacy','maker-map','knife-anatomy','knife-shapes','assets/css','assets/js','assets/fonts','assets/vendor','assets/img/shapes','assets/img/maker-marks','functions']:
 shutil.copytree(ROOT/directory,out/directory)
files=['index.html','404.html','retired.html','about.html','privacy.html','makers.html','knife-photos.html','sitemap.xml','robots.txt','_headers','_redirects','wrangler.toml','data/maker-graph.json','data/maker-marks.json','data/knife-catalogue.json','data/japan-boundary.json','data/knife-shapes.json','data/search.json','assets/brand/mark.svg','assets/brand/wordmark-dark.svg','assets/brand/wordmark-light.svg','assets/img/hero-gyuto.svg']
for file in files:
 dest=out/file;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/file,dest)
shutil.copytree(japan,out/'japan-2027')
print(f'Prepared {sum(p.is_file() for p in out.rglob("*"))} public files in {out}')
