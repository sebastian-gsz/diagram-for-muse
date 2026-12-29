# Cómo contribuir

Gracias por querer mejorar `diagram-for-muse`. Este repositorio lo mantiene
su propietario (Lux Sovereign); las contribuciones externas se revisan con
los mismos criterios que el proyecto original.

## Reglas de los diagramas

- **Solo logotipos oficiales.** Descarga los iconos con
  `diagram-for-muse/scripts/fetch_icons.py`, que usa las fuentes oficiales
  (svgl → devicon → gilbarbara/logos, más los paquetes oficiales de
  AWS/GCP/Azure/K8s/CNCF/Databricks/Tencent/Alibaba). Nunca uses
  redibujos monocromos ni logotipos inventados.
- **Nunca recolorees un logotipo.** Si un logotipo es blanco o demasiado
  claro para una baldosa blanca, ponlo en una baldosa oscura (`tile dark`)
  en lugar de tocar su relleno.
- **Un único archivo HTML autocontenido como fuente de verdad.** El HTML
  construido es lo que se entrega; el PNG, el SVG, el TSX y el draw.io se
  derivan de él, nunca se dibujan por separado.
- **Sin datos reales.** Nada de nombres de host, IPs, nombres de clientes o
  de empresa ni nombres internos de servicios en los ejemplos ni en la
  documentación.
- **Sin credenciales.** Nunca subas tokens, claves, contraseñas ni archivos
  con secretos. Si un comando necesita un token (por ejemplo, para el push),
  pásalo por stdin y bórralo justo después; no lo escribas en archivos,
  commits, logs ni mensajes.

## Flujo de trabajo

1. Clona el repositorio y trabaja en una rama.
2. La skill vive en el subdirectorio `diagram-for-muse/`; no muevas
   `SKILL.md`, `scripts/`, `assets/` ni `references/` fuera de él.
3. Para probar un cambio en la skill, instálala en local copiando el
   subdirectorio a `~/workspace/custom-skills/diagram-for-muse` y construye
   un diagrama de prueba con ella (véase `docs/README.es.md`).
4. Si añades un ejemplo a `examples/`, incluye `gen.py` reproducible,
   `mi-diagrama.html`, `out.html` y `diagrama.svg`, y verifica que la
   construcción no deja tokens `%%...%%` sin resolver y que el SVG es XML
   válido con los iconos en línea.
5. Actualiza `CHANGELOG.md` en la sección `[Unreleased]` (o crea la
   versión que corresponda) y la documentación afectada (`docs/`).

## Convenciones de commits

- Mensajes en español, en imperativo y con un ámbito claro, por ejemplo:
  `Add to_svg.py: convert built HTML diagrams to standalone SVG` o
  `Restructure repo: skill under diagram-for-muse/, docs/, CHANGELOG,
  CONTRIBUTING and example diagrams`.
- Un commit por cambio lógico; no mezcles una reestructuración con un
  cambio de funcionalidad.
- Los commits se firman con el nombre y el correo del propietario, solo
  con la configuración local del repositorio (`git config user.name` y
  `git config user.email` dentro del clon), nunca con la configuración
  global.
