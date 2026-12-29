#!/usr/bin/env python3
"""Generate the draft HTML for the "Muse, sysadmin de guardia" example.

Flow: Muse -> Tailscale (VPN) -> web server / database / backups, while
Grafana watches the database and raises alerts. All hosts are generic;
no real hostnames, IPs or user data. Built with the diagram-for-muse
skill itself.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
SKILL = ROOT.parents[1] / "diagram-for-muse"
W, H = 1000, 560
TITLE = "Muse, sysadmin de guardia"
LEDE = ("Muse entra por el túnel, toca los servidores sin romper nada y avisa "
        "solo cuando es grave. Los humanos duermen; la infraestructura, no.")

GROUPS = """<div class="group ga" style="left:110px; top:290px; width:680px; height:210px;">
      <div class="g-label"><img src="%%ICON_web%%" alt="">Infraestructura</div>
    </div>"""

EDGES = """<path class="e" d="M186 150 H364" marker-end="url(#ar)"/>
      <text class="el a" x="275" y="142" text-anchor="middle">SSH</text>
      <path class="e" d="M384 226 V380 H236" marker-end="url(#ar)"/>
      <path class="e" d="M400 226 V300 H458 V344" marker-end="url(#ar)"/>
      <text class="el a" x="429" y="292" text-anchor="middle">SQL</text>
      <path class="e" d="M416 226 V320 H700 V344" marker-end="url(#ar)"/>
      <path class="e" d="M650 226 V335 H442 V344" marker-end="url(#ar)"/>
      <text class="el a" x="546" y="327" text-anchor="middle">vigila</text>
      <path class="e" d="M686 150 H814" marker-end="url(#ar)"/>
      <text class="el a" x="750" y="142" text-anchor="middle">avisa</text>
      <path class="n dash" d="M850 226 V520 H60 V150 H114" marker-end="url(#ar)"/>
      <text class="el" x="455" y="512" text-anchor="middle">aviso</text>"""

NODES = """<div class="node" style="left:84px;top:120px">
      <div class="tile"><img src="%%ICON_muse%%" alt=""></div>
      <div class="name"><span>Muse</span></div><div class="role"><span>sysadmin de guardia</span></div>
    </div>
    <div class="node" style="left:334px;top:120px">
      <div class="tile"><img src="%%ICON_tailscale%%" alt=""></div>
      <div class="name"><span>Tailscale</span></div><div class="role"><span>vpn sin dramas</span></div>
    </div>
    <div class="node" style="left:584px;top:120px">
      <div class="tile"><img src="%%ICON_grafana%%" alt=""></div>
      <div class="name"><span>Grafana</span></div><div class="role"><span>todo bajo control</span></div>
    </div>
    <div class="node" style="left:784px;top:120px">
      <div class="tile"><img src="%%ICON_alerts%%" alt=""></div>
      <div class="name"><span>Alertas</span></div><div class="role"><span>solo si es grave</span></div>
    </div>
    <div class="node" style="left:134px;top:350px">
      <div class="tile"><img src="%%ICON_web%%" alt=""></div>
      <div class="name"><span>Servidor web</span></div><div class="role"><span>sirve páginas</span></div>
    </div>
    <div class="node" style="left:384px;top:350px">
      <div class="tile"><img src="%%ICON_db%%" alt=""></div>
      <div class="name"><span>Base de datos</span></div><div class="role"><span>guarda los datos</span></div>
    </div>
    <div class="node" style="left:634px;top:350px">
      <div class="tile"><img src="%%ICON_backup%%" alt=""></div>
      <div class="name"><span>Copias de seguridad</span></div><div class="role"><span>por si acaso</span></div>
    </div>"""

FOOT_LEFT = "Muse, sysadmin de guardia — ejemplo de diagram-for-muse"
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
