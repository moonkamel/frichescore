"""Génère l'identité visuelle (symbole, logos horizontaux, favicon) en SVG vectoriel pur.

Symbole : une parcelle cadastrale vue en isométrie, d'où s'élèvent trois colonnes de score ; le sommet de la plus
haute est ambre : la friche à étudier en premier. Le mot-symbole est dessiné à partir des contours de la police
Space Grotesk (licence OFL), convertis en tracés : les fichiers n'ont besoin d'aucune police installée.

Usage : python scripts/construire_logo.py
"""
from __future__ import annotations

import math
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "assets" / "marque"
FONT = ROOT / "site" / "fonts" / "space-grotesk-latin-700-normal.woff2"

EMERALD, EMERALD_D, TEAL, INK, AMBER = "#3FE0A8", "#1F6F5C", "#2A9D86", "#08141A", "#F2B134"
C30, S30 = math.cos(math.radians(30)), math.sin(math.radians(30))


def iso(x, y, z, s=6.2, ox=32.0, oy=36.5):
    return (ox + (x - y) * C30 * s, oy + (x + y) * S30 * s - z * s)


def poly(pts, fill, extra=""):
    return f'<path d="M{" L".join(f"{x:.2f} {y:.2f}" for x, y in pts)} Z" fill="{fill}"{extra}/>'


def prism(x0, y0, x1, y1, h, top, left, right):
    """Colonne isométrique (base [x0,x1]×[y0,y1], hauteur h) : faces gauche, droite, dessus."""
    A, B, Cc, D = (x0, y1), (x1, y1), (x1, y0), (x0, y0)
    lf = [iso(*A, 0), iso(*B, 0), iso(*B, h), iso(*A, h)]          # face avant gauche (y = y1)
    rf = [iso(*B, 0), iso(*Cc, 0), iso(*Cc, h), iso(*B, h)]        # face avant droite (x = x1)
    tp = [iso(*A, h), iso(*B, h), iso(*Cc, h), iso(*D, h)]
    return poly(lf, left) + poly(rf, right) + poly(tp, top)


def symbol(mono: str | None = None, base_fill="url(#fsParcel)", gap: str | None = None) -> str:
    """Symbole dans un carré 64×64. mono = couleur unique (versions monochromes)."""
    # parcelle cadastrale irrégulière (deux angles coupés) : une vraie friche n'est jamais un carré parfait
    shape = [(0, 0.7), (0.7, 0), (4, 0), (4, 2.9), (2.9, 4), (0, 4)]
    P = [iso(x, y, 0) for x, y in shape]
    out = []
    # épaisseur du terrain (socle), pour donner du volume
    edge = [iso(4, 2.9, 0), iso(2.9, 4, 0), iso(0, 4, 0), iso(0, 4, -0.45), iso(2.9, 4, -0.45), iso(4, 2.9, -0.45), iso(4, 0, -0.45), iso(4, 0, 0)]
    out.append(poly(edge, mono or "#0A1F22"))
    out.append(poly(P, mono or base_fill))
    if not mono:  # parcellaire : lignes du cadastre, découpées par la forme de la parcelle
        clip = "fsClip"
        out.append(f'<clipPath id="{clip}"><path d="M{" L".join(f"{x:.2f} {y:.2f}" for x, y in P)} Z"/></clipPath><g clip-path="url(#{clip})">')
        for k in (1, 2, 3):
            a, b = iso(k, 0, 0), iso(k, 4, 0)
            c, d = iso(0, k, 0), iso(4, k, 0)
            out.append(f'<path d="M{a[0]:.2f} {a[1]:.2f} L{b[0]:.2f} {b[1]:.2f} M{c[0]:.2f} {c[1]:.2f} L{d[0]:.2f} {d[1]:.2f}" '
                       f'stroke="{EMERALD}" stroke-opacity=".3" stroke-width=".7"/>')
        out.append("</g>")
    m = mono
    # trois colonnes, de l'arrière vers l'avant (ordre de dessin)
    out.append(prism(2.55, 0.45, 3.45, 1.35, 1.7, m or "#57C9A7", m or "#16594A", m or "#1F7D66"))
    out.append(prism(0.45, 2.55, 1.35, 3.45, 2.7, m or "#57C9A7", m or "#16594A", m or "#1F7D66"))
    out.append(prism(1.5, 1.5, 2.5, 2.5, 5.0, m or AMBER, m or "#1C8A6C", m or EMERALD))
    svg = "".join(out)
    if mono and gap:  # en une couleur, un filet du fond sépare les faces
        svg = svg.replace(f'fill="{mono}"/>', f'fill="{mono}" stroke="{gap}" stroke-width=".9" stroke-linejoin="round"/>')
    return svg


DEFS = (f'<defs><linearGradient id="fsParcel" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#174A44"/>'
        f'<stop offset="1" stop-color="#0D2A2E"/></linearGradient></defs>')


def wordmark(text: str, size: float, x: float, y: float, fill: str, tracking: float = -0.01) -> tuple[str, float]:
    font = TTFont(str(FONT))
    gs, cmap, hmtx = font.getGlyphSet(), font.getBestCmap(), font["hmtx"]
    upm = font["head"].unitsPerEm
    k = size / upm
    paths, cx = [], 0.0
    for ch in text:
        gname = cmap.get(ord(ch))
        if gname is None:
            continue
        pen = SVGPathPen(gs)
        tpen = TransformPen(pen, (k, 0, 0, -k, x + cx, y))
        gs[gname].draw(tpen)
        d = pen.getCommands()
        if d:
            paths.append(d)
        cx += hmtx[gname][0] * k + tracking * size
    return f'<path d="{" ".join(paths)}" fill="{fill}"/>', cx


def lockup(name: str, dark: bool) -> str:
    text_fill = "#E9F2EF" if dark else INK
    wm, w = wordmark(name, 40, 70, 46, text_fill)
    W = 70 + w + 10
    bg = f'<rect width="{W:.0f}" height="64" fill="{INK}"/>' if dark else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} 64" width="{W * 2:.0f}" height="128" role="img" '
            f'aria-label="{name}">{DEFS}{bg}<g>{symbol()}</g>{wm}</svg>')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sym = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="256" height="256" role="img" aria-label="Symbole">{DEFS}{symbol()}</svg>'
    (OUT / "symbole.svg").write_text(sym, encoding="utf-8")
    (OUT / "symbole-mono-blanc.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="256" height="256">{symbol(mono="#FFFFFF", gap="#1F6F5C")}</svg>', encoding="utf-8")
    (OUT / "symbole-mono-encre.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="256" height="256">{symbol(mono=INK, gap="#FFFFFF")}</svg>', encoding="utf-8")
    # favicon / icône d'application : symbole sur carré arrondi sombre
    (OUT / "favicon.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">{DEFS}<rect width="64" height="64" rx="14" fill="{INK}"/>'
        f'<g transform="translate(3 2) scale(.9)">{symbol()}</g></svg>', encoding="utf-8")
    for name in ("FricheScore", "Requalia"):
        slug = name.lower()
        (OUT / f"logo-{slug}-sombre.svg").write_text(lockup(name, True), encoding="utf-8")
        (OUT / f"logo-{slug}-clair.svg").write_text(lockup(name, False), encoding="utf-8")
    print("\n".join(sorted(p.name for p in OUT.glob("*.svg"))))


if __name__ == "__main__":
    main()
