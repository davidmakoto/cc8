# Context Graph explainer

Source for the illustrated explainer of `docs/spec-context-graph.md`.

- `mock.html`: static UI mockup with sample data; `#state` in the URL picks the screen.
- `shoot.cjs`: renders each mockup state to `shots/<state>.png` (1440×900 at 2×) with Playwright.
- `build.py`: writes `index.html`, the explainer page with inline SVG diagrams.

Regenerate:

```bash
node shoot.cjs                 # PNG screenshots (ignored by git)
python3 -c "from PIL import Image; import glob; [Image.open(p).convert('RGB').save(p[:-4]+'.webp','WEBP',quality=84,method=6) for p in glob.glob('shots/*.png')]"
python3 build.py               # index.html
```

`shots/drag-close.webp` is a crop of `drag.png` at (1120, 564, 2112, 1384).
