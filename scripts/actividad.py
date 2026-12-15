"""Genera assets/actividad.svg con mis commits por mes y proyecto.

Cuenta en el historial local de cada repo (varios son privados), sin merges ni duplicados.
Uso: python scripts/actividad.py C:/proyectos
"""
import re
import subprocess
import sys
from collections import Counter
from datetime import date
from pathlib import Path

BASE = Path(sys.argv[1])
SERIES = [
    ("Bourgelat", "#388bfd", ["bourgelat"]),
    ("VidrioSystem", "#2ea043", ["VidrioSystem"]),
    ("Radicado", "#a371f7", ["radicado"]),
    ("Tienda SENA y PreB", "#db6d28", ["Sistema de tienda virtual", "hackathon"]),
]
MESES = "ene feb mar abr may jun jul ago sep oct nov dic".split()
YO = re.compile(r"rom[aá]n|romanlabs", re.I)
HOY = date.today()
RANGO = [f"{HOY.year}-{m:02d}" for m in range(3, HOY.month + 1)]


def commits(repo):
    salida = subprocess.run(
        ["git", "-C", str(BASE / repo), "log", "--all", "--no-merges",
         "--date=format:%Y-%m", "--format=%ad%x1f%an %ae%x1f%at%x1f%s"],
        capture_output=True, encoding="utf-8", check=True).stdout
    filas = (l.split("\x1f") for l in salida.splitlines())
    return Counter(mes for mes, _, _ in {(f[0], f[2], f[3]) for f in filas if YO.search(f[1])})


datos = [(n, c, sum((commits(r) for r in repos), Counter())) for n, c, repos in SERIES]
tot_mes = {m: sum(d[m] for _, _, d in datos) for m in RANGO}
tot_proy = [sum(d[m] for m in RANGO) for _, _, d in datos]
total = sum(tot_proy)

FONT = "font-family=\"'Courier New', Courier, monospace\""
X0, X1, Y0, Y1 = 64, 560, 356, 136
tope = -(-max(tot_mes.values()) // 50) * 50
esc = (Y0 - Y1) / tope
paso = (X1 - X0) / len(RANGO)
ancho = 24
o = []


def t(x, y, s, size=16, fill="#8b949e", extra=""):
    o.append(f'<text x="{x:.1f}" y="{y:.1f}" {FONT} font-size="{size}" fill="{fill}" {extra}>{s}</text>')


alt = f"{total} commits en cinco proyectos, de {MESES[2]} a {MESES[HOY.month-1]} de {HOY.year}. " + \
      ", ".join(f"{n}: {v}" for (n, _, _), v in zip(datos, tot_proy)) + ". Por mes: " + \
      ", ".join(f"{MESES[int(m[5:])-1]} {v}" for m, v in tot_mes.items()) + "."
t(28, 64, str(total), 44, "#e6edf3", 'font-weight="bold"')
t(28 + 27 * len(str(total)) + 14, 64, "commits en cinco proyectos", 20, "#e6edf3")
t(28, 94, f"Por mes, de marzo al {HOY.day} de {MESES[HOY.month-1]}. de {HOY.year}", 16)

for v in range(0, tope + 1, 100):
    y = Y0 - v * esc
    o.append(f'<line x1="{X0}" x2="{X1}" y1="{y:.1f}" y2="{y:.1f}" stroke="{"#484f58" if v == 0 else "#21262d"}"/>')
    t(X0 - 10, y + 5, str(v), 15, extra='text-anchor="end"')

pico = max(tot_mes, key=tot_mes.get)
for i, m in enumerate(RANGO):
    x = X0 + paso * i + (paso - ancho) / 2
    y = Y0
    o.append(f'<g class="b" style="animation-delay:{i*.08:.2f}s">')
    for n, c, d in datos:
        if d[m]:
            h = d[m] * esc
            o.append(f'<rect x="{x:.1f}" y="{y-h:.1f}" width="{ancho}" height="{max(h-2, 1.5):.1f}" fill="{c}"/>')
            y -= h
    o.append("</g>")
    t(x + ancho / 2, Y0 + 24, MESES[int(m[5:]) - 1], 15, extra='text-anchor="middle"')
    if m in (RANGO[0], pico, RANGO[-1]):
        t(x + ancho / 2, y - 8, str(tot_mes[m]), 16, "#e6edf3", 'text-anchor="middle" font-weight="bold" stroke="#0d1117" stroke-width="6" paint-order="stroke"')

PX, PW = 604, 268
t(PX, 136, "Por proyecto", 16)
for i, ((n, c, _), v) in enumerate(zip(datos, tot_proy)):
    y = 172 + i * 52
    t(PX, y, n, 17, "#e6edf3")
    t(PX + PW, y, str(v), 17, "#e6edf3", 'text-anchor="end" font-weight="bold"')
    o.append(f'<rect x="{PX}" y="{y+10}" width="{PW}" height="8" fill="#21262d"/>')
    o.append(f'<rect class="h" style="animation-delay:{.6+i*.12:.2f}s" x="{PX}" y="{y+10}" width="{PW*v/max(tot_proy):.1f}" height="8" fill="{c}"/>')

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="404" viewBox="0 0 900 404" role="img" shape-rendering="crispEdges">
<title>{alt}</title>
<style>
.b{{transform-origin:0 {Y0}px;animation:b .7s steps(12) backwards}}
.h{{transform-box:fill-box;transform-origin:left;animation:h .7s steps(12) backwards}}
@keyframes b{{from{{transform:scaleY(0)}}}}
@keyframes h{{from{{transform:scaleX(0)}}}}
@media (prefers-reduced-motion:reduce){{.b,.h{{animation:none}}}}
</style>
<rect x="1" y="1" width="898" height="402" rx="12" fill="#0d1117" stroke="#30363d" stroke-width="2"/>
{chr(10).join(o)}
</svg>
'''
Path(__file__).parent.parent.joinpath("assets/actividad.svg").write_text(svg, encoding="utf-8", newline="\n")
print(alt)
