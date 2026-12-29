# diagram-for-muse

[![License](https://img.shields.io/github/license/sebastian-gsz/diagram-for-muse)](../LICENSE)

**English** | [Español](README.es.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [한국어](README.ko.md)

Cloud-architecture / stack / system / infrastructure diagrams with real
brand logos, labelled group boxes and orthogonal arrows — adapted from
[caru-ini/stack-diagram](https://github.com/caru-ini/stack-diagram) (MIT)
for Muse.

> **Repository layout.** The skill lives in the
> [`diagram-for-muse/`](../diagram-for-muse/SKILL.md) subdirectory (that is
> where `SKILL.md`, `scripts/`, `assets/` and `references/` are); the repo
> root holds this README, `CHANGELOG.md`, `CONTRIBUTING.md`, `LICENSE`, the
> `docs/` directory with the full README versions per language, and the
> `examples/` directory with diagrams built with the skill itself. To install
> the skill, copy only that subdirectory, as explained below.

## What changed vs. stack-diagram

| Area | Original | This adaptation |
|---|---|---|
| Primary delivery | Self-contained HTML, PNG via local render | **The HTML itself, as a Muse artifact/widget** — the user sees the diagram directly, without needing a PNG to look at it |
| PNG | `render_png.py` with Playwright + Chromium (required) | Screenshot of the built HTML with **Muse's own browser** (primary route); `render_png.py` is only an **optional fallback** |
| SVG | — (did not exist) | **`diagram-for-muse/scripts/to_svg.py`** converts the built HTML into a standalone SVG (light theme, standard library only) |
| Install requirement | Python 3.9+ **and Playwright + Chromium** (~700 MB) | **Python 3.9+ only, standard library** for `build.py` / `fetch_icons.py` / `share.py` |
| draw.io | `to_drawio.py`, needs Playwright | The same script, **optional, untested in the Muse path**, needs Playwright only if used |
| Icons | svgl → devicon → gilbarbara (jsDelivr) | The same chain, plus mirrors: **unpkg for Lucide** (`unpkg.com/lucide-static/...`) and **raw.githubusercontent.com for gilbarbara/logos**, because jsDelivr is blocked from some hosts |
| Nothing removed | — | No script was deleted; `render_png.py`, `to_drawio.py` and `share.py` are kept and marked as optional |

## What works as-is (no adaptation needed)

- `diagram-for-muse/scripts/build.py` — embeds fonts and icons as data URIs in the HTML
- `diagram-for-muse/scripts/fetch_icons.py` — downloads official logos (svgl → devicon → gilbarbara, plus the official AWS/GCP/Azure/K8s/CNCF/Databricks/Tencent/Alibaba packages)
- `diagram-for-muse/scripts/to_svg.py` — converts the built HTML into a standalone SVG (light theme, standard library only, no browser or Playwright needed)
- `diagram-for-muse/assets/template.html`, `diagram-for-muse/assets/fonts/`, `diagram-for-muse/assets/generic/` — template, Geist / JetBrains Mono (SIL OFL 1.1), generic pictograms
- `diagram-for-muse/references/geometry.md`, `diagram-for-muse/references/tsx.md` — layout rules, React/TSX conversion

## Install (for any Muse agent)

```bash
git clone https://github.com/sebastian-gsz/diagram-for-muse.git
cp -r diagram-for-muse/diagram-for-muse ~/workspace/custom-skills/diagram-for-muse
ls ~/workspace/custom-skills/diagram-for-muse/
# must contain: SKILL.md, assets/, references/, scripts/
python3 --version   # 3.9 or higher; no pip install, no Playwright, no Chromium
```

Then read `SKILL.md` and follow its workflow. The skill's name is
`diagram-for-muse`.

## Test (no browser needed for the build test)

```bash
python3 -m py_compile diagram-for-muse/scripts/*.py
mkdir -p /tmp/diagram-test/icons
python3 diagram-for-muse/scripts/fetch_icons.py /tmp/diagram-test/icons python github
# must produce .svg files and manifest.json
python3 diagram-for-muse/scripts/build.py <your-diagram-draft.html> /tmp/diagram-test/icons /tmp/diagram-test/out.html --fonts diagram-for-muse/assets/fonts
# build fails loudly on any unresolved %%ICON_...%% / %%FONT_...%% token
```

The browser check (artifact/widget in light and dark themes, or a PNG
screenshot with Muse's own browser) is step 5 of `SKILL.md` and is done by
the Muse agent after the build — it is not part of the install. Before that
visual check, run the geometry validation:

```bash
python3 diagram-for-muse/scripts/check_diagram.py <your-diagram-draft.html> /tmp/diagram-test/out.html
# checks that no arrow crosses a node tile, node text or group label; that
# every arrow end touches a node border; that no %%...%% tokens are left
# unresolved; and that no node leaves the canvas or straddles a group
# border. It fails naming the affected arrow.
```

## Output formats

- **HTML** (default, primary in Muse): the built file itself. Self-contained, works offline.
- **PNG**: screenshot of the built HTML with Muse's own browser (light and dark themes).
- **SVG**: a standalone vector file, derived from the built HTML. SVG icons are inlined as nested SVG (with their `viewBox` and markup), not as `<image>` with a data URI: that way they also render in Windows viewers (Photos, Explorer preview, Office, Inkscape), which do not load SVG images from data URIs. Only raster icons (PNG, WebP, JPEG) stay as `<image>` with a data URI, which every viewer shows. Light theme only; fonts are not embedded (it uses Geist and JetBrains Mono if installed on the viewer, otherwise the system's generic sans-serif / monospace).

```bash
python3 diagram-for-muse/scripts/to_svg.py out.html diagrama.svg
# generates diagrama.svg from the built HTML; fails if any
# %%...%% tokens are left unresolved or there are no nodes or layer bars
```

## Examples

Diagrams built with the skill itself (each folder has a reproducible
`gen.py`, `mi-diagrama.html`, `out.html` and `diagrama.svg`):

### Muse deploys to production

![Muse deploys to production](../examples/muse-despliega-a-produccion/diagrama.svg)

User → Muse → GitHub (pull request) → human review → tests → deploy →
production, with a dashed retry edge from the tests back to Muse. Muse is
"the intern who never sleeps"; production is "don't touch on Fridays".

### Muse, sysadmin on call

![Muse, sysadmin on call](../examples/muse-sysadmin/diagrama.svg)

Muse connects through Tailscale (VPN) and manages a web server, a database
and the backups, while Grafana watches and only alerts when it is serious.
All servers are generic, with no hostnames or real data.

## Maintenance

This repository is maintained by its owner (Lux Sovereign). From here on,
the owner keeps it updated and improved; contributions follow the same rule
as the original project: official logos only, never recolour a logo, a
single self-contained HTML file as the source of truth. See
[`CONTRIBUTING.md`](../CONTRIBUTING.md) and the history in
[`CHANGELOG.md`](../CHANGELOG.md).

## Attribution

Based on [stack-diagram](https://github.com/caru-ini/stack-diagram) by
caru-ini, MIT license (see [`LICENSE`](../LICENSE)). The bundled fonts are
SIL OFL 1.1. Brand logos remain the trademarks of their owners; icon
sources are credited in each diagram's footer from the icons directory's
`manifest.json`.
