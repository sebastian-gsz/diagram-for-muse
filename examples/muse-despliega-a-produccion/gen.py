#!/usr/bin/env python3
"""Generate the draft HTML for the "Muse despliega a producción" example.

Flow: Usuario -> Muse -> GitHub (pull request) -> Revisión humana -> Tests
-> Despliegue -> Producción, with a dashed "reintento" feedback edge from
Tests back to Muse. Built with the diagram-for-muse skill itself.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
SKILL = ROOT.parents[1] / "diagram-for-muse"
W, H = 1000, 560
TITLE = "Muse despliega a producción"
LEDE = ("Un cambio pedido por una persona, revisado por otra, probado por máquinas "
        "y desplegado sin dramas. El becario que no duerme hace el trabajo pesado; "
        "los humanos solo miran y aprueban.")

GROUPS = """<div class="group ga" style="left:430px; top:60px; width:380px; height:210px;">
      <div class="g-label"><img src="%%ICON_github%%" alt="">Revisión</div>
    </div>
    <div class="group gb" style="left:110px; top:290px; width:680px; height:210px;">
      <div class="g-label"><img src="%%ICON_deploy%%" alt="">Pruebas y despliegue</div>
    </div>"""

EDGES = """<path class="e" d="M156 150 H284" marker-end="url(#ar)"/>
      <text class="el a" x="220" y="142" text-anchor="middle">pide un cambio</text>
      <path class="e" d="M356 150 H484" marker-end="url(#ar)"/>
      <text class="el a" x="420" y="142" text-anchor="middle">pull request</text>
      <path class="e" d="M556 150 H684" marker-end="url(#ar)"/>
      <text class="el a" x="620" y="142" text-anchor="middle">revisión</text>
      <path class="e" d="M720 226 V330 H200 V344" marker-end="url(#ar)"/>
      <text class="el a" x="460" y="322" text-anchor="middle">a probar</text>
      <path class="e" d="M236 380 H414" marker-end="url(#ar)"/>
      <text class="el a" x="325" y="372" text-anchor="middle">verde</text>
      <path class="e" d="M486 380 H664" marker-end="url(#ar)"/>
      <text class="el a" x="575" y="372" text-anchor="middle">deploy</text>
      <path class="n dash" d="M200 456 V520 H320 V226" marker-end="url(#ar)"/>
      <text class="el" x="260" y="512" text-anchor="middle">reintento</text>"""

NODES = """<div class="node" style="left:54px;top:120px">
      <div class="tile"><img src="%%ICON_user%%" alt=""></div>
      <div class="name"><span>Usuario</span></div><div class="role"><span>pide un cambio</span></div>
    </div>
    <div class="node" style="left:254px;top:120px">
      <div class="tile"><img src="%%ICON_muse%%" alt=""></div>
      <div class="name"><span>Muse</span></div><div class="role"><span>becario incansable</span></div>
    </div>
    <div class="node" style="left:454px;top:120px">
      <div class="tile"><img src="%%ICON_github%%" alt=""></div>
      <div class="name"><span>GitHub</span></div><div class="role"><span>pull request</span></div>
    </div>
    <div class="node" style="left:654px;top:120px">
      <div class="tile"><img src="%%ICON_revision%%" alt=""></div>
      <div class="name"><span>Revisión</span></div><div class="role"><span>ojos humanos</span></div>
    </div>
    <div class="node" style="left:134px;top:350px">
      <div class="tile"><img src="%%ICON_tests%%" alt=""></div>
      <div class="name"><span>Tests</span></div><div class="role"><span>red de seguridad</span></div>
    </div>
    <div class="node" style="left:384px;top:350px">
      <div class="tile"><img src="%%ICON_deploy%%" alt=""></div>
      <div class="name"><span>Despliegue</span></div><div class="role"><span>a la nube</span></div>
    </div>
    <div class="node" style="left:634px;top:350px">
      <div class="tile"><img src="%%ICON_prod%%" alt=""></div>
      <div class="name"><span>Producción</span></div><div class="role"><span>no tocar los viernes</span></div>
    </div>"""

FOOT_LEFT = "Muse despliega a producción — ejemplo de diagram-for-muse"
FOOT_RIGHT = "icons: svgl / Lucide"


def main():
    tpl = (SKILL / "assets/template.html").read_text(encoding="utf-8")
    tpl = tpl.replace('<html lang="en">', '<html lang="es">')
    tpl = tpl.replace("<title><!-- TITLE --></title>", f"<title>{TITLE}</title>")
    tpl = tpl.replace("<!-- KICKER: e.g. stack-diagram / author / 2026-08 -->",
                      "diagram-for-muse · ejemplo")
    tpl = tpl.replace("<h1><!-- TITLE --></h1>", f"<h1>{TITLE}</h1>")
    tpl = tpl.replace("<!-- LEDE: 1-2 short sentences, or delete this <p> -->", LEDE)
    tpl = tpl.replace("width: 1000px; height: 540px;",
                      f"width: {W}px; height: {H}px;")
    tpl = tpl.replace('viewBox="0 0 1000 540"', f'viewBox="0 0 {W} {H}"')
    tpl = re.sub(r"(<!-- GROUPS =+ -->.*?-->)(.*?)(<!-- EDGES)",
                 lambda m: m.group(1) + "\n    " + GROUPS + "\n    " + m.group(3),
                 tpl, flags=re.S)
    tpl = re.sub(r"(</defs>)(.*?)(</svg>)",
                 lambda m: m.group(1) + "\n      " + EDGES + "\n    " + m.group(3),
                 tpl, flags=re.S)
    tpl = re.sub(r"(<!-- NODES =+ -->.*?-->\n)(.*?)(  </div>\n  </div>)",
                 lambda m: m.group(1) + NODES + "\n" + m.group(3),
                 tpl, flags=re.S)
    tpl = tpl.replace("<!-- FOOT-LEFT: author / one-liner -->", FOOT_LEFT)
    tpl = tpl.replace(
        '<!-- FOOT-RIGHT: icon sources actually used, from manifest.json, '
        'e.g. "icons: svgl / devicon / Lucide" -->', FOOT_RIGHT)
    # Strip HTML comments: the template's sample comments contain literal
    # %%ICON_<name>%% placeholders, which to_svg.py (rightly) rejects as
    # unresolved tokens even though build.py ignores them (its token regex
    # does not match the <...> inside). Comments are documentation only.
    tpl = re.sub(r"<!--.*?-->", "", tpl, flags=re.S)
    out = ROOT / "mi-diagrama.html"
    out.write_text(tpl, encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
