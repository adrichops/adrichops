# Evangelion UI source

Source: Soham Waychal, https://www.ff.bio/ui/evangelion
Retrieved 11 December 2026 from the published shadcn registry:
- https://www.ff.bio/r/eva-hex-field.json
- https://www.ff.bio/r/eva-ui.json
- Badge markup: https://www.ff.bio/ui/evangelion/components/badge
- Card markup: https://www.ff.bio/ui/evangelion/components/card

The registry explicitly provides these files for copying into applications. `hex-field.tsx`, `theme.tsx` and the stylesheet are retained here; the only hex-field changes add a static rendering option and a frame-rate cap for this site's background. Badge, button and card rules are extracted from the upstream base stylesheet by `scripts/build-components.mjs` rather than visually approximated. Site-specific layout and light-theme adjustments live in `assets/css/maker-field.css`. The full upstream stylesheet is kept for attribution and reproducibility, not injected into the whole site.

Run `pnpm install --frozen-lockfile`, then `pnpm run build:components`, followed by the Python site build. React and ReactDOM licences are included with the generated bundle.
