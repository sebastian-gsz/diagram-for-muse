# Changelog

Todos los cambios notables de este proyecto se documentan en este archivo.
El formato sigue las ideas de [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/)
y el versionado sigue el [versionado semántico](https://semver.org/lang/es/).

## [0.3.2] - 2026-12-29

### Añadido

- `diagram-for-muse/scripts/check_diagram.py`: validación de geometría
  (solo biblioteca estándar) que se pasa sobre el borrador y sobre el HTML
  construido antes de entregar. Comprueba que ningún segmento de flecha
  cruce la baldosa, el texto de un nodo ni la etiqueta de un grupo; que todo
  extremo de flecha toque el borde de un nodo (a 6 px como mucho); que no
  queden tokens `%%...%%` sin resolver; y que ningún nodo se salga del
  lienzo ni quede a caballo de un grupo. Documentada en el paso 5 de
  `SKILL.md` y en la sección de prueba de los README de `docs/`.
- Imagen de portada principal al inicio del README raíz (el diagrama de
  despliegue, el más representativo), con pie; los dos diagramas de ejemplo
  ya estaban visibles en el README raíz y en los README de `docs/`.

### Corregido

- Ejemplo `muse-despliega-a-produccion`: la flecha «a probar» (Revisión →
  Tests) cruzaba por encima del texto de la etiqueta del grupo «Pruebas y
  despliegue». Ahora baja por la derecha del grupo y entra al nodo Tests
  por su borde superior, por debajo de la etiqueta.
- Ejemplo `muse-sysadmin`: la flecha discontinua «aviso» (Alertas → Muse)
  empezaba en el aire, sin tocar el nodo Alertas. Ahora nace en el borde
  inferior de Alertas, baja por la derecha, cruza por abajo y entra a Muse
  por su borde izquierdo. La misma revisión encontró que la flecha
  Tailscale → Servidor web cruzaba la etiqueta del grupo
  «Infraestructura»: ahora entra al servidor web por el borde derecho de
  su baldosa.
- Los dos ejemplos se regeneraron desde cero (`gen.py` → borrador →
  `build.py` → `to_svg.py`) con la skill corregida y pasan
  `check_diagram.py` en borrador y en HTML construido.

## [0.3.1] - 2026-12-29

### Añadido

- Traducciones completas del README a japonés (`docs/README.ja.md`), chino
  simplificado (`docs/README.zh-CN.md`) y coreano (`docs/README.ko.md`),
  a partir de la versión inglesa; el código, los comandos, las rutas y los
  nombres técnicos quedan intactos.
- Línea de idiomas en la parte superior de cada README (raíz y `docs/`),
  con el idioma del archivo en negrita y enlaces a las demás versiones,
  siguiendo el patrón del README de stack-diagram, más la insignia de
  licencia MIT.

## [0.3.0] - 2026-12-29

### Cambiado

- Reestructuración del repositorio: la skill vive ahora en el subdirectorio
  `diagram-for-muse/` (`SKILL.md`, `scripts/`, `assets/`, `references/`);
  la instalación es copiar ese subdirectorio a
  `~/workspace/custom-skills/diagram-for-muse`. El README raíz queda como
  presentación corta y la documentación completa por idioma vive en `docs/`
  (`README.es.md`, `README.en.md`).

### Añadido

- Diagramas de ejemplo construidos con la propia skill en `examples/`:
  `muse-despliega-a-produccion` (Muse despliega a producción: usuario, Muse,
  GitHub, revisión, tests, despliegue y producción) y `muse-sysadmin` (Muse,
  sysadmin de guardia: Tailscale, Grafana, alertas, servidor web, base de
  datos y copias de seguridad). Cada ejemplo incluye `gen.py` reproducible,
  `mi-diagrama.html`, `out.html` y `diagrama.svg`.
- `CHANGELOG.md` y `CONTRIBUTING.md`.

## [0.2.0] - 2026-12-29

### Añadido

- `scripts/to_svg.py` (hoy `diagram-for-muse/scripts/to_svg.py`, tras la
  reestructuración de la 0.3.0): convierte el HTML construido en un SVG
  (tema claro, solo biblioteca estándar, sin navegador ni Playwright). Los
  iconos SVG van incrustados en línea como SVG anidado, no como `<image>`
  con data URI, para que se vean también en visores de Windows; solo los
  iconos raster siguen como `<image>`.
- `README.md` (raíz y `assets/fonts/`) y `SKILL.md` traducidos íntegramente
  al español; el código, los comandos y los nombres técnicos quedan intactos.

### Corregido

- En Windows (visor predeterminado) los iconos del SVG no se veían porque
  iban como `<image>` con data URI SVG. Ahora van incrustados en línea como
  SVG anidado (0 `<image>` en los SVG generados).

## [0.1.0] - 2026-12-29

### Añadido

- Skill inicial `diagram-for-muse`, adaptada de
  [caru-ini/stack-diagram](https://github.com/caru-ini/stack-diagram) (MIT)
  para Muse: entrega principal en HTML autocontenido como artifact/widget,
  PNG con el propio navegador de Muse, Playwright/Chromium solo como
  fallback opcional (no como requisito). Se conservan todos los scripts
  originales (`build.py`, `fetch_icons.py`, `render_png.py`, `share.py`,
  `to_drawio.py`) y se añaden espejos de iconos (unpkg para Lucide,
  raw.githubusercontent.com para gilbarbara/logos) porque jsDelivr está
  bloqueado desde algunos hosts.
