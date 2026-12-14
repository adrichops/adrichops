# Growing the maker reference

Add entries when there is something useful to document. There is no target profile length and no automatic biography generation.

- `data/maker-graph.json` remains the shared identity and relationship source for the map and profile pages.
- `data/maker-profiles.json` holds selected editorial introductions, dated milestones, notes and questions still to check. Every factual addition needs source IDs attached to that specific note. `checked` means when those notes were reviewed, not that every historical map claim has been reverified.
- `data/knife-catalogue.json` holds exact versions. Keep IDs stable once published because personal collection records link to them. Add a new ID for a materially different knife; do not repurpose an old ID.
- Use manufacturer information where available; name the retailer when its listing supplies the details. Do not infer a named sharpener from a brand or a smith from a different steel in the same range. Regional proximity is not apprenticeship or collaboration.
- `nominal_length` is the published size. Retailer measurements belong under `reference_measurements`, with their measurement location. Never add `length`, `height` or `taper_*` defaults: those fields belong to the owner's record. Imported identity details can be edited by the owner, and a reference can be unlinked.
- Do not include live prices, availability promises, affiliate parameters, or copied marketing descriptions. Existing photos retain their own attribution; these records do not imply permission to reuse retailer images.
- Keep missing information missing. Community aliases and uncertain connections must remain provisional until a direct source supports them.

Build with `python3 -B scripts/build.py`. Check with `python3 -B scripts/check_catalogue.py` and `python3 -B scripts/check_reference.py`. The local API integration check is `scripts/check_collections.py` (Wrangler on port 8065, disposable local accounts). Assemble releases with `scripts/prepare_release.py` and preserve the existing Japan planner.

The first catalogue contains eight variants across Takamura, Tojiro and Takada no Hamono. Additional researched profile notes cover those three and Ashi Hamono. Other makers retain concise reference entries, explicitly marked as in progress.
