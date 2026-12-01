"""Inventaire national des friches : export « Sites référencés dans Cartofriches » (Cerema, data.gouv.fr).

Un seul fichier (≈ 25 Mo, mis à jour chaque trimestre) couvre toute la France, outre-mer compris : bien plus sûr et
plus rapide que d'interroger l'API commune par commune (≈ 35 000 appels). Les colonnes sont celles de l'API
(site_id, site_nom, comm_insee, unite_fonciere_refcad…) : le traitement est donc le même que pour l'API.

La position du site peut être fournie de plusieurs façons selon les millésimes : colonnes latitude/longitude,
géométrie WKT (POINT, POLYGON…) en WGS 84, ou coordonnées Lambert 93. Les trois sont reconnues.
"""
from __future__ import annotations

import math
import re
from pathlib import Path

from .. import db

NOM = "cartofriches"
MIN_LIGNES = 1000  # garde-fou : un fichier tronqué ne doit jamais faire passer des milliers de friches pour « disparues »


def lambert93_vers_wgs84(x: float, y: float) -> tuple[float, float]:
    """Projection inverse Lambert 93 (EPSG:2154) -> (latitude, longitude) en degrés (algorithme IGN ALG0004)."""
    n, c, xs, ys = 0.7256077650532670, 11754255.426096, 700000.0, 12655612.049876
    e, lon0 = 0.0818191910428158, math.radians(3.0)
    r = math.hypot(x - xs, y - ys)
    gamma = math.atan((x - xs) / (ys - y))
    lon = lon0 + gamma / n
    latiso = -1 / n * math.log(abs(r / c))
    lat = 2 * math.atan(math.exp(latiso)) - math.pi / 2
    for _ in range(12):
        s = e * math.sin(lat)
        lat = 2 * math.atan(((1 + s) / (1 - s)) ** (e / 2) * math.exp(latiso)) - math.pi / 2
    return math.degrees(lat), math.degrees(lon)


_NUM = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")


def _f(v) -> float | None:
    try:
        return float(str(v).replace(",", ".").strip())
    except (TypeError, ValueError):
        return None


def _wgs84_plausible(lat: float, lon: float) -> bool:
    return -90 <= lat <= 90 and -180 <= lon <= 180 and not (lat == 0 and lon == 0)


def _lambert_plausible(x: float, y: float) -> bool:
    return 50_000 <= x <= 1_300_000 and 6_000_000 <= y <= 7_200_000


def position(row: dict) -> tuple[float, float] | None:
    """(lat, lon) WGS 84 à partir des colonnes disponibles, ou None."""
    low = {str(k).strip().lower(): v for k, v in row.items() if k}
    for la, lo in (("latitude", "longitude"), ("lat", "lon"), ("site_latitude", "site_longitude")):
        lat, lon = _f(low.get(la)), _f(low.get(lo))
        if lat is not None and lon is not None and _wgs84_plausible(lat, lon):
            return lat, lon
    # géométrie WKT : centre approximatif des sommets
    for k, v in low.items():
        if isinstance(v, str) and re.match(r"^\s*(SRID=\d+;)?\s*(MULTI)?(POINT|POLYGON|LINESTRING)", v, re.I):
            nums = [float(x) for x in _NUM.findall(v.split(";", 1)[-1])]
            pts = list(zip(nums[0::2], nums[1::2]))
            if not pts:
                continue
            a = sum(p[0] for p in pts) / len(pts)
            b = sum(p[1] for p in pts) / len(pts)
            if _wgs84_plausible(b, a):
                return b, a
            if _lambert_plausible(a, b):
                return lambert93_vers_wgs84(a, b)
    for xk, yk in (("x", "y"), ("site_x", "site_y"), ("x_l93", "y_l93"), ("coord_x", "coord_y")):
        x, y = _f(low.get(xk)), _f(low.get(yk))
        if x is None or y is None:
            continue
        if _lambert_plausible(x, y):
            return lambert93_vers_wgs84(x, y)
        if _wgs84_plausible(y, x):
            return y, x
    return None


def fichier(refresh: bool = False) -> tuple[Path, dict]:
    """Fichier national en cache ; retéléchargé si le Cerema a publié une version plus récente."""
    from . import territoire
    path, meta = territoire.cached_file(NOM, refresh)
    if not refresh:
        try:
            info = territoire.resolve_resource(NOM)
            if info.get("date") and info["date"] != meta.get("date"):
                path, meta = territoire.cached_file(NOM, True)
        except Exception:  # noqa: BLE001 — data.gouv injoignable : on garde la version en cache
            pass
    return path, meta


def lire(path: Path) -> list[dict]:
    """Lignes du fichier, avec latitude/longitude WGS 84 ajoutées quand la position est reconnue."""
    from . import territoire
    reader, _ = territoire._reader(path)
    rows = []
    for row in reader:
        row = {k: v for k, v in row.items() if k}
        pos = position(row)
        if pos:
            row["latitude"], row["longitude"] = round(pos[0], 6), round(pos[1], 6)
            for k in ("x", "y"):  # coordonnées projetées : ne pas les relire comme des degrés
                row.pop(k, None)
        rows.append(row)
    return rows


def importer(progress=None, refresh: bool = False) -> dict:
    """Importe ou met à jour toutes les friches de France. Les données déjà enrichies d'une friche (Géorisques,
    indicateurs de site, saisies…) sont conservées : seules les valeurs fournies par l'inventaire sont rafraîchies."""
    from . import connectors as K
    if progress:
        progress("Inventaire national des friches : téléchargement", 0, 1)
    path, meta = fichier(refresh)
    rows = lire(path)
    if len(rows) < MIN_LIGNES:
        raise K.ConnectorError(f"inventaire national incomplet ({len(rows)} lignes) : import abandonné, la base est conservée")
    recs, warns = K.cartofriches_records(rows)
    stockees = db.friches_records([r.get("id") for r in recs])
    nouvelles, maj, sans_position = [], 0, 0
    for i, rec in enumerate(recs):
        if not rec.has("lat"):
            sans_position += 1
        old = stockees.get(rec.get("id"))
        if old is None:
            nouvelles.append(rec.get("id"))
            db.upsert_friche(rec, "cartofriches", None)
        else:
            maj += 1
            db.upsert_friche(old.merged_with(rec), "cartofriches", None)
        if progress and i % 500 == 0:
            progress("Inventaire national des friches : enregistrement", i, len(recs))
    ids = {r.get("id") for r in recs}
    absentes = [{"id": sid, "nom": (r.get("nom") or sid)} for sid, r in
                db.friches_records(None, origine="cartofriches").items() if sid not in ids]
    return {"mode": "national", "fichier": meta.get("titre"), "millesime": meta.get("date"), "lignes": len(rows),
            "importees": len(recs), "nouvelles_ids": nouvelles, "mises_a_jour": maj, "sans_position": sans_position,
            "absentes_de_cartofriches": absentes[:50], "nb_absentes": len(absentes),
            "erreurs": [], "avertissements": warns[:20]}

