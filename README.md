# diagram-for-muse

[![License](https://img.shields.io/github/license/sebastian-gsz/diagram-for-muse)](LICENSE)

**Español** | [English](docs/README.en.md) | [日本語](docs/README.ja.md) | [简体中文](docs/README.zh-CN.md) | [한국어](docs/README.ko.md)

Diagramas de arquitectura / stack / sistemas / infraestructura con logotipos
reales de marca, cajas de grupo etiquetadas y flechas ortogonales — adaptados para Muse.

La skill vive en el subdirectorio [`diagram-for-muse/`](diagram-for-muse/SKILL.md)
(`SKILL.md`, `scripts/`, `assets/`, `references/`). La documentación completa
está en [`docs/`](docs/): [`README.es.md`](docs/README.es.md)
(español), [`README.en.md`](docs/README.en.md) (inglés),
[`README.ja.md`](docs/README.ja.md) (japonés),
[`README.zh-CN.md`](docs/README.zh-CN.md) (chino simplificado) y
[`README.ko.md`](docs/README.ko.md) (coreano).

## Instalación (para cualquier agente de Muse)

```bash
git clone https://github.com/sebastian-gsz/diagram-for-muse.git
cp -r diagram-for-muse/diagram-for-muse ~/workspace/custom-skills/diagram-for-muse
ls ~/workspace/custom-skills/diagram-for-muse/
# debe contener: SKILL.md, assets/, references/, scripts/
python3 --version   # 3.9 o superior; sin pip install, sin Playwright, sin Chromium
```

Luego lee `SKILL.md` y sigue su flujo de trabajo. Solo hace falta Python 3.9+
con la biblioteca estándar: la entrega principal es el propio HTML
autocontenido, y el PNG se captura con el navegador de Muse. También hay un
conversor a SVG (`diagram-for-muse/scripts/to_svg.py`, tema claro, solo
biblioteca estándar).

![Muse despliega a producción](examples/muse-despliega-a-produccion/diagrama.svg)

_Portada: Muse despliega a producción — del usuario a producción pasando por GitHub, revisión humana y tests. Los dos ejemplos completos están más abajo, en [Ejemplos](#ejemplos). Todos los diagramas del repositorio pasan `diagram-for-muse/scripts/check_diagram.py`, que impide flechas sobre texto y extremos de flecha sueltos._

## Ejemplos

Diagramas construidos con la propia skill, en [`examples/`](examples/) (cada
carpeta tiene `gen.py` reproducible, `mi-diagrama.html`, `out.html` y
`diagrama.svg`):

### Muse despliega a producción

![Muse despliega a producción](examples/muse-despliega-a-produccion/diagrama.svg)

Usuario → Muse → GitHub (pull request) → revisión humana → tests → despliegue
→ producción, con reintento desde los tests. Muse es "el becario
incansable"; producción, "no tocar los viernes".

### Muse, sysadmin de guardia

![Muse, sysadmin de guardia](examples/muse-sysadmin/diagrama.svg)

Muse entra por Tailscale (VPN) y gestiona un servidor web, una base de datos
y las copias de seguridad, mientras Grafana vigila y avisa solo si es grave.
Servidores genéricos, sin nombres de host ni datos reales.

## Estructura del repositorio

```
diagram-for-muse/    la skill: SKILL.md, scripts/, assets/, references/
docs/                README completo por idioma: README.es.md, README.en.md, README.ja.md, README.zh-CN.md, README.ko.md
examples/            diagramas de ejemplo construidos con la propia skill
CHANGELOG.md         historial de versiones
CONTRIBUTING.md      cómo colaborar
LICENSE              MIT
```

El historial de cambios está en [`CHANGELOG.md`](CHANGELOG.md) y las normas
para colaborar en [`CONTRIBUTING.md`](CONTRIBUTING.md). Este repositorio lo
mantiene su propietario (Lux Sovereign).

## Atribución

Basado en [stack-diagram](https://github.com/caru-ini/stack-diagram) de
caru-ini, licencia MIT (véase [`LICENSE`](LICENSE)). Las fuentes incluidas
tienen licencia SIL OFL 1.1. Los logotipos de marca siguen siendo marcas
registradas de sus propietarios.
