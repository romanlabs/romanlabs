"""Genera assets/actividad.svg: mis commits por mes, sin merges ni duplicados.

Uso: python scripts/actividad.py CARPETA_CON_LOS_REPOS
Muestra como máximo los últimos 12 meses, desde marzo de 2026. El mes en curso
entra a partir del día 15, para que no parezca una caída al empezar.
"""
import re
import subprocess
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

REPOS = ["bourgelat", "VidrioSystem", "radicado", "Sistema-de-tienda-virtual", "hackathon-aws"]
YO = re.compile(r"rom[aá]n|romanlabs", re.I)
MESES = ("enero febrero marzo abril mayo junio julio agosto septiembre "
         "octubre noviembre diciembre").split()
INICIO = (2026, 3)
BLANCO, GRIS, AZUL, FONDO = "#f0f6fc", "#9198a1", "#388bfd", "#0d1117"


def commits(ruta):
    salida = subprocess.run(
        ["git", "-C", str(ruta), "log", "--all", "--no-merges",
         "--date=format:%Y-%m", "--format=%ad%x1f%an %ae%x1f%at%x1f%s"],
        capture_output=True, encoding="utf-8", check=True).stdout
    filas = (linea.split("\x1f") for linea in salida.splitlines())
    unicos = {(f[0], f[2], f[3]) for f in filas if YO.search(f[1])}
    if not unicos:
        raise SystemExit(f"No encontré commits míos en {ruta}; no se cambia la gráfica.")
    return Counter(mes for mes, _, _ in unicos)


def rango(hoy):
    anio, mes = hoy.year, hoy.month
    if hoy.day < 15:
        anio, mes = (anio - 1, 12) if mes == 1 else (anio, mes - 1)
    meses = []
    while (anio, mes) >= INICIO and len(meses) < 12:
        meses.append((anio, mes))
        anio, mes = (anio - 1, 12) if mes == 1 else (anio, mes - 1)
    return meses[::-1]


def curva(p):
    """Curva suave que no inventa picos entre un mes y otro (Hermite monótona)."""
    dx = p[1][0] - p[0][0]
    s = [(b[1] - a[1]) / dx for a, b in zip(p, p[1:])]
    t = [s[0]] + [0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(s, s[1:])] + [s[-1]]
    d = f"M{p[0][0]:.1f},{p[0][1]:.1f}"
    for i, (a, b) in enumerate(zip(p, p[1:])):
        d += (f" C{a[0]+dx/3:.1f},{a[1]+t[i]*dx/3:.1f} {b[0]-dx/3:.1f},{b[1]-t[i+1]*dx/3:.1f}"
              f" {b[0]:.1f},{b[1]:.1f}")
    return d


def texto(x, y, s, tam=15, color=GRIS, extra=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{tam}" fill="{color}" {extra}>{s}</text>'


def dibujar(cuenta, hoy):
    meses = rango(hoy)
    v = [cuenta[f"{a}-{m:02d}"] for a, m in meses]
    x0, x1, y0, y1 = 44, 856, 262, 112
    p = [(x0 + (x1 - x0) * i / (len(v) - 1), y0 - (y0 - y1) * n / max(v)) for i, n in enumerate(v)]
    linea = curva(p)
    (a1, m1), (a2, m2) = meses[0], meses[-1]
    fin = f"{MESES[m2-1]} de {a2}"
    if (a2, m2) == (hoy.year, hoy.month):
        fin = f"{hoy.day} de {fin}"
        desde = f"Por mes, de {MESES[m1-1]}{'' if a1 == a2 else f' de {a1}'} al {fin}"
    else:
        desde = f"Por mes, de {MESES[m1-1]}{'' if a1 == a2 else f' de {a1}'} a {fin}"
    o = [texto(28, 48, f"{sum(v):,} commits".replace(",", "."), 28, BLANCO, 'font-weight="600"'),
         texto(28, 74, desde),
         f'<line x1="{x0}" x2="{x1}" y1="{y0}" y2="{y0}" stroke="#30363d"/>',
         f'<path d="{linea} L{x1},{y0} L{x0},{y0}Z" fill="url(#g)"/>',
         f'<path d="{linea}" fill="none" stroke="{AZUL}" stroke-width="3" stroke-linecap="round"/>']
    for i, ((x, y), (_, m)) in enumerate(zip(p, meses)):
        o.append(texto(x, y0 + 26, MESES[m-1][:3], 14, extra='text-anchor="middle"'))
        if i in (0, v.index(max(v)), len(v) - 1):
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{AZUL}" stroke="{FONDO}" stroke-width="2"/>')
            o.append(texto(x, y - 13, v[i], 15, BLANCO, 'text-anchor="middle" font-weight="600"'))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="310" viewBox="0 0 900 310" role="img" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif">
<title>{sum(v)} commits. {desde}</title>
<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{AZUL}" stop-opacity=".35"/><stop offset="1" stop-color="{AZUL}" stop-opacity="0"/></linearGradient></defs>
<rect x=".5" y=".5" width="899" height="309" rx="10" fill="{FONDO}" stroke="#30363d"/>
{chr(10).join(o)}
</svg>
'''


if __name__ == "__main__":
    base = Path(sys.argv[1])
    hoy = datetime.now(timezone(timedelta(hours=-5))).date()
    total = sum((commits(base / r) for r in REPOS), Counter())
    destino = Path(__file__).parent.parent / "assets" / "actividad.svg"
    destino.write_text(dibujar(total, hoy), encoding="utf-8", newline="\n")
    print(dict(sorted(total.items())))
