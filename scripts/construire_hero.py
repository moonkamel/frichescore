"""Génère l'illustration animée de la page d'accueil (SVG isométrique) et l'insère dans site/index.html.

Récit en ~7 s, joué une fois puis figé : une parcelle se dessine, une ancienne usine apparaît (la friche), le
diagnostic balaie le terrain et pose ses sondages, l'usine s'efface, le sol se régénère, le projet s'élève
(logements, activité avec toiture solaire, arbres) et le score monte. Uniquement des transformations et opacités
(fluide, sans recalcul de mise en page) ; aucune réaction au défilement.

Usage : python scripts/construire_hero.py
"""
from __future__ import annotations

import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "site" / "index.html"
C30, S30 = math.cos(math.radians(30)), math.sin(math.radians(30))
S, OX, OY = 25.0, 300.0, 196.0


def iso(x, y, z=0.0):
    return (OX + (x - y) * C30 * S, OY + (x + y) * S30 * S - z * S)


def pts(points):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in points)


def poly(points, fill, extra=""):
    return f'<polygon points="{pts(points)}" fill="{fill}"{extra}/>'


def prism(x0, y0, x1, y1, h, top, left, right, z0=0.0, extra=""):
    A, B, C, D = (x0, y1), (x1, y1), (x1, y0), (x0, y0)
    lf = [iso(*A, z0), iso(*B, z0), iso(*B, z0 + h), iso(*A, z0 + h)]
    rf = [iso(*B, z0), iso(*C, z0), iso(*C, z0 + h), iso(*B, z0 + h)]
    tp = [iso(*A, z0 + h), iso(*B, z0 + h), iso(*C, z0 + h), iso(*D, z0 + h)]
    return poly(lf, left, extra) + poly(rf, right, extra) + poly(tp, top, extra)


def windows(x0, x1, y, h, rows, fill, z0=0.0, step=0.8):
    """Fenêtres sur la face avant gauche (y = y1)."""
    out = []
    n = max(1, int((x1 - x0 - 0.3) / step))
    for r in range(rows):
        z = z0 + 0.45 + r * (h - 0.6) / max(rows, 1)
        for i in range(n):
            x = x0 + 0.3 + i * step
            out.append(poly([iso(x, y, z), iso(x + 0.38, y, z), iso(x + 0.38, y, z + 0.42), iso(x, y, z + 0.42)], fill))
    return "".join(out)


def windows_r(y0, y1, x, h, rows, fill, z0=0.0, step=0.8):
    """Fenêtres sur la face avant droite (x = x1)."""
    out = []
    n = max(1, int((y1 - y0 - 0.3) / step))
    for r in range(rows):
        z = z0 + 0.45 + r * (h - 0.6) / max(rows, 1)
        for i in range(n):
            y = y1 - 0.3 - i * step
            out.append(poly([iso(x, y, z), iso(x, y - 0.38, z), iso(x, y - 0.38, z + 0.42), iso(x, y, z + 0.42)], fill))
    return "".join(out)


