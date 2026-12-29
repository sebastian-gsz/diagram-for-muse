# diagram-for-muse

[![License](https://img.shields.io/github/license/sebastian-gsz/diagram-for-muse)](../LICENSE)

**Español** | [English](README.en.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [한국어](README.ko.md)

Diagramas de arquitectura / stack / sistemas / infraestructura con logotipos
reales de marca, cajas de grupo etiquetadas y flechas ortogonales — adaptados
de [caru-ini/stack-diagram](https://github.com/caru-ini/stack-diagram) (MIT)
para Muse.

> **Estructura del repositorio.** La skill vive en el subdirectorio
> [`diagram-for-muse/`](../diagram-for-muse/SKILL.md) (allí están `SKILL.md`,
> `scripts/`, `assets/` y `references/`); la raíz del repo guarda este README,
> `CHANGELOG.md`, `CONTRIBUTING.md`, `LICENSE`, el directorio `docs/` con las
> versiones completas del README por idioma y el directorio `examples/` con
> diagramas construidos con la propia skill. Para instalar la skill, copia
> solo el subdirectorio, como se explica abajo.

## Qué cambió respecto a stack-diagram

| Área | Original | Esta adaptación |
|---|---|---|
| Entrega principal | HTML autocontenido, PNG mediante render local | **El propio HTML, como artifact/widget de Muse** — el usuario ve el diagrama directamente, sin necesidad de un PNG para verlo |
| PNG | `render_png.py` con Playwright + Chromium (obligatorio) | Captura del HTML construido con **el propio navegador de Muse** (vía principal); `render_png.py` es solo un **fallback opcional** |
| SVG | — (no existía) | **`diagram-for-muse/scripts/to_svg.py`** convierte el HTML construido en un SVG independiente (tema claro, solo biblioteca estándar) |
| Requisito de instalación | Python 3.9+ **y Playwright + Chromium** (~700 MB) | **Solo Python 3.9+, solo biblioteca estándar** para `build.py` / `fetch_icons.py` / `share.py` |
| draw.io | `to_drawio.py`, necesita Playwright | El mismo script, **opcional, sin probar en la ruta de Muse**, necesita Playwright solo si se usa |
| Iconos | svgl → devicon → gilbarbara (jsDelivr) | La misma cadena, más espejos: **unpkg para Lucide** (`unpkg.com/lucide-static/...`) y **raw.githubusercontent.com para gilbarbara/logos**, porque jsDelivr está bloqueado desde algunos hosts |
| Nada eliminado | — | No se eliminó ningún script; `render_png.py`, `to_drawio.py` y `share.py` se conservan y se marcan como opcionales |

## Qué funciona tal cual (sin adaptación)

- `diagram-for-muse/scripts/build.py` — incrusta fuentes e iconos como data URIs en el HTML
- `diagram-for-muse/scripts/fetch_icons.py` — descarga logotipos oficiales (svgl → devicon → gilbarbara, más los paquetes oficiales de AWS/GCP/Azure/K8s/CNCF/Databricks/Tencent/Alibaba)
- `diagram-for-muse/scripts/to_svg.py` — convierte el HTML construido en un SVG independiente (tema claro, solo biblioteca estándar, sin navegador ni Playwright)
- `diagram-for-muse/assets/template.html`, `diagram-for-muse/assets/fonts/`, `diagram-for-muse/assets/generic/` — plantilla, Geist / JetBrains Mono (SIL OFL 1.1), pictogramas genéricos
- `diagram-for-muse/references/geometry.md`, `diagram-for-muse/references/tsx.md` — reglas de disposición, conversión a React/TSX

## Instalación (para cualquier agente de Muse)

```bash
git clone https://github.com/sebastian-gsz/diagram-for-muse.git
cp -r diagram-for-muse/diagram-for-muse ~/workspace/custom-skills/diagram-for-muse
ls ~/workspace/custom-skills/diagram-for-muse/
# debe contener: SKILL.md, assets/, references/, scripts/
python3 --version   # 3.9 o superior; sin pip install, sin Playwright, sin Chromium
```

Luego lee `SKILL.md` y sigue su flujo de trabajo. El nombre de la skill es
`diagram-for-muse`.

## Prueba (no hace falta navegador para la prueba de construcción)

```bash
python3 -m py_compile diagram-for-muse/scripts/*.py
mkdir -p /tmp/diagram-test/icons
python3 diagram-for-muse/scripts/fetch_icons.py /tmp/diagram-test/icons python github
# debe producir archivos .svg y manifest.json
python3 diagram-for-muse/scripts/build.py <your-diagram-draft.html> /tmp/diagram-test/icons /tmp/diagram-test/out.html --fonts diagram-for-muse/assets/fonts
# la construcción falla de forma ruidosa con cualquier token %%ICON_...%% / %%FONT_...%% sin resolver
```

La comprobación con el navegador (artifact/widget en tema claro y oscuro, o
una captura PNG con el propio navegador de Muse) es el paso 5 de `SKILL.md`
y la hace el agente de Muse después de la construcción — no forma parte de
la instalación. Antes de esa comprobación visual, pasa la validación de
geometría:

```bash
python3 diagram-for-muse/scripts/check_diagram.py <your-diagram-draft.html> /tmp/diagram-test/out.html
# comprueba que ninguna flecha cruce la baldosa, el texto de un nodo ni la
# etiqueta de un grupo; que todo extremo de flecha toque el borde de un nodo;
# que no queden tokens %%...%% sin resolver; y que ningún nodo se salga del
# lienzo ni quede a caballo de un grupo. Falla indicando la flecha afectada.
```

## Formatos de salida

- **HTML** (por defecto, principal en Muse): el propio archivo construido. Autocontenido, funciona sin conexión.
- **PNG**: captura del HTML construido con el propio navegador de Muse (tema claro y oscuro).
- **SVG**: un archivo vectorial independiente, derivado del HTML construido. Los iconos SVG van incrustados en línea como SVG anidado (con su `viewBox` y su marcado), no como `<image>` con data URI: así se ven también en visores de Windows (Fotos, vista previa del Explorador, Office, Inkscape), que no cargan imágenes SVG por data URI. Solo los iconos raster (PNG, WebP, JPEG) siguen como `<image>` con data URI, que todos los visores muestran. Solo tema claro; las fuentes no se incrustan (usa Geist y JetBrains Mono si están instaladas en el visor y, si no, la sans-serif / mono genérica del sistema).

```bash
python3 diagram-for-muse/scripts/to_svg.py out.html diagrama.svg
# genera diagrama.svg a partir del HTML construido; falla si quedan
# tokens %%...%% sin resolver o si no hay nodos ni barras de capa
```

## Ejemplos

Diagramas construidos con la propia skill (cada carpeta tiene `gen.py`
reproducible, `mi-diagrama.html`, `out.html` y `diagrama.svg`):

### Muse despliega a producción

![Muse despliega a producción](../examples/muse-despliega-a-produccion/diagrama.svg)

Usuario → Muse → GitHub (pull request) → revisión humana → tests → despliegue
→ producción, con una flecha discontinua de reintento de los tests a Muse.
Muse es "el becario incansable"; producción, "no tocar los viernes".

### Muse, sysadmin de guardia

![Muse, sysadmin de guardia](../examples/muse-sysadmin/diagrama.svg)

Muse entra por Tailscale (VPN) y gestiona un servidor web, una base de datos
y las copias de seguridad, mientras Grafana vigila y avisa solo si es grave.
Todos los servidores son genéricos, sin nombres de host ni datos reales.

## Mantenimiento

Este repositorio lo mantiene su propietario (Lux Sovereign). A partir de
aquí, el propietario lo mantiene actualizado y mejorado; las contribuciones
siguen la misma regla que el proyecto original: solo logotipos oficiales,
nunca recolorear un logotipo, un único archivo HTML autocontenido como
fuente de verdad. Véase [`CONTRIBUTING.md`](../CONTRIBUTING.md) y el
historial en [`CHANGELOG.md`](../CHANGELOG.md).

## Atribución

Basado en [stack-diagram](https://github.com/caru-ini/stack-diagram) de
caru-ini, licencia MIT (véase [`LICENSE`](../LICENSE)). Las fuentes incluidas
tienen licencia SIL OFL 1.1. Los logotipos de marca siguen siendo marcas
registradas de sus propietarios; las fuentes de los iconos se acreditan en
el pie de cada diagrama a partir del `manifest.json` del directorio de
iconos.