def build() -> str:
    shape = [(0, 1.5), (1.5, 0), (10, 0), (10, 7.5), (7.5, 10), (0, 10)]
    top = [iso(x, y) for x, y in shape]
    side = [iso(10, 7.5), iso(7.5, 10), iso(0, 10), iso(0, 10, -0.7), iso(7.5, 10, -0.7), iso(10, 7.5, -0.7), iso(10, 0, -0.7), iso(10, 0)]
    g = []
    g.append('<defs>'
             '<linearGradient id="hgOld" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3a3a33"/><stop offset="1" stop-color="#2a2925"/></linearGradient>'
             '<linearGradient id="hgNew" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1c5446"/><stop offset="1" stop-color="#0f3530"/></linearGradient>'
             '<linearGradient id="hgScan" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#3fe0a8" stop-opacity="0"/><stop offset=".5" stop-color="#3fe0a8" stop-opacity=".55"/><stop offset="1" stop-color="#3fe0a8" stop-opacity="0"/></linearGradient>'
             f'<clipPath id="hgClip"><polygon points="{pts(top)}"/></clipPath>'
             '<radialGradient id="hgShadow"><stop offset="0" stop-color="#000" stop-opacity=".55"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>'
             '</defs>')
    # ombre portée douce sous la parcelle
    cx, cy = iso(5, 5, -0.7)
    g.append(f'<ellipse class="h-shadow" cx="{cx:.0f}" cy="{cy + 40:.0f}" rx="250" ry="70" fill="url(#hgShadow)"/>')
    # 1. parcelle
    g.append('<g class="h-parcel">')
    g.append(poly(side, "#0a1d21"))
    g.append(poly(top, "url(#hgOld)", ' class="h-ground-old"'))
    g.append(poly(top, "url(#hgNew)", ' class="h-ground-new"'))
    lines = []
    for k in range(1, 10):
        a, b, c, d = iso(k, 0), iso(k, 10), iso(0, k), iso(10, k)
        lines.append(f"M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}M{c[0]:.1f} {c[1]:.1f}L{d[0]:.1f} {d[1]:.1f}")
    g.append(f'<g clip-path="url(#hgClip)"><path class="h-grid" d="{" ".join(lines)}" stroke="#3fe0a8" stroke-opacity=".16" stroke-width="1" fill="none"/></g>')
    g.append(f'<polygon class="h-outline" points="{pts(top)}" fill="none" stroke="#3fe0a8" stroke-width="1.6" stroke-linejoin="round" pathLength="100"/>')
    # fissures du sol de friche
    cracks = [[(1.5, 6.5), (2.6, 7.4), (2.4, 8.6)], [(7.8, 7.2), (8.6, 6.4), (9.4, 6.6)], [(3.5, 1.2), (4.2, 1.9), (5.6, 1.6)]]
    g.append('<g class="h-cracks">' + "".join(
        f'<polyline points="{pts([iso(*p) for p in c])}" fill="none" stroke="#5a574c" stroke-width="1.4" stroke-linecap="round"/>' for c in cracks) + "</g>")
    g.append("</g>")
    # 2. l'usine (friche) : halle à toiture en sheds + cheminée
    g.append('<g class="h-old">')
    g.append(prism(2, 2.5, 7, 6, 2.0, "#4a4943", "#34332e", "#3e3d37"))
    for i in range(4):  # sheds
        x0 = 2 + i * 1.25
        a, b, c, d = iso(x0, 6, 2.0), iso(x0 + 1.25, 6, 2.0), iso(x0 + 1.25, 6, 2.9), iso(x0 + 1.25, 2.5, 2.9)
        g.append(poly([a, b, c], "#2f2e29"))
        g.append(poly([iso(x0, 2.5, 2.0), a, c, d], "#55534b"))
    g.append(windows(2, 7, 6, 2.0, 1, "#1d1c19", step=0.9))
    g.append(windows_r(2.5, 6, 7, 2.0, 1, "#1d1c19", step=0.9))
    g.append(prism(7.6, 1.6, 8.3, 2.3, 5.6, "#5a564c", "#3b3a34", "#47453e"))
    g.append(prism(7.55, 1.55, 8.35, 2.35, 0.3, "#6b675c", "#45433c", "#514f47", z0=5.6))
    tx, ty = iso(4.4, 4.2, 3.4)
    g.append(f'<g transform="translate({tx:.0f} {ty:.0f})"><g class="h-tag"><rect x="-38" y="-30" width="76" height="22" rx="11" fill="#f2b134"/>'
             f'<text x="0" y="-15" text-anchor="middle" font-size="11" font-weight="700" fill="#2b1d00" font-family="Space Grotesk,system-ui">FRICHE</text></g></g>')
    g.append("</g>")
    # 3. diagnostic : balayage + sondages
    a0, a1 = iso(0, 5), iso(10, 5)
    g.append(f'<g clip-path="url(#hgClip)"><g class="h-scan"><polygon points="{pts([iso(-1.2, 0), iso(0, 0), iso(0, 10), iso(-1.2, 10)])}" fill="url(#hgScan)"/></g></g>')
    sondes = [(1.2, 3.6), (3.2, 8.2), (5.4, 1.4), (8.6, 4.6), (6.4, 8.4)]
    for i, (x, y) in enumerate(sondes):
        px, py = iso(x, y)
        g.append(f'<g transform="translate({px:.1f} {py:.1f})"><g class="h-sonde" style="--i:{i}"><ellipse rx="9" ry="4.5" fill="none" stroke="#f2b134" stroke-width="1.5"/>'
                 f'<circle r="3.2" fill="#f2b134"/></g></g>')
    # 4. le projet : logements, activité solaire, arbres
    new = []  # (profondeur x + y, svg) : dessin de l'arrière vers l'avant
    new.append((9.25, f'<g class="h-b h-b1">{prism(0.9, 5.4, 3.6, 8.6, 3.6, "#e9f2ef", "#b8cbc6", "#d3e2de")}'
               f'{windows(0.9, 3.6, 8.6, 3.6, 3, "#1f6f5c")}{windows_r(5.4, 8.6, 3.6, 3.6, 3, "#2a8a74")}</g>'))
    new.append((8.6, f'<g class="h-b h-b2">{prism(4.6, 1.2, 7.6, 3.8, 5.0, "#e9f2ef", "#b8cbc6", "#d3e2de")}'
               f'{windows(4.6, 7.6, 3.8, 5.0, 4, "#1f6f5c")}{windows_r(1.2, 3.8, 7.6, 5.0, 4, "#2a8a74")}'
               f'{prism(5.2, 1.7, 6.3, 2.6, 0.5, "#3fe0a8", "#1c8a6c", "#2bb889", z0=5.0)}</g>'))
    solar = "".join(poly([iso(5.6 + i * 0.75, 5.5, 1.9), iso(6.2 + i * 0.75, 5.5, 1.9), iso(6.2 + i * 0.75, 7.3, 1.9), iso(5.6 + i * 0.75, 7.3, 1.9)], "#1b4f8f")
                    for i in range(4))
    new.append((13.5, f'<g class="h-b h-b3">{prism(5.3, 5.2, 8.9, 7.6, 1.9, "#d6e3df", "#a9bdb7", "#c3d5d0")}{solar}</g>'))
    trees = [(1.2, 1.9, 1.0), (2.6, 1.2, 0.8), (0.8, 4.3, 0.9), (9.2, 1.0, 0.8), (9.3, 2.6, 1.0), (4.4, 9.2, 0.9), (2.0, 9.4, 0.8), (6.8, 9.0, 0.7)]
    for i, (x, y, s) in enumerate(trees):
        bx, by = iso(x, y)
        new.append((x + y + 0.5, f'<g transform="translate({bx:.1f} {by:.1f})"><g class="h-tree" style="--i:{i}"><rect x="-1.5" y="-10" width="3" height="10" fill="#5b4a33"/>'
                   f'<circle cy="{-14 * s:.1f}" r="{9 * s:.1f}" fill="#2bb889"/><circle cx="{3 * s:.1f}" cy="{-17 * s:.1f}" r="{5 * s:.1f}" fill="#57d6a5" opacity=".8"/></g></g>'))
    g.append('<g class="h-new">' + "".join(svg for _, svg in sorted(new, key=lambda t: t[0])) + "</g>")
    # repère « n°1 » au-dessus de la tour
    px, py = iso(6.1, 2.5, 6.3)
    g.append(f'<g transform="translate({px:.0f} {py:.0f})"><g class="h-pin"><circle r="15" fill="#3fe0a8"/><circle r="15" fill="none" stroke="#3fe0a8" stroke-opacity=".35" stroke-width="7"/>'
             f'<text y="5" text-anchor="middle" font-size="14" font-weight="700" fill="#04251a" font-family="Space Grotesk,system-ui">1</text></g></g>')
    return ('<svg class="hero-svg" viewBox="66 92 468 366" role="img" aria-labelledby="hero-svg-t">'
            '<title id="hero-svg-t">Une friche industrielle repérée, diagnostiquée, dépolluée puis reconvertie en logements, activités et espaces verts</title>'
            + "".join(g) + "</svg>")


def main():
    html = PAGE.read_text(encoding="utf-8")
    a, b = "<!--HERO-SVG-->", "<!--/HERO-SVG-->"
    i, j = html.index(a) + len(a), html.index(b)
    PAGE.write_text(html[:i] + build() + html[j:], encoding="utf-8")
    print("illustration insérée")


if __name__ == "__main__":
    main()
